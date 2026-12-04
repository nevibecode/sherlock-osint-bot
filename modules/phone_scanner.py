"""
Phone OSINT module.
Uses phonenumbers lib for validation + carrier/geo lookup,
and PhoneInfoga CLI if available.
"""

import asyncio
import re
from dataclasses import dataclass, field

import phonenumbers
from phonenumbers import carrier, geocoder, timezone


@dataclass
class PhoneResult:
    number: str
    valid: bool = False
    country: str = ""
    region: str = ""
    carrier_name: str = ""
    line_type: str = ""
    timezones: list[str] = field(default_factory=list)
    international_format: str = ""
    national_format: str = ""
    e164_format: str = ""
    phoneinfoga_results: list[str] = field(default_factory=list)
    errors: int = 0


LINE_TYPES = {
    0: "FIXED_LINE",
    1: "MOBILE",
    2: "FIXED_LINE_OR_MOBILE",
    3: "TOLL_FREE",
    4: "PREMIUM_RATE",
    5: "SHARED_COST",
    6: "VOIP",
    7: "PERSONAL_NUMBER",
    8: "PAGER",
    9: "UAN",
    10: "VOICEMAIL",
    27: "EMERGENCY",
    28: "SHORT_CODE",
    29: "STANDARD_RATE",
}


async def scan_phone(number: str, timeout: int = 60) -> PhoneResult:
    """
    Analyze a phone number.
    1. Validate & extract info with phonenumbers lib
    2. Try PhoneInfoga CLI for deeper OSINT
    """
    result = PhoneResult(number=number)

    # Clean input
    cleaned = number.strip()
    if not cleaned.startswith("+"):
        cleaned = "+" + cleaned

    # Step 1: phonenumbers validation
    try:
        parsed = phonenumbers.parse(cleaned, None)
        result.valid = phonenumbers.is_valid_number(parsed)

        if result.valid:
            result.country = geocoder.description_for_number(parsed, "en") or ""
            result.region = geocoder.description_for_number(parsed, "ru") or result.country
            result.carrier_name = carrier.name_for_number(parsed, "en") or "Unknown"
            result.international_format = phonenumbers.format_number(
                parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL
            )
            result.national_format = phonenumbers.format_number(
                parsed, phonenumbers.PhoneNumberFormat.NATIONAL
            )
            result.e164_format = phonenumbers.format_number(
                parsed, phonenumbers.PhoneNumberFormat.E164
            )

            tz = timezone.time_zones_for_number(parsed)
            result.timezones = list(tz) if tz else []

            num_type = phonenumbers.number_type(parsed)
            result.line_type = LINE_TYPES.get(num_type, "UNKNOWN")

    except phonenumbers.NumberParseException:
        result.valid = False
        result.errors = 1
        return result

    # Step 2: Try PhoneInfoga if available
    try:
        await _run_phoneinfoga(result, timeout)
    except Exception:
        pass

    return result


async def _run_phoneinfoga(result: PhoneResult, timeout: int):
    """Run PhoneInfoga CLI for additional OSINT."""
    try:
        proc = await asyncio.wait_for(
            asyncio.create_subprocess_exec(
                "phoneinfoga", "scan", "-n", result.e164_format,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            ),
            timeout=10,
        )
        stdout, _ = await asyncio.wait_for(
            proc.communicate(),
            timeout=timeout,
        )

        output = stdout.decode("utf-8", errors="replace")
        for line in output.splitlines():
            line = line.strip()
            if line and not line.startswith("phoneinfoga"):
                result.phoneinfoga_results.append(line)

    except (FileNotFoundError, asyncio.TimeoutError):
        pass


def format_phone_results(result: PhoneResult) -> str:
    """Format results for Telegram message."""
    if not result.valid:
        return (
            f"❌ <b>Невалидный номер</b>\n"
            f"Ввод: <code>{result.number}</code>\n\n"
            f"Проверь формат. Пример: <code>+77001234567</code>"
        )

    lines = [
        f"πŸ"± <b>Phone OSINT</b>",
        f"",
        f"πŸ"Ή Номер: <code>{result.international_format}</code>",
        f"πŸ"Ή E.164: <code>{result.e164_format}</code>",
        f"πŸ"Ή Страна: {result.region}",
        f"πŸ"Ή Оператор: {result.carrier_name}",
        f"πŸ"Ή Тип: {result.line_type}",
    ]

    if result.timezones:
        tz_str = ", ".join(result.timezones[:3])
        lines.append(f"πŸ"Ή Часовой пояс: {tz_str}")

    # Google dork suggestions
    lines.extend([
        f"",
        f"πŸ" <b>Google Dorks</b>",
        f"  β€' <code>\"{result.e164_format}\"</code>",
        f"  β€' <code>\"{result.national_format}\"</code>",
        f"  β€' <code>\"{result.international_format}\"</code>",
    ])

    if result.phoneinfoga_results:
        lines.append(f"\nπŸ"Ž <b>PhoneInfoga</b>")
        for info_line in result.phoneinfoga_results[:20]:
            lines.append(f"  {info_line}")

    return "\n".join(lines)
