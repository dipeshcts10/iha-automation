"""Critical login tests for CoreEnroll QA. Fixtures come from conftest.py.

NOTE: the negative tests use the real test user. If the app locks an account
after several failed attempts, ask for a separate test user for these tests.
"""
import re

import pytest
from playwright.sync_api import Page, expect

from config import OTP_CODE, USER_EMAIL, USER_PASSWORD
from pages.login_page import LoginPage

# Every test in this file is part of the regression suite
pytestmark = pytest.mark.regression


def a_wrong_otp() -> str:
    """A 6-digit code that is always different from the default OTP."""
    return str((int(OTP_CODE) + 1) % 1_000_000).zfill(6)


# ---------- happy path ----------
@pytest.mark.smoke
def test_login_success(logged_in: LoginPage):
    logged_in.expect_logged_in()


@pytest.mark.smoke
def test_correct_credentials_show_otp_screen(login_page: LoginPage):
    login_page.enter_credentials(USER_EMAIL, USER_PASSWORD)
    login_page.expect_otp_screen_shown()


# ---------- wrong credentials ----------
@pytest.mark.parametrize(
    "email, password",
    [
        pytest.param(USER_EMAIL, "wrong-password-123", id="wrong-password"),
        pytest.param("nobody-xyz@example.com", USER_PASSWORD, id="unknown-email"),
    ],
)
def test_wrong_credentials_show_error(login_page: LoginPage, email, password):
    login_page.enter_credentials(email, password)
    login_page.expect_error_shown()  # waits for the error first
    expect(login_page.otp_first_box).not_to_be_visible()


# ---------- empty fields ----------
@pytest.mark.parametrize(
    "email, password",
    [
        pytest.param("", USER_PASSWORD, id="empty-email"),
        pytest.param(USER_EMAIL, "", id="empty-password"),
        pytest.param("", "", id="both-empty"),
    ],
)
def test_empty_fields_block_login(login_page: LoginPage, page: Page, email, password):
    login_page.enter_credentials(email, password)
    page.wait_for_load_state("networkidle")  # let any request finish before checking
    expect(page).to_have_url(re.compile(r"/login"))
    expect(login_page.otp_first_box).not_to_be_visible()
    login_page.expect_login_form_shown()


# ---------- OTP ----------
def test_wrong_otp_shows_error(login_page: LoginPage):
    login_page.enter_credentials(USER_EMAIL, USER_PASSWORD)
    login_page.expect_otp_screen_shown()
    login_page.enter_otp(a_wrong_otp())
    login_page.expect_error_shown()


# ---------- logout & access control ----------
@pytest.mark.smoke
def test_logout(logged_in: LoginPage):
    logged_in.logout()
    logged_in.expect_login_form_shown()


def test_page_blocked_after_logout(logged_in: LoginPage, page: Page):
    """After logout, going back to an inner page must show the login form."""
    dashboard_url = page.url
    assert "/login" not in dashboard_url, f"Expected an inner page after login, got {dashboard_url}"
    logged_in.logout()
    page.goto(dashboard_url)
    logged_in.expect_login_form_shown()


def test_page_blocked_without_login(logged_in: LoginPage, page: Page):
    """Opening an inner page with no session must send the user to login."""
    dashboard_url = page.url
    assert "/login" not in dashboard_url, f"Expected an inner page after login, got {dashboard_url}"
    # Remove the session completely (cookies + browser storage)
    page.context.clear_cookies()
    page.evaluate("localStorage.clear(); sessionStorage.clear();")
    page.goto(dashboard_url)
    logged_in.expect_login_form_shown()