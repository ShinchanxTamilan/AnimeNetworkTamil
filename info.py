import os

API_ID = int(os.environ.get("API_ID", "0"))
API_HASH = os.environ.get("API_HASH", "")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
LOG_CHANNEL = int(os.environ.get("LOG_CHANNEL", "0"))  # e.g. -1001234567890
STREAM_MODE = os.environ.get("STREAM_MODE", "True").lower() == "true"
PORT = int(os.environ.get("PORT", "8080"))
# Public address of this app, e.g. https://yourbot.example.com/  (https:// is added if missing)
# Accepts URL, or common alternative names some hosts use, in this order
_raw_url = ""
for _name in ("URL", "BASE_URL", "APP_URL", "WEBSITE_URL", "RENDER_EXTERNAL_URL",
              "RAILWAY_PUBLIC_DOMAIN", "KOYEB_PUBLIC_DOMAIN"):
    _raw_url = os.environ.get(_name, "").strip()
    if _raw_url.strip("/"):
        break
if _raw_url.strip("/") == "":
    URL = "http://localhost:8080/"
    print("[config] WARNING: the URL variable is empty or missing. Links will be broken until you set it "
          "to your public address, e.g. https://yourbot.example.com/")
else:
    if not _raw_url.startswith(("http://", "https://")):
        _raw_url = "https://" + _raw_url.lstrip("/")
    URL = _raw_url if _raw_url.endswith("/") else _raw_url + "/"
print(f"[config] URL = {URL}")
# Optional: comma-separated Telegram user IDs allowed to use the bot. Empty = everyone.
ALLOWED_USERS = [int(x) for x in os.environ.get("ALLOWED_USERS", "").split(",") if x.strip()]
# Branding shown on the player page
CHANNEL_NAME = os.environ.get("CHANNEL_NAME", "AnimeNetworkTamil")
START_PIC = os.environ.get("START_PIC", "https://i.ibb.co/8gjQJFv4/da6bee925908.jpg")  # set empty to disable
CHANNEL_LINK = os.environ.get("CHANNEL_LINK", "https://t.me/AnimeNetworkTamil")  # e.g. https://t.me/yourchannel (optional)

# ---- Admin / database / force-sub ----
# Telegram user IDs of bot admins, comma-separated
ADMINS = [int(x) for x in os.environ.get("ADMINS", "").split(",") if x.strip()]
# MongoDB connection string (recommended; without it data is kept in a local JSON file that Render wipes on redeploy)
DATABASE_URI = os.environ.get("DATABASE_URI", "")
DATABASE_NAME = os.environ.get("DATABASE_NAME", "filebot")
# Force-subscribe channels, comma-separated: IDs (-100...) or @usernames. Bot must be admin there.
FORCE_SUB = [x.strip() for x in os.environ.get("FORCE_SUB", "").split(",") if x.strip()]
# Web dashboard login (dashboard is disabled if ADMIN_PASSWORD is empty)
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

# ---- Premium / size limit ----
# Files bigger than this need Premium (admins are always allowed)
FREE_LIMIT_GB = float(os.environ.get("FREE_LIMIT_GB", "2"))
FREE_LIMIT = int(FREE_LIMIT_GB * 1024 ** 3)
# Where users go to buy Premium, e.g. https://t.me/youradmin (shown as a button)
PREMIUM_CONTACT = os.environ.get("PREMIUM_CONTACT", "")

# ---- Auto caption + link shortener for channel posts ----
# Channels where the bot (as admin) auto-adds a download link to file captions. Do NOT include LOG_CHANNEL.
AUTO_CHANNELS = [int(x) for x in os.environ.get("AUTO_CHANNELS", "").split(",") if x.strip()]
# Shortener site (e.g. gplinks.in) and your API key from its dashboard. Leave empty to use the plain link.
SHORTENER_URL = os.environ.get("SHORTENER_URL", "").strip()
SHORTENER_API = os.environ.get("SHORTENER_API", "").strip()
# Which link gets shortened: "watch" (player page with stream + download) or "download" (direct file)
SHORT_TARGET = os.environ.get("SHORT_TARGET", "watch").strip().lower()
# Label shown before the link at the end of the caption
CAPTION_TEXT = os.environ.get("CAPTION_TEXT", "Fast Download")
