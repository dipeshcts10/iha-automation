# SSO OTP Automation via Message Center API

Dec 8, 2026 · @Dipesh

## Overview

The SSO login test now passes end to end, including the email OTP step: the test reads the one-time code from the QA message center API instead of a person typing it.

- **System under test:** Keycloak SSO, realm `Corenroll-Test` on `qa-sso.corenroll.com`.
- **OTP source:** the message center API on `qa-api-msg.corenroll.com`, which logs every email the platform sends.
- **Stack:** Python, pytest, pytest-playwright, uv, python-dotenv.
- **Result:** `test_sso_login_success` logs in, fetches the code, fills the 6 digit boxes and lands on the SSO "My Applications" page.

## Message center API

Two GET endpoints are used: one lists recent emails, the other returns one email with its HTML. Base URL: `https://qa-api-msg.corenroll.com`. They were found in the browser's DevTools Network tab (Fetch/XHR) on `https://qa-msg.corenroll.com`.

| Endpoint | Purpose | Parameters used |
| --- | --- | --- |
| `GET /api/v1/get-email-log` | List newest emails | `perPage=10`, `page=1`, `email_configuration_name=OTP_CONTENT_CORENROLL_NEW_DEVICE` |
| `GET /api/v1/get-email-log-by-id/{id}` | One email with its content | `id` from the list |

### Authentication

Both endpoints need two values copied from a logged-in browser session. Values are kept in `.env`, never in code or chat.

| Header | Holds | Lifetime |
| --- | --- | --- |
| `cookie: __Host-mc_sid=<value>` | Message center session ID | Ends on logout or after inactivity |
| `x-msgcenter-token: <value>` | Extra API token | Unknown; ask a developer |

The fixture also sends `accept: application/json`, `origin: https://qa-msg.corenroll.com` and `referer: https://qa-msg.corenroll.com/`.

### Response fields used (by-id endpoint)

| Field | Used for |
| --- | --- |
| `data.emailLog.email_log_details[].to_email` | Check the email went to the test user |
| `data.emailLog.created_at` | Check the email is newer than this login (UTC, ends in `Z`) |
| `data.emailLog.email_configuration.email_configuration_name` | Identify the OTP email type |
| `data.contentTemplate` | Email body HTML that holds the code |
| `data.previewContent` | Full email HTML, fallback source for the code |

`sent_date` is in US Eastern time, so the code uses `created_at` (UTC) instead.

## Configuration

Secrets live in `.env` (listed in `.gitignore`); `config.py` loads them with `python-dotenv`.

| Setting | Where | Value |
| --- | --- | --- |
| `MESSAGE_CENTER_SESSION` | `.env` | Value after `__Host-mc_sid=` |
| `MESSAGE_CENTER_TOKEN` | `.env` | Value of `x-msgcenter-token` |
| `SSO_OTP_EMAIL` | `.env` | Address the OTP is sent to |
| `MESSAGE_CENTER_BASE_URL` | `config.py` | `https://qa-api-msg.corenroll.com` |
| `MESSAGE_CENTER_UI_URL` | `config.py` | `https://qa-msg.corenroll.com` |
| `OTP_CONFIG_NAME` | `utils/otp_provider.py` | `OTP_CONTENT_CORENROLL_NEW_DEVICE` |

Install the extra package with `uv add --dev python-dotenv`.

When the session cookie expires, the list API returns 401 or 419 and the test fails with "Message center login expired". Fix: log in to the message center again and copy fresh values into `.env`.

## Code structure

Three files carry the OTP work: a provider that talks to the API, fixtures that wire it in, and the login page object that uses it.

| File | Part | What it does |
| --- | --- | --- |
| `utils/otp_provider.py` | `MessageCenterOtpProvider.get_code(requested_after)` | Polls every 3 s for up to 60 s; returns the code or fails with the last reason |
| `utils/otp_provider.py` | `_latest_otp_email_ids()` | Calls the list API, returns the 5 newest IDs |
| `utils/otp_provider.py` | `_code_from_email(id, requested_after)` | Calls the by-id API; checks recipient and `created_at`; extracts the code |
| `utils/otp_provider.py` | `_extract_code(html)` | Reads the code from either email template |
| `utils/otp_provider.py` | `_find_list(body)` | Finds the email list inside the paged response |
| `conftest.py` | `message_center_api` (session scope) | Playwright API request context with the auth headers |
| `conftest.py` | `otp_provider` | Builds the provider for `SSO_OTP_EMAIL` |
| `conftest.py` | `sso_logged_in` | Calls `login(..., otp_provider=otp_provider)` |
| `pages/sso_login_page.py` | `login()` | Signs in, clicks "Send Code to Email", fetches and enters the code |
| `pages/sso_login_page.py` | `enter_otp(code)` | Fills boxes "Digit 1" to "Digit 6"; the form submits itself |
| `pages/sso_login_page.py` | `expect_logged_in()` | Checks the SSO account URL and the "My Applications" heading |

