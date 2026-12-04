"""
Email OSINT module — powered by Holehe.
Checks if an email is registered across 120+ platforms.
"""

import asyncio
import re
from dataclasses import dataclass, field


@dataclass
class EmailResult:
    email: str
    registered: list[dict] = field(default_factory=list)   # [{site, url, exists, recovery}]
    not_registered: list[str] = field(default_factory=list)
    rate_limited: list[str] = field(default_factory=list)
    errors: int = 0

    @property
    def found_count(self) -> int:
        return len(self.registered)


async def scan_email(email: str, timeout: int = 120) -> EmailResult:
    """
    Run holehe against an email address.
    Uses CLI first, falls back to library.
    """
    result = EmailResult(email=email)

    try:
        proc = await asyncio.wait_for(
            asyncio.create_subprocess_exec(
                "holehe", email,
                "--no-color",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            ),
            timeout=10,
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(),
            timeout=timeout,
        )

        output = stdout.decode("utf-8", errors="replace")
        _parse_holehe_output(output, result)

    except (asyncio.TimeoutError, FileNotFoundError):
        # Fallback to library
        try:
            await _scan_email_via_lib(email, result, timeout)
        except Exception:
            result.errors = 1

    return result


def _parse_holehe_output(output: str, result: EmailResult):
    """Parse holehe CLI output."""
    for line in output.splitlines():
        line = line.strip()

        # [+] site.com — registered
        if line.startswith("[+]"):
            match = re.search(r'\[+\]\s*(\S+)', line)
            if match:
                site = match.group(1)
                result.registered.append({
                    "site": site,
                    "exists": True,
                    "recovery": _extract_recovery(line),
                })

        # [-] site.com — not registered
        elif line.startswith("[-]"):
            match = re.search(r'\[-\]\s*(\S+)', line)
            if match:
                result.not_registered.append(match.group(1))

        # [x] site.com — rate limited
        elif line.startswith("[x]") or line.startswith("[!]"):
            match = re.search(r'\[.\]\s*(\S+)', line)
            if match:
                result.rate_limited.append(match.group(1))


def _extract_recovery(line: str) -> str:
    """Extract recovery email/phone hint from holehe output."""
    patterns = [
        r'([\w*]+@[\w*]+\.\w+)',  # masked email
        r'(\+?\d[\d*]+)',          # masked phone
    ]
    for pat in patterns:
        m = re.search(pat, line)
        if m:
            return m.group(1)
    return ""


async def _scan_email_via_lib(email: str, result: EmailResult, timeout: int):
    """Use holehe as a Python library."""
    try:
        import httpx
        from holehe.modules import *  # noqa
        from holehe.core import import_submodules, get_functions
        import holehe.modules as holehe_modules

        client = httpx.AsyncClient(timeout=15)
        modules = import_submodules(holehe_modules)
        websites = get_functions(modules)

        out = []
        tasks = []
        for website in websites:
            tasks.append(website(email, client, out))

        await asyncio.wait_for(
            asyncio.gather(*tasks, return_exceptions=True),
            timeout=timeout,
        )
        await client.aclose()

        for entry in out:
            if isinstance(entry, dict):
                site = entry.get("name", "unknown")
                exists = entry.get("exists", False)
                if exists:
                    result.registered.append({
                        "site": site,
                        "exists": True,
                        "recovery": entry.get("emailrecovery", "") or entry.get("phoneNumber", "") or "",
                    })
                elif entry.get("rateLimit", False):
                    result.rate_limited.append(site)
                else:
                    result.not_registered.append(site)

    except ImportError:
        result.errors = 1


def format_email_results(result: EmailResult) -> str:
    """Format results for Telegram message."""
    if result.errors and not result.registered:
        return (
            f"❌ <b>Ошибка сканирования</b>\n"
            f"Email: <code>{result.email}</code>\n\n"
            f"Holehe не установлен или произошла ошибка.\n"
            f"Установи: <code>pip install holehe</code>"
        )

    lines = [
        f"πŸ"§ <b>Email OSINT</b>",
        f"Цель: <code>{result.email}</code>",
        f"Зарегистрирован на: <b>{result.found_count}</b> сайтах",
        f"",
    ]

    for acc in result.registered:
        site = acc["site"]
        recovery = acc.get("recovery", "")
        recovery_str = f" β†' <code>{recovery}</code>" if recovery else ""
        lines.append(f"  βœ… {site}{recovery_str}")

    if result.rate_limited:
        lines.append(f"\n⚠️ Rate-limited: {len(result.rate_limited)} сайтов")

    return "\n".join(lines)
