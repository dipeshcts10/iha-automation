"""Reads your settings from the .env file."""
import os

from dotenv import load_dotenv

load_dotenv()

BASE_URL = (os.getenv("BASE_URL") or "").rstrip("/")
USER_EMAIL = os.getenv("USER_EMAIL", "")
USER_PASSWORD = os.getenv("USER_PASSWORD", "")
OTP_CODE = os.getenv("OTP_CODE", "111111")
USER_DISPLAY_NAME = os.getenv("USER_DISPLAY_NAME", "")

if not BASE_URL or not USER_EMAIL or not USER_PASSWORD:
    raise RuntimeError("Fill in BASE_URL, USER_EMAIL and USER_PASSWORD in the .env file")