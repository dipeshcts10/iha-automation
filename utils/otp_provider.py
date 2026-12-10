"""Reads the SSO one-time code from the message center.

Flow: list newest OTP emails -> open each by id -> pick the one sent to our
user after we clicked Sign In -> pull the code out of the email HTML.
"""
import re
import time
from datetime import datetime

from playwright.sync_api import APIRequestContext

LIST_PATH = "/api/v1/get-email-log"
BY_ID_PATH = "/api/v1/get-email-log-by-id/{id}"
OTP_CONFIG_NAME = "OTP_CONTENT_CORENROLL_NEW_DEVICE"

# Old template: <p class="otp-code">163169</p>
OTP_PATTERN = re.compile(r'class="otp-code">\s*(\d+)\s*<')
# New template: "Your one-time verification code is: 898303"
OTP_TEXT_PATTERN = re.compile(r"verification code is:?\s*(\d{6})\b", re.IGNORECASE)


class MessageCenterOtpProvider:
    def __init__(self, api: APIRequestContext, recipient: str,
                 timeout_s: int = 60, poll_every_s: int = 3, check_latest: int = 5):
        self.api = api
        self.recipient = recipient.lower()
        self.timeout_s = timeout_s
        self.poll_every_s = poll_every_s
        self.check_latest = check_latest  # how many newest OTP emails to look at

    def get_code(self, requested_after: datetime) -> str:
        """Keep checking until a NEW OTP email for our user arrives, then return the code."""
        deadline = time.monotonic() + self.timeout_s
        reason = "nothing checked yet"

        while time.monotonic() < deadline:
            for email_id in self._latest_otp_email_ids():
                code, reason = self._code_from_email(email_id, requested_after)
                if code:
                    return code
            time.sleep(self.poll_every_s)  # email may not be logged yet

        raise AssertionError(
            f"No new OTP email for {self.recipient} within {self.timeout_s}s (last check: {reason})"
        )

    # ---------- helpers ----------
    def _latest_otp_email_ids(self) -> list[int]:
        response = self.api.get(LIST_PATH, params={
            "perPage": 10,
            "page": 1,
            "email_configuration_name": OTP_CONFIG_NAME,
        })
        if response.status == 401 or response.status == 419:
            raise AssertionError("Message center login expired: update MESSAGE_CENTER_SESSION in .env")
        if not response.ok:
            raise AssertionError(f"Email list API failed: HTTP {response.status} {response.text()[:200]}")

        items = _find_list(response.json())
        ids = sorted((item["id"] for item in items if "id" in item), reverse=True)  # newest first
        return ids[: self.check_latest]

    def _code_from_email(self, email_id: int, requested_after: datetime):
        response = self.api.get(BY_ID_PATH.format(id=email_id))
        if not response.ok:
            return None, f"email {email_id}: HTTP {response.status}"

        data = response.json()["data"]
        log = data["emailLog"]

        recipients = [d["to_email"].lower() for d in log["email_log_details"]]
        if self.recipient not in recipients:
            return None, f"email {email_id} was sent to someone else"

        created_at = datetime.fromisoformat(log["created_at"].replace("Z", "+00:00"))
        if created_at < requested_after:
            return None, f"email {email_id} is from an older login"

        code = _extract_code(data["contentTemplate"]) or _extract_code(data.get("previewContent") or "")
        if not code:
            return None, f"email {email_id}: OTP code not found in content"
        return code, ""


def _extract_code(html: str):
    """Find the 6-digit code in the email (works with the old and new templates)."""
    # 1. Old template: <p class="otp-code">163169</p>
    match = OTP_PATTERN.search(html)
    if match:
        return match.group(1)

    # 2. New template: plain text "... verification code is: 898303"
    text = re.sub(r"<style.*?</style>|<!--.*?-->|<[^>]+>", " ", html, flags=re.S)
    text = " ".join(text.split())
    match = OTP_TEXT_PATTERN.search(text)
    if match:
        return match.group(1)
    return None


def _find_list(body: dict) -> list:
    """The list API wraps emails in a page object; find the list of emails inside it."""
    data = body.get("data", body)
    if isinstance(data, list):
        return data
    for key in ("data", "emailLogs", "email_logs", "items", "records"):
        value = data.get(key)
        if isinstance(value, list):
            return value
        if isinstance(value, dict) and isinstance(value.get("data"), list):
            return value["data"]
    raise AssertionError(f"Could not find the email list in the API response. Keys: {list(data)}")