### Code extraction patterns

| Template | Configuration name | How the code appears | Pattern |
| --- | --- | --- | --- |
| New device (current) | `OTP_CONTENT_CORENROLL_NEW_DEVICE` | "Your one-time verification code is: 898303" | `verification code is:?\s*(\d{6})` on text with tags removed |
| Old | `OTP_SEND_EMAIL_KEY` | `<p class="otp-code">163169</p>` | `class="otp-code">\s*(\d+)\s*<` |

A loose "any 6 digits" fallback was rejected: the email also holds a date and time ("2026 11:14") and an IP address that could be misread as the code.

### Login page locators (custom Keycloak theme)

| Element | Locator |
| --- | --- |
| Username | `get_by_role("textbox", name="Username, Email or Phone")` |
| Password | `get_by_role("textbox", name="Password")` |
| Sign in | `get_by_role("button", name="Sign In", exact=True)` |
| Send code | `get_by_role("button", name="Send Code to Email")` |
| OTP digits | `get_by_role("textbox", name="Digit 1" … "Digit 6", exact=True``)` |

Eight problems were found on 8 Dec 2026, in the order they appeared; all are fixed.

| # | Symptom | Cause | Fix |
| --- | --- | --- | --- |
| 1 | Setup ERROR: `#username` not visible | Custom Keycloak theme, no default IDs | Locators from `playwright codegen` |
| 2 | `AttributeError` on `SsoLoginPage` | Old and new code mixed in the file | Replaced the whole file |
| 3 | "OTP requested … but no otp\_provider given" | `sso_logged_in` did not pass the provider | Added `otp_provider` to the fixture |
| 4 | No OTP email sent | Extra "Send Code to Email" step | `login()` clicks it before fetching |
| 5 | "No new OTP email" though the email arrived | Filter used `OTP_SEND_EMAIL_KEY`; new emails use `OTP_CONTENT_CORENROLL_NEW_DEVICE` | Changed `OTP_CONFIG_NAME` |
| 6 | Code not found in email | New template has no `otp-code` class | `_extract_code` with a text pattern |
| 7 | Code fetched but not typed | 6 separate digit boxes, no submit button | `enter_otp` fills "Digit 1" to "Digit 6" |
| 8 | FAILED: URL not `qa-files.corenroll.com/home` | Login returns to the SSO account page | New `expect_logged_in()` check |

Time zones were checked and are not a problem: `created_at` is UTC and is compared with the computer's clock in UTC.

## How to run and verify

Run the smoke login with `uv run pytest -m smoke --headed`; a pass shows the 6 boxes filled automatically and the "My Applications" page.

| Goal | Command |
| --- | --- |
| Smoke login, visible browser | `uv run pytest -m smoke --headed` |
| All SSO tests | `uv run pytest tests/test_sso_login.py` |
| Show the provider's failure reason | `uv run pytest -m smoke -k test_sso_login_success 2>&1 \| Select-String "last check"` |
| Open a failure trace | `uv run playwright show-trace reports/<test-folder>/trace.zip` |
| Record new locators | `uv run playwright codegen https://qa-sso.corenroll.com/realms/Corenroll-Test/account` |

Screenshots and traces are saved to `reports/` only for failed tests (`pytest.ini`: `--screenshot only-on-failure`, `--tracing retain-on-failure`, `--output reports`).

The provider's `AssertionError` ends with `last check: …`, which names the reason: an older login, someone else's email, code not found, or an HTTP error.

## Security notes and follow-ups

The setup works, but it depends on a copied browser session and exposes some sensitive data, so four follow-ups remain.

- [ ] Change the SSO test user's password; it was shared in plain text during setup.
- [ ] Ask a developer for a fixed message center API key or service account, so tests stop depending on a session cookie that expires.
- [ ] Report to developers: `get-email-log-by-id` returns `email_setting_password` (encrypted SMTP password), and `header_token` in responses matches the `x-msgcenter-token` value.
- [ ] Keep `.env` out of Git and never paste API responses, cookies or tokens into chats or tickets. The new-device email also contains the user's IP address and location.

Other notes:

- Each UI login sends a real OTP email and takes about 20–30 s. Later tests should log in once and reuse a saved session (Playwright `storage_state`).
- `SSO_APP_HOME_URL` (`https://qa-files.corenroll.com/home`) stays for future tests that open the Files app after SSO.
- The `PytestRemovedIn10Warning` about the `base_url` fixture is unrelated; move that fixture into `conftest.py` as a plain function to clear it.
