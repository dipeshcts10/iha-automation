# IHA Automation

## Folder Structure

```
iha-automation/
├── .env                 # your settings & credentials (do not commit)
├── .env.example         # template for .env
├── .gitignore
├── .python-version      # Python 3.14
├── pyproject.toml       # project dependencies
├── uv.lock              # locked package versions
├── pytest.ini           # pytest settings & markers
├── config.py            # reads values from .env
├── conftest.py          # shared fixtures (login_page, logged_in)
├── main.py
├── pages/               # page objects
│   └── login_page.py
├── tests/               # test files (test_*.py)
│   └── test_login.py
└── reports/             # screenshots & traces of failed tests
```

## Setup

```bash
git clone <repo-url>
cd iha-automation
uv sync
uv run playwright install chromium
```

## Environment (.env)

```bash
cp .env.example .env           # create .env (macOS / Linux)
copy .env.example .env         # create .env (Windows)
```

Fill in `.env`:

```dotenv
BASE_URL=https://iha-staging.yourcompany.com
USER_EMAIL=qa.tester@yourcompany.com
USER_PASSWORD=change-me
OTP_CODE=111111
USER_DISPLAY_NAME=QA Tester
```

## Run Tests

```bash
uv run pytest                                   # run all tests
uv run pytest -v                                # verbose output
uv run pytest tests/test_login.py               # run login tests
uv run pytest -k logout                         # run tests matching a name
uv run pytest -m smoke                          # run smoke tests
uv run pytest -m regression                     # run regression tests
uv run pytest --headed                          # show the browser
uv run pytest --headed --slowmo 500             # show the browser, slowed down
uv run pytest -x                                # stop at first failure
uv run pytest --lf                              # re-run last failed tests
```

## Other Browsers

```bash
uv run playwright install firefox               # install Firefox once
uv run pytest --browser firefox                 # run in Firefox
```

## Reports

```bash
uv run pytest --html=reports/report.html --self-contained-html   # HTML report
uv run playwright show-trace reports/<test-folder>/trace.zip     # open a failure trace
```

## Packages

```bash
uv add <package-name>          # add a package
uv sync                        # install/update packages from uv.lock
```