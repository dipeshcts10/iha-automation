import re

from playwright.sync_api import Locator, Page, expect

from config import BASE_URL, PAGE_LOAD_TIMEOUT_MS
from pages.partner_dashboard_page import PartnerDashboardPage


class HomeDashboardPage:
    URL = f"{BASE_URL}/home"

    def __init__(self, page: Page) -> None:
        self.page = page
        self.heading = page.get_by_role("heading", name="Super Admin Dashboard")
        # "... · 97 partners · updated 3:21 PM", or while searching "... · 1 of 97 partners · ..."
        self.partner_summary = page.get_by_text(re.compile(r"\d+ partners"))
        self.search_input = page.get_by_role(
            "textbox", name=re.compile(r"Search all dashboards", re.I)
        )

    def open(self) -> None:
        self.page.goto(self.URL)
        self.expect_loaded()

    def search_partners(self, query: str) -> None:
        self.search_input.fill(query)

    def clear_search(self) -> None:
        self.search_input.fill("")

    def partner_card(self, partner_name: str) -> Locator:
        return self.page.get_by_role(
            "link", name=re.compile(rf"\b{re.escape(partner_name)}\b", re.I)
        )

    def open_partner_dashboard(self, partner_name: str) -> PartnerDashboardPage:
        """Search for a partner, click its card and wait for its dashboard."""
        self.search_partners(partner_name)
        self.expect_shown_partner_count(1)
        self.partner_card(partner_name).first.click()
        dashboard = PartnerDashboardPage(self.page, partner_name)
        dashboard.expect_loaded()
        return dashboard

    def get_partner_counts(self) -> tuple[int, int]:
        """(shown, total): '97 partners' → (97, 97), '1 of 97 partners' → (1, 97).

        Waits until the data has loaded (total > 0) before reading.
        """
        expect(self.partner_summary).to_contain_text(
            re.compile(r"(?:\d+ of )?[1-9]\d* partners"), timeout=PAGE_LOAD_TIMEOUT_MS
        )
        text = self.partner_summary.inner_text()
        match = re.search(r"(?:(\d+) of )?(\d+) partners", text)
        assert match, f"Partner summary not understood: {text!r}"
        total = int(match.group(2))
        shown = int(match.group(1)) if match.group(1) else total
        return shown, total

    def expect_loaded(self) -> None:
        expect(self.heading).to_be_visible(timeout=PAGE_LOAD_TIMEOUT_MS)
        expect(self.partner_summary).to_contain_text(
            re.compile(r"[1-9]\d* partners"), timeout=PAGE_LOAD_TIMEOUT_MS
        )

    def expect_shown_partner_count(self, count: int) -> None:
        expect(self.partner_summary).to_contain_text(
            re.compile(rf"\b{count} of \d+ partners"), timeout=PAGE_LOAD_TIMEOUT_MS
        )