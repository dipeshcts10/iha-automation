"""SSO (Keycloak) login screen."""
import re
from datetime import datetime, timedelta, timezone

from playwright.sync_api import Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from config import SSO_APP_HOME_URL, SSO_URL

# The SSO redirect can be slow, so give it more time than Playwright's 5 s default
SLOW = 20_000


class SsoLoginPage:
    URL = SSO_URL

    def __init__(self, page: Page):
        self.page = page
        # Locators from codegen (this Keycloak uses a custom login theme)
        self.username_input = page.get_by_role("textbox", name="Username, Email or Phone")
        self.password_input = page.get_by_role("textbox", name="Password")
        self.sign_in_button = page.get_by_role("button", name="Sign In", exact=True)

        # OTP step: choose email, then type the code
        self.send_code_to_email_button = page.get_by_role("button", name="Send Code to Email")
        # The OTP screen has 6 boxes, one per digit: "Digit 1" ... "Digit 6"
        self.otp_digit_inputs = [
            page.get_by_role("textbox", name=f"Digit {i}", exact=True) for i in range(1, 7)
        ]

        # Keycloak's error message ("Invalid username or password.")
        self.error_message = page.locator("#input-error, .kc-feedback-text, .alert-error")
        # The app's own login form (shown when someone opens the app without a session)
        self.app_login_input = page.get_by_role("textbox", name="Email / Username")

    # ---------- actions ----------
    def open(self):
        """Go to the SSO URL. Keycloak redirects to its login form by itself."""
        # Don't wait for the full "load" event: the account page keeps loading in the background.
        self.page.goto(self.URL, wait_until="commit", timeout=20_000)
        expect(self.username_input).to_be_visible(timeout=20_000)

    def enter_credentials(self, username: str, password: str):
        self.username_input.fill(username)
        self.password_input.fill(password)
        self.sign_in_button.click()

    def enter_otp(self, code: str):
        """Type the code one digit per box. The form submits by itself after the last digit."""
        expect(self.otp_digit_inputs[0]).to_be_visible(timeout=SLOW)
        if len(code) != len(self.otp_digit_inputs):
            raise AssertionError(f"Expected a {len(self.otp_digit_inputs)}-digit code, got '{code}'")
        for box, digit in zip(self.otp_digit_inputs, code):
            box.fill(digit)

    def login(self, username: str, password: str, otp_provider=None):
        self.enter_credentials(username, password)

        # Does this account ask for a code? (the "Send Code to Email" screen)
        try:
            self.send_code_to_email_button.wait_for(state="visible", timeout=30_000)
        except PlaywrightTimeoutError:
            return  # no OTP step for this account

        if otp_provider is None:
            raise AssertionError(f"OTP requested for '{username}' but no otp_provider given")

        # Remember the time just before the email is sent, so we never use an old OTP
        requested_after = datetime.now(timezone.utc) - timedelta(seconds=5)
        self.send_code_to_email_button.click()
        self.enter_otp(otp_provider.get_code(requested_after))

    # ---------- checks ----------
    def expect_landed_on_home(self):
        """After a successful SSO login we should end up on the app home page."""
        expect(self.page).to_have_url(re.compile(re.escape(SSO_APP_HOME_URL)), timeout=10_000)

    def expect_login_failed(self):
        """Keycloak shows its error and we are not on the app home page."""
        expect(self.error_message.first).to_be_visible(timeout=SLOW)
        expect(self.page).not_to_have_url(re.compile(re.escape(SSO_APP_HOME_URL)))

    def expect_still_on_login_form(self):
        """Login did not go through: the Keycloak form is still on screen."""
        expect(self.username_input).to_be_visible(timeout=SLOW)
        expect(self.page).not_to_have_url(re.compile(re.escape(SSO_APP_HOME_URL)))

    def expect_asked_to_log_in(self):
        """A login form is shown: either Keycloak's or the app's own."""
        expect(self.username_input.or_(self.app_login_input).first).to_be_visible(timeout=SLOW)
        expect(self.page).not_to_have_url(re.compile(re.escape(SSO_APP_HOME_URL)))
        
    def expect_logged_in(self, username: str | None = None):
        """After SSO login we are back on the SSO 'My Applications' page, logged in."""
        expect(self.page).to_have_url(re.compile(re.escape(SSO_URL)), timeout=60_000)
        expect(self.page.get_by_role("heading", name="My Applications")).to_be_visible(timeout=SLOW)
        expect(self.page.get_by_role("heading", name=re.compile(r"^Welcome"))).to_be_visible()
        if username:
            # Top-right user button shows the logged-in email
            expect(self.page.get_by_role("button", name=re.compile(re.escape(username)))).to_be_visible()
            
    def open_files_dashboard(self) -> Page:
        """From 'My Applications', open the files app. It opens in a new tab, so return that tab."""
        self.expect_logged_in()
        self.page.get_by_role("button", name="Other").click()      # app category
        with self.page.expect_popup() as popup_info:
            self.page.get_by_role("main").click()                   # codegen's click, see note below
        files_page = popup_info.value
        files_page.wait_for_load_state()
        return files_page