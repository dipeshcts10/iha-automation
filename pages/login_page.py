"""Everything about the app login screen (including OTP) lives here."""
import re

from playwright.sync_api import Page, expect

from config import BASE_URL, USER_DISPLAY_NAME

SLOW = 20_000  # the OTP screen and redirects can take a few seconds


class LoginPage:
    URL = f"{BASE_URL}/login"

    def __init__(self, page: Page):
        self.page = page

        # Login form
        self.email_input = page.get_by_role("textbox", name="Email / Username")
        self.password_input = page.get_by_role("textbox", name="Password")
        self.sign_in_button = page.get_by_role("button", name="Sign In")

        # OTP screen: 6 boxes, "Digit 1" ... "Digit 6"
        self.otp_first_box = page.get_by_role("textbox", name="Digit 1", exact=True)

        # Error shown for wrong credentials / wrong OTP
        self.error_message = page.get_by_text(
            re.compile(r"invalid|incorrect|wrong|not found|not matched|failed|required", re.I)
        ).first

        # User menu at the top right (shows after a successful login)
        self.user_menu = page.get_by_role("link", name=re.compile(re.escape(USER_DISPLAY_NAME), re.I))
        self.sign_out_link = page.get_by_role("link", name="Sign out")

    # ---------- actions ----------
    def open(self):
        self.page.goto(self.URL, wait_until="domcontentloaded")
        expect(self.email_input).to_be_visible(timeout=SLOW)

    def enter_credentials(self, email: str, password: str):
        """Step 1 of login: email + password, then Sign In."""
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.sign_in_button.click()

    def enter_otp(self, code: str):
        """Step 2 of login: one digit per box. Waits for the OTP screen first."""
        expect(self.otp_first_box).to_be_visible(timeout=SLOW)
        for position, digit in enumerate(code, start=1):
            self.page.get_by_role("textbox", name=f"Digit {position}", exact=True).fill(digit)

    def login(self, email: str, password: str, otp: str):
        """Full login: credentials + OTP (QA accepts the default OTP)."""
        self.enter_credentials(email, password)
        self.enter_otp(otp)

    def logout(self):
        self.user_menu.click()
        self.sign_out_link.click()

    # ---------- checks ----------
    def expect_logged_in(self):
        """The user menu with the user's name is visible."""
        expect(self.user_menu).to_be_visible(timeout=SLOW)

    def expect_otp_screen_shown(self):
        """Credentials were accepted and the OTP boxes are on screen."""
        expect(self.otp_first_box).to_be_visible(timeout=SLOW)

    def expect_login_form_shown(self):
        """The login form is on screen and the user is not logged in."""
        expect(self.email_input).to_be_visible(timeout=SLOW)
        expect(self.user_menu).not_to_be_visible()

    def expect_error_shown(self):
        """An error message is visible and the user is not logged in."""
        expect(self.error_message).to_be_visible(timeout=SLOW)
        expect(self.user_menu).not_to_be_visible()