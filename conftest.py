"""Shared setup for tests. pytest loads this file automatically."""
import time
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, expect

from config import (
    MESSAGE_CENTER_BASE_URL,
    MESSAGE_CENTER_SESSION,
    MESSAGE_CENTER_TOKEN,
    MESSAGE_CENTER_UI_URL,
    OTP_CODE,
    SSO_OTP_EMAIL,
    SSO_PASSWORD,
    SSO_USERNAME,
    TEST_PARTNER,
    USER_EMAIL,
    USER_PASSWORD,
)
from pages.home_dashboard_page import HomeDashboardPage
from pages.login_page import LoginPage
from pages.member_approval_dashboard_page import MemberApprovalDashboardPage
from pages.new_enrollment_page import NewEnrollmentsPage
from pages.partner_dashboard_page import PartnerDashboardPage
from pages.sso_login_page import SsoLoginPage
from utils.otp_provider import MessageCenterOtpProvider

# Saved session for the normal (direct) login only. SSO is not stored.
AUTH_FILE = Path(".auth/direct_login.json")
AUTH_MAX_AGE_SEC = 30 * 60  # log in again if the saved session is older than 30 min


def pytest_configure(config):
    config.addinivalue_line("markers", "smoke: fast checks that login and navigation work")
    config.addinivalue_line("markers", "writes_data: creates data in QA (e.g. generates a census file)")


# ---------- normal (direct) login: not stored, for testing the login screen ----------

@pytest.fixture
def login_page(page: Page) -> LoginPage:
    """The login screen, already opened."""
    lp = LoginPage(page)
    lp.open()
    return lp


@pytest.fixture
def logged_in(login_page: LoginPage) -> LoginPage:
    """Fully logged in (password + OTP). Fixtures can use other fixtures."""
    login_page.login(USER_EMAIL, USER_PASSWORD, OTP_CODE)
    expect(login_page.user_menu).to_be_visible()
    return login_page


# ---------- normal (direct) login: stored and reused ----------

def _auth_file_is_fresh() -> bool:
    return AUTH_FILE.exists() and time.time() - AUTH_FILE.stat().st_mtime < AUTH_MAX_AGE_SEC


@pytest.fixture(scope="session")
def direct_login_state(browser: Browser, browser_context_args: dict) -> Path:
    """Log in once with email + password + OTP and save the session to a file."""
    if _auth_file_is_fresh():
        return AUTH_FILE

    context = browser.new_context(**browser_context_args)
    page = context.new_page()
    lp = LoginPage(page)
    lp.open()
    lp.login(USER_EMAIL, USER_PASSWORD, OTP_CODE)
    expect(lp.user_menu).to_be_visible()

    AUTH_FILE.parent.mkdir(exist_ok=True)
    context.storage_state(path=AUTH_FILE)
    context.close()
    return AUTH_FILE


@pytest.fixture
def authed_page(browser: Browser, browser_context_args: dict, direct_login_state: Path):
    """A fresh tab per test that starts already logged in (direct login)."""
    context = browser.new_context(**browser_context_args, storage_state=direct_login_state)
    page = context.new_page()
    yield page
    context.close()


# ---------- SSO login (unchanged, not stored) ----------

@pytest.fixture
def sso_login_page(page: Page) -> SsoLoginPage:
    sso = SsoLoginPage(page)
    sso.open()
    return sso


@pytest.fixture
def sso_logged_in(sso_login_page: SsoLoginPage, otp_provider) -> SsoLoginPage:
    """Logged in through SSO, including the OTP step."""
    sso_login_page.login(SSO_USERNAME, SSO_PASSWORD, otp_provider=otp_provider)
    return sso_login_page


@pytest.fixture(scope="session")
def message_center_api(playwright):
    """One API connection to the message center, logged in like the browser."""
    context = playwright.request.new_context(
        base_url=MESSAGE_CENTER_BASE_URL,
        extra_http_headers={
            "accept": "application/json",
            "cookie": f"__Host-mc_sid={MESSAGE_CENTER_SESSION}",
            "x-msgcenter-token": MESSAGE_CENTER_TOKEN,
            "origin": MESSAGE_CENTER_UI_URL,
            "referer": f"{MESSAGE_CENTER_UI_URL}/",
        },
    )
    yield context
    context.dispose()


@pytest.fixture
def otp_provider(message_center_api) -> MessageCenterOtpProvider:
    return MessageCenterOtpProvider(message_center_api, recipient=SSO_OTP_EMAIL)


# ---------- dashboards (use the stored direct login) ----------

@pytest.fixture
def home_dashboard(authed_page: Page) -> HomeDashboardPage:
    """Logged in (saved direct-login session) and on the Super Admin Dashboard."""
    home = HomeDashboardPage(authed_page)
    home.open()
    return home


@pytest.fixture
def partner_dashboard(home_dashboard: HomeDashboardPage) -> PartnerDashboardPage:
    return home_dashboard.open_partner_dashboard(TEST_PARTNER)


@pytest.fixture(params=["Ind", "Group"], ids=["individual", "group"])
def enrollment_type(request) -> str:
    """Which list to test: 'Ind - New Enrollments' or 'Group - New Enrollments'."""
    return request.param


@pytest.fixture
def new_enrollments(partner_dashboard: PartnerDashboardPage, enrollment_type: str) -> NewEnrollmentsPage:
    return partner_dashboard.open_new_enrollments(enrollment_type)


# ---------- member approval dashboard (NEW) ----------

@pytest.fixture
def approval_dashboard(authed_page: Page) -> MemberApprovalDashboardPage:
    """Logged in (saved direct-login session) and on /member-approval-dashboard."""
    return MemberApprovalDashboardPage(authed_page).goto()