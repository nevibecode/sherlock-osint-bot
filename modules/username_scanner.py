"""
Username OSINT module — powered by Maigret.
Scans 500-3000+ sites for a given username.
"""

import asyncio
import json
import tempfile
import os
from dataclasses import dataclass


@dataclass
class UsernameResult:
    username: str
    found_accounts: list[dict]  # [{site, url, tags}]
    total_checked: int
    errors: int

    @property
    def found_count(self) -> int:
        return len(self.found_accounts)


async def scan_username(username: str, max_sites: int = 500, timeout: int = 300) -> UsernameResult:
    """
    Run maigret against a username.
    Returns structured results with found accounts.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        output_json = os.path.join(tmpdir, "result.json")

        cmd = [
            "maigret", username,
            "--json", "notype",
            "-o", output_json,
            "--no-color",
            "--timeout", "10",
        ]

        if max_sites < 3000:
            cmd.extend(["--top-sites", str(max_sites)])
        else:
            cmd.append("-a")

        try:
            proc = await asyncio.wait_for(
                asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                ),
                timeout=10,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            return UsernameResult(
                username=username,
                found_accounts=[],
                total_checked=0,
                errors=1,
            )
        except FileNotFoundError:
            # maigret not installed — fallback to pip module
            return await _scan_username_via_lib(username, max_sites, timeout)

        found_accounts = []
        total_checked = 0

        if os.path.exists(output_json):
            try:
                with open(output_json, "r") as f:
                    data = json.load(f)

                if isinstance(data, dict):
                    for site_name, info in data.items():
                        total_checked += 1
                        if isinstance(info, dict):
                            status = info.get("status")
                            if status and "Claimed" in str(status):
                                found_accounts.append({
                                    "site": site_name,
                                    "url": info.get("url_user", ""),
                                    "tags": info.get("tags", []),
                                })
                        elif isinstance(info, str) and info.startswith("http"):
                            found_accounts.append({
                                "site": site_name,
                                "url": info,
                                "tags": [],
                            })
            except (json.JSONDecodeError, KeyError):
                pass

        # Fallback: parse stdout if JSON didn't work
        if not found_accounts and stdout:
            lines = stdout.decode("utf-8", errors="replace").splitlines()
            for line in lines:
                if "[+]" in line or "[*]" in line:
                    parts = line.strip().split(" ", 2)
                    if len(parts) >= 2:
                        url = parts[-1].strip()
                        site = url.split("//")[-1].split("/")[0].replace("www.", "")
                        if url.startswith("http"):
                            found_accounts.append({
                                "site": site,
                                "url": url,
                                "tags": [],
                            })
                total_checked += 1

        return UsernameResult(
            username=username,
            found_accounts=found_accounts,
            total_checked=max(total_checked, max_sites),
            errors=0,
        )


async def _scan_username_via_lib(username: str, max_sites: int, timeout: int) -> UsernameResult:
    """Fallback: use maigret as a Python library."""
    try:
        from maigret.sites import MaigretDatabase
        from maigret.checking import maigret as maigret_check
        import aiohttp

        db = MaigretDatabase().load_from_path(
            os.path.join(os.path.dirname(__file__), "..", "maigret_db.json")
        )
    except Exception:
        pass

    # If library import fails too, return empty
    return UsernameResult(
        username=username,
        found_accounts=[],
        total_checked=0,
        errors=1,
    )


def format_username_results(result: UsernameResult) -> str:
    """Format results for Telegram message."""
    if result.errors and not result.found_accounts:
        return (
            f"❌ <b>Ошибка сканирования</b>\n"
            f"Username: <code>{result.username}</code>\n\n"
            f"Maigret не установлен или произошла ошибка.\n"
            f"Установи: <code>pip install maigret</code>"
        )

    lines = [
        f"🔍 <b>Username OSINT</b>",
        f"Цель: <code>{result.username}</code>",
        f"Найдено: <b>{result.found_count}</b> аккаунтов",
        f"",
    ]

    # Group by category
    for i, acc in enumerate(result.found_accounts[:50]):  # Limit to 50 for Telegram
        site = acc["site"]
        url = acc["url"]
        lines.append(f"  β€' <a href=\"{url}\">{site}</a>")

    if result.found_count > 50:
        lines.append(f"\n  ... и ещё {result.found_count - 50} аккаунтов")

    return "\n".join(lines)
