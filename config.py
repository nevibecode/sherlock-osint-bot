import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
MAX_SITES = int(os.getenv("MAX_SITES", "500"))
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "")

# Timeouts
USERNAME_SCAN_TIMEOUT = 300  # 5 min for maigret
EMAIL_SCAN_TIMEOUT = 120     # 2 min for holehe
PHONE_SCAN_TIMEOUT = 60      # 1 min for phone lookup
