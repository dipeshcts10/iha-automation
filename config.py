"""Reads your settings from the .env file."""
import os

from dotenv import load_dotenv

load_dotenv()


def required(*names: str) -> None:
    """Stop with a clear message if any of these .env values is missing."""
    missing = [name for name in names if not os.getenv(name)]
    if missing:
        raise RuntimeError(f"Fill in {', '.join(missing)} in the .env file")


# ---------- app login (BASE_URL) ----------
required("BASE_URL", "USER_EMAIL", "USER_PASSWORD", "USER_DISPLAY_NAME")

BASE_URL = os.environ["BASE_URL"].rstrip("/")
USER_EMAIL = os.environ["USER_EMAIL"]
USER_PASSWORD = os.environ["USER_PASSWORD"]
USER_DISPLAY_NAME = os.environ["USER_DISPLAY_NAME"]  # name shown in the top-right user menu
OTP_CODE = os.getenv("OTP_CODE", "111111")  # QA default OTP for the app login

# ---------- SSO login (Keycloak) ----------
required("SSO_USERNAME", "SSO_PASSWORD")

SSO_URL = "https://qa-sso.corenroll.com/realms/Corenroll-Test/account"
SSO_APP_HOME_URL = "https://qa-files.corenroll.com/home"
SSO_USERNAME = os.environ["SSO_USERNAME"]
SSO_PASSWORD = os.environ["SSO_PASSWORD"]

# ---------- message center (reads the SSO OTP email) ----------
required("MESSAGE_CENTER_SESSION", "MESSAGE_CENTER_TOKEN", "SSO_OTP_EMAIL")

MESSAGE_CENTER_BASE_URL = "https://qa-api-msg.corenroll.com"
MESSAGE_CENTER_UI_URL = "https://qa-msg.corenroll.com"
MESSAGE_CENTER_SESSION = os.environ["MESSAGE_CENTER_SESSION"]
MESSAGE_CENTER_TOKEN = os.environ["MESSAGE_CENTER_TOKEN"]
SSO_OTP_EMAIL = os.environ["SSO_OTP_EMAIL"]

PAGE_LOAD_TIMEOUT_MS = 20_000
NAVIGATION_TIMEOUT_MS = 60_000
EXPECT_TIMEOUT_MS = 10_000

TEST_PARTNER = "SECURUS"
OTHER_PARTNER = "AGENTRA"

from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
AUTH_STATE_PATH = PROJECT_ROOT / ".auth" / "state.json"
DOWNLOAD_DIR = PROJECT_ROOT / "downloads"