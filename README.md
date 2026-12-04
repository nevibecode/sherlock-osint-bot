# πŸ•΅οΈ Sherlock OSINT Bot

Full OSINT reconnaissance Telegram bot. Send a username, email, or phone number — get intelligence back.

## Modules

| Module | Engine | Capability |
|--------|--------|-----------|
| πŸ" Username | [Maigret](https://github.com/soxoj/maigret) | Scan 500-3000+ sites for accounts |
| πŸ"§ Email | [Holehe](https://github.com/megadose/holehe) | Check 120+ platforms for registration |
| πŸ"± Phone | [phonenumbers](https://github.com/google/libphonenumber) + [PhoneInfoga](https://github.com/sundowndev/phoneinfoga) | Carrier, country, line type, Google dorks |

## Quick Start

### 1. Get a Telegram Bot Token

Talk to [@BotFather](https://t.me/BotFather) and create a new bot.

### 2. Clone & Configure

```bash
git clone https://github.com/YOUR_USERNAME/sherlock-osint-bot.git
cd sherlock-osint-bot
cp .env.example .env
# Edit .env and paste your bot token
```

### 3. Install & Run

**With pip:**
```bash
pip install -r requirements.txt
python bot.py
```

**With Docker:**
```bash
docker-compose up -d --build
```

## Usage

Just send the bot any of these:

- `darkhan` β†' username search across 500+ sites
- `target@gmail.com` β†' email registration check
- `+77001234567` β†' phone number intelligence

Or use commands:
- `/username <nick>`
- `/email <address>`
- `/phone <number>`
- `/help`

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | required | Your bot token from BotFather |
| `MAX_SITES` | 500 | Number of sites for username scan (up to 3000+) |
| `ADMIN_CHAT_ID` | optional | Admin user ID for notifications |

## Legal Disclaimer

This tool is for educational and authorized security research purposes only. Always ensure you have proper authorization before conducting OSINT on any individual. The developers are not responsible for any misuse.
