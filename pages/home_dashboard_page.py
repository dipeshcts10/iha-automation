"""File Management: Super Admin Dashboard (partner cards + search)."""
import re

from playwright.sync_api import Page, expect

from config import BASE_URL

SLOW = 20_000


class HomeDashboardPage:
    URL = f"{BASE_URL}/home"

    # Sidebar links that open a page directly (Configurations/Notifications expand instead)
    SIDEBAR_LINKS = ["View Logs", "View Logs New", "Dev Portal", "File Navigation"]

    def __init__(self, page: Page):
        self.page = page
        self.heading = page.get_by_role("heading", name="Super Admin Dashboard")
        # "Incoming and outgoing files ... · 98 partners · updated 6:49 PM"
        # or, while searching, "... · 1 of 98 partners · ..."
        self.partner_summary = page.get_by_text(re.compile(r"\d+ partners"))
        self.search_input = page.get_by_role("textbox", name=re.compile(r"Search all dashboards", re.I))

    # ---------- actions ----------
    def open(self):
        self.page.goto(self.URL)
        expect(self.heading).to_be_visible(timeout=SLOW)

    def search(self, text: str):
        self.search_input.fill(text)

    def clear_search(self):
        self.search_input.fill("")

    def partner_card(self, name: str):
        """A partner card, e.g. 'SECURUS'. Cards are links named after the partner."""
        return self.page.get_by_role("link", name=re.compile(rf"\b{re.escape(name)}\b", re.I))

    def open_partner(self, name: str):
        self.partner_card(name).first.click()

    def sidebar_link(self, name: str):
        return self.page.get_by_role("link", name=name, exact=True)

    def partner_counts(self) -> tuple[int, int]:
        """(shown, total) from the summary line: '98 partners' → (98, 98), '1 of 98 partners' → (1, 98).
        Waits until the data has loaded (total > 0) before reading."""
        expect(self.partner_summary).to_contain_text(
            re.compile(r"(?:\d+ of )?[1-9]\d* partners"), timeout=SLOW
        )
        text = self.partner_summary.inner_text()
        match = re.search(r"(?:(\d+) of )?(\d+) partners", text)
        assert match, f"Partner summary not understood: {text!r}"
        total = int(match.group(2))
        shown = int(match.group(1)) if match.group(1) else total
        return shown, total

    # ---------- checks ----------
    def expect_loaded(self):
        expect(self.heading).to_be_visible(timeout=SLOW)
        expect(self.partner_summary).to_contain_text(
            re.compile(r"[1-9]\d* partners"), timeout=SLOW
        )

    def expect_shown_count(self, shown: int):
        expect(self.partner_summary).to_contain_text(re.compile(rf"\b{shown} of \d+ partners"))