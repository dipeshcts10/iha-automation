"""Critical SSO (Keycloak) login tests. Fixtures come from conftest.py.

NOTE: Keycloak often has brute-force protection that locks an account after
several failed logins. If the negative tests start locking the SSO user,
ask for a separate SSO test user for them.
"""
import re

import pytest
from playwright.sync_api import Page, expect

from config import SSO_APP_HOME_URL, SSO_PASSWORD, SSO_USERNAME
from pages.sso_login_page import SsoLoginPage
from pages.home_dashboard_page import HomeDashboardPage


# Every test in this file is part of the regression suite
pytestmark = pytest.mark.regression


# ---------- happy path ----------
@pytest.mark.smoke
def test_sso_login_success(sso_logged_in: SsoLoginPage):
    # sso_logged_in (from conftest.py) already logged in, including any OTP
    sso_logged_in.expect_landed_on_home()


# ---------- wrong credentials ----------
@pytest.mark.parametrize(
    "username, password",
    [
        pytest.param(SSO_USERNAME, "wrong-password-123", id="wrong-password"),
        pytest.param("nobody-xyz", SSO_PASSWORD, id="unknown-user"),
    ],
)
def test_sso_wrong_credentials_show_error(sso_login_page: SsoLoginPage, username, password):
    sso_login_page.enter_credentials(username, password)
    sso_login_page.expect_login_failed()


# ---------- empty fields ----------
@pytest.mark.parametrize(
    "username, password",
    [
        pytest.param("", SSO_PASSWORD, id="empty-username"),
        pytest.param(SSO_USERNAME, "", id="empty-password"),
        pytest.param("", "", id="both-empty"),
    ],
)
def test_sso_empty_fields_block_login(sso_login_page: SsoLoginPage, username, password):
    sso_login_page.enter_credentials(username, password)
    sso_login_page.expect_still_on_login_form()


# ---------- access control ----------
def test_sso_home_blocked_without_login(page: Page):
    """Opening the app home with no session must show a login form, not the app."""
    page.goto(SSO_APP_HOME_URL)
    SsoLoginPage(page).expect_asked_to_log_in()
    
@pytest.mark.smoke
def test_sso_login_success(sso_logged_in: SsoLoginPage, page: Page):
    sso_logged_in.expect_logged_in()
   
@pytest.mark.smoke
def test_open_files_dashboard(sso_logged_in: SsoLoginPage):
    files_page = sso_logged_in.open_files_dashboard()
    home = HomeDashboardPage(files_page)      # same page object, now on the popup tab
    home.expect_loaded()
    home.search("securus")
    home.open_partner("SECURUS")
    
def test_explore_other_apps(sso_logged_in: SsoLoginPage, page: Page):
    sso_logged_in.expect_logged_in()
    page.get_by_role("button", name=re.compile(r"^Other")).click()
