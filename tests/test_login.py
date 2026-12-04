"""Login tests for CoreEnroll QA. Fixtures come from conftest.py."""
import pytest
from playwright.sync_api import Page, expect

from config import USER_EMAIL, USER_PASSWORD
from pages.login_page import LoginPage


# ---------- happy path ----------
def test_login_success(logged_in: LoginPage):
    expect(logged_in.user_menu).to_be_visible()


def test_correct_password_shows_otp(login_page: LoginPage):
    login_page.enter_credentials(USER_EMAIL, USER_PASSWORD)
    expect(login_page.otp_first_box).to_be_visible()


# ---------- wrong credentials (one test, 7 cases) ----------
@pytest.mark.parametrize(
    "email, password",
    [
        pytest.param(USER_EMAIL, "wrong-password-123", id="wrong-password"),
        pytest.param("nobody-xyz@example.com", USER_PASSWORD, id="unknown-email"),
        pytest.param("", USER_PASSWORD, id="empty-email"),
        pytest.param(USER_EMAIL, "", id="empty-password"),
        pytest.param("", "", id="both-empty"),
        pytest.param("not-an-email", USER_PASSWORD, id="invalid-email-format"),
        pytest.param("' OR '1'='1", "' OR '1'='1", id="sql-injection-text"),
    ],
)
def test_invalid_credentials(login_page: LoginPage, email, password):
    login_page.enter_credentials(email, password)
    login_page.expect_not_logged_in()


# ---------- field checks ----------
def test_password_is_hidden(login_page: LoginPage):
    expect(login_page.password_input).to_have_attribute("type", "password")


# ---------- OTP ----------
def test_wrong_otp_does_not_log_in(login_page: LoginPage, page: Page):
    login_page.enter_credentials(USER_EMAIL, USER_PASSWORD)
    login_page.enter_otp("000000")
    page.wait_for_load_state("networkidle")
    expect(login_page.user_menu).not_to_be_visible()


def test_incomplete_otp_does_not_log_in(login_page: LoginPage, page: Page):
    login_page.enter_credentials(USER_EMAIL, USER_PASSWORD)
    login_page.enter_otp("111")  # only 3 of 6 digits
    page.wait_for_load_state("networkidle")
    expect(login_page.user_menu).not_to_be_visible()


# ---------- session ----------
def test_session_survives_refresh(logged_in: LoginPage, page: Page):
    page.reload()
    expect(logged_in.user_menu).to_be_visible()


def test_logout(logged_in: LoginPage):
    logged_in.logout()
    expect(logged_in.user_menu).not_to_be_visible()
    expect(logged_in.email_input).to_be_visible()


def test_page_blocked_after_logout(logged_in: LoginPage, page: Page):
    dashboard_url = page.url
    logged_in.logout()
    page.goto(dashboard_url)
    expect(logged_in.email_input).to_be_visible()
    expect(logged_in.user_menu).not_to_be_visible()