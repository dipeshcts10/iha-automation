"""Everything about the login screen (including OTP) lives here."""
import re

from playwright.sync_api import Page, expect

from config import BASE_URL, USER_DISPLAY_NAME


class LoginPage:
    URL = f"{BASE_URL}/login"

    def __init__(self, page: Page):
        self.page = page
        # Locators taken from your codegen recording
        self.email_input = page.get_by_role("textbox", name="Email / Username")
        self.password_input = page.get_by_role("textbox", name="Password")
        self.sign_in_button = page.get_by_role("button", name="Sign In")
        self.otp_first_box = page.get_by_role("textbox", name="Digit 1")
        # The user menu at the top right (shows after a successful login)
        self.user_menu = page.get_by_role("link", name=re.compile(USER_DISPLAY_NAME, re.I))        
        self.sign_out_link = page.get_by_role("link", name="Sign out")

    def open(self):
        self.page.goto(self.URL)

    def enter_credentials(self, email: str, password: str):
        """Step 1 of login: email + password, then Sign In."""
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.sign_in_button.click()

    def enter_otp(self, code: str):
        """Step 2 of login: type each digit into its own box (Digit 1 ... Digit 6)."""
        for position, digit in enumerate(code, start=1):
            self.page.get_by_role("textbox", name=f"Digit {position}").fill(digit)

    def login(self, email: str, password: str, otp: str):
        """Full login: credentials + OTP."""
        self.enter_credentials(email, password)
        self.enter_otp(otp)

    def logout(self):
        self.user_menu.click()
        self.sign_out_link.click()
        
    def expect_not_logged_in(self):
        """Still on the login form: no OTP screen, no user menu."""
        self.page.wait_for_load_state("networkidle")
        expect(self.otp_first_box).not_to_be_visible()
        expect(self.user_menu).not_to_be_visible()
        expect(self.email_input).to_be_visible()