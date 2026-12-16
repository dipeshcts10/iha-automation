import re

from playwright.sync_api import Download, Locator, Page, expect

from config import BASE_URL, PAGE_LOAD_TIMEOUT_MS

# How the app marks the selected toggle button. Inspect a selected button in
# DevTools: if it uses a CSS class instead (e.g. "active"), change
# expect_selected_button() below.
SELECTED_ATTR = "aria-pressed"


class MemberApprovalDashboardPage:
    URL_PATH = "/member-approval-dashboard"

    def __init__(self, page: Page) -> None:
        self.page = page

        # Tabs
        self.new_enrollments_tab = page.get_by_role("tab", name="New enrollments")
        self.renewals_tab = page.get_by_role("tab", name="Renewals")

        # Filters
        self.enrollment_type_group = page.get_by_role("group", name="Enrollment type")
        self.rep_breakdown = page.get_by_role("region", name="Rep breakdown")
        self.renewal_date = page.get_by_role("textbox", name="Renewal date")
        self.rep_search = page.get_by_role("searchbox", name="Search rep")

        # Actions / sections
        self.export_csv_button = page.get_by_role("button", name="Export CSV")
        self.level_report_heading = page.get_by_role("heading", name="Level report")
        self.level_report_view_group = page.get_by_role("group", name="Level report view")
        self.view_all_reps_link = page.get_by_role("link", name="View all Reps")

    # ---------- navigation ----------
    def goto(self) -> "MemberApprovalDashboardPage":
        self.page.goto(f"{BASE_URL}{self.URL_PATH}")
        self.expect_loaded()
        return self

    def expect_loaded(self) -> None:
        expect(self.page).to_have_url(
            re.compile(re.escape(self.URL_PATH)), timeout=PAGE_LOAD_TIMEOUT_MS
        )
        expect(self.new_enrollments_tab).to_be_visible(timeout=PAGE_LOAD_TIMEOUT_MS)

    # ---------- tabs ----------
    def tab(self, name: str) -> Locator:
        return self.page.get_by_role("tab", name=name)

    def select_tab(self, name: str) -> None:
        tab = self.tab(name)
        tab.click()
        expect(tab).to_have_attribute("aria-selected", "true")

    # ---------- toggle buttons ----------
    @staticmethod
    def expect_selected_button(button: Locator) -> None:
        expect(button).to_have_attribute(SELECTED_ATTR, "true")

    def enrollment_type_button(self, kind: str) -> Locator:
        return self.enrollment_type_group.get_by_role("button", name=kind, exact=True)

    def filter_enrollment_type(self, kind: str) -> None:
        """kind: 'All' | 'Individual' | 'Group'"""
        button = self.enrollment_type_button(kind)
        button.click()
        self.expect_selected_button(button)

    def rep_breakdown_button(self, kind: str) -> Locator:
        return self.rep_breakdown.get_by_role("button", name=kind, exact=True)

    def filter_rep_breakdown(self, kind: str) -> None:
        button = self.rep_breakdown_button(kind)
        button.click()
        self.expect_selected_button(button)

    def level_report_button(self, view: str) -> Locator:
        return self.level_report_view_group.get_by_role("button", name=view, exact=True)

    def set_level_report_view(self, view: str) -> None:
        """view: 'Overall' | 'Individual' | 'Group'"""
        button = self.level_report_button(view)
        button.click()
        # This group marks the selected button with class "is-on" (not aria-pressed)
        expect(button).to_have_class(re.compile(r"\bis-on\b"))

    def selected_level_report_views(self) -> list[str]:
        """Names of the Level report buttons that are currently on."""
        return [
            b.inner_text().strip()
            for b in self.level_report_view_group.get_by_role("button").all()
            if "is-on" in (b.get_attribute("class") or "").split()
        ]

    # ---------- inputs ----------
    def set_renewal_date(self, iso_date: str) -> None:
        """iso_date: 'YYYY-MM-DD'"""
        self.renewal_date.fill(iso_date)
        expect(self.renewal_date).to_have_value(iso_date)

    def search_rep(self, text: str) -> None:
        self.rep_search.fill(text)

    # ---------- actions ----------
    def export_csv(self) -> Download:
        with self.page.expect_download() as download_info:
            self.export_csv_button.click()
        return download_info.value

    def open_all_reps(self) -> None:
        self.view_all_reps_link.click()
        expect(self.page).not_to_have_url(
            re.compile(re.escape(self.URL_PATH) + r"/?$"), timeout=PAGE_LOAD_TIMEOUT_MS
        )