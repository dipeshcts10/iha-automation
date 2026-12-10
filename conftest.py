"""Shared setup for tests. pytest loads this file automatically."""
import pytest
from playwright.sync_api import Page, expect

from config import OTP_CODE, USER_EMAIL, USER_PASSWORD
from pages.login_page import LoginPage

from config import SSO_USERNAME, SSO_PASSWORD
from pages.sso_login_page import SsoLoginPage
from pages.home_dashboard_page import HomeDashboardPage

from config import (
    MESSAGE_CENTER_BASE_URL,
    MESSAGE_CENTER_SESSION,
    MESSAGE_CENTER_TOKEN,
    MESSAGE_CENTER_UI_URL,
    SSO_OTP_EMAIL,
    SSO_PASSWORD,
    SSO_USERNAME,
)
from utils.otp_provider import MessageCenterOtpProvider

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

@pytest.fixture
def home_dashboard(logged_in, page: Page) -> HomeDashboardPage:
    """Logged in and on the Super Admin Dashboard."""
    home = HomeDashboardPage(page)
    home.open()
    return home