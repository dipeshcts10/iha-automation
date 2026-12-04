"""Shared setup for tests. pytest loads this file automatically."""
import pytest
from playwright.sync_api import Page, expect

from config import OTP_CODE, USER_EMAIL, USER_PASSWORD
from pages.login_page import LoginPage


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