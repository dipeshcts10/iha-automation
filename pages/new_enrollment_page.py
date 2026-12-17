import re

from playwright.sync_api import Locator, Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from config import PAGE_LOAD_TIMEOUT_MS

IND_STATUS_TABS = (
    "Pending Member Review",
    "Pending Underwriting",
    "Pending Response",
    "Ready To Activate",
    "Declined by UW",
    "Active",
    "Termed",
    "ALL",
)

GROUP_STATUS_TABS = (
    "Pending Member Review",
    "Pending Docs",
    "Ready For Approval",
    "Pending Underwriting",
    "Pending Response",
    "Pending Signature",
    "Ready To Activate",
    "Declined by UW",
    "Active",
    "Termed",
    "ALL",
)

# Kept so existing imports of STATUS_TABS still work (Ind list)
STATUS_TABS = IND_STATUS_TABS

# Every status that appears on either list, in page order (for parametrizing tests)
ALL_STATUS_TABS = tuple(dict.fromkeys(GROUP_STATUS_TABS + IND_STATUS_TABS))

LISTS = {
    "Ind": {
        "columns": ("ID", "Member", "Dates", "Plan", "Action"),
        "status_tabs": IND_STATUS_TABS,
    },
    "Group": {
        "columns": ("Dates", "Group / Agent", "Contact", "Members", "Notes", "Actions"),
        "status_tabs": GROUP_STATUS_TABS,
    },
}

# True when a tab (or its parent <li>) is the selected one.
# Covers the usual markers: class "active"/"selected", aria-selected, aria-current.
# TODO: check your HTML once (DevTools on a selected tab) and trim this to the real marker.
_IS_ACTIVE_TAB_JS = """
el => [el, el.parentElement].some(n => n && (
    /\\b(active|selected)\\b/i.test(n.className || '') ||
    n.getAttribute('aria-selected') === 'true' ||
    ['page', 'true'].includes(n.getAttribute('aria-current'))
))
"""

_COUNT_RE = re.compile(r"\(([\d,]+)\)")


def _num(n: int) -> str:
    """Regex part that matches a number with or without thousands commas: 4583 or 4,583."""
    return f"({n}|{n:,})"


class NewEnrollmentsPage:
    """Partner dashboard → 'Ind - New Enrollments' or 'Group - New Enrollments' list."""

    def __init__(self, page: Page, enrollment_type: str = "Ind") -> None:
        if enrollment_type not in LISTS:
            raise ValueError(f"enrollment_type must be one of {list(LISTS)}, got {enrollment_type!r}")
        self.page = page
        self.enrollment_type = enrollment_type
        self.columns: tuple[str, ...] = LISTS[enrollment_type]["columns"]
        self.status_tabs: tuple[str, ...] = LISTS[enrollment_type]["status_tabs"]

        # The list is an ARIA grid (rows contain gridcells), not a plain table
        self.grid = page.get_by_role("grid").first
        # Data rows only: the header row has columnheaders, not gridcells.
        # Note: an empty table has one "No data available" row, which also matches.
        self.rows = self.grid.get_by_role("row").filter(has=page.get_by_role("gridcell"))
        # "Showing 1 to 44 of 44 entries"
        self.entries_info = page.get_by_role("status").filter(
            has_text=re.compile(r"Showing .* entries", re.I)
        )
        self.filters_button = page.get_by_role("button", name="Filters")

        # "Show [50] entries" dropdown -- CSS ids come from DataTables' own markup
        self.page_size_select = page.locator("#data-table_length select, .dataTables_length select").first

        # Pagination bar: First / Previous / 1 2 3 ... 92 / Next / Last (DataTables markup)
        self.pagination = page.locator("#data-table_paginate, .dataTables_paginate").first
        self.first_button = self.pagination.get_by_text("First", exact=True)
        self.previous_button = self.pagination.get_by_text("Previous", exact=True)
        self.next_button = self.pagination.get_by_text("Next", exact=True)
        self.last_button = self.pagination.get_by_text("Last", exact=True)

    # ---------- locators ----------

    def _tab(self, name: str) -> Locator:
        # Word boundary after the name so e.g. "Active" can't match "Activated ..."
        # TODO: if a menu/sidebar link starts with the same text, scope this to the
        #       tab bar, e.g. self.page.locator(".nav-tabs").get_by_role(...)
        pattern = re.compile(rf"^\s*{re.escape(name)}(?!\w)", re.I)
        return (
            self.page.get_by_role("link", name=pattern)
            .or_(self.page.get_by_role("tab", name=pattern))
            .first
        )

    def status_tab(self, status: str) -> Locator:
        return self._tab(status)

    def column_header(self, name: str) -> Locator:
        # Playwright writes the regex into the selector as /.../, so a bare "/"
        # (as in "Group / Agent") would end it early -- escape it.
        pattern = re.escape(name).replace("/", r"\/")
        return self.grid.get_by_role(
            "columnheader", name=re.compile(rf"^\s*{pattern}\b", re.I)
        )

    def member_row(self, member_id: str) -> Locator:
        return self.rows.filter(has_text=member_id)

    # ---------- actions ----------

    def select_sub_partner(self, name: str) -> None:
        """'Overall', 'Nuera' or 'Enroll Prime'."""
        tab = self._tab(name)
        tab.click()
        self._wait_until_active(tab)
        self.expect_table_loaded()

    def select_status(self, status: str) -> None:
        tab = self.status_tab(status)
        expect(tab).to_be_visible(timeout=PAGE_LOAD_TIMEOUT_MS)

        # Read the count only if the tab has one (ALL may not).
        # Waits briefly for it, since counts can load after the tab text.
        count = None
        try:
            expect(tab).to_contain_text(_COUNT_RE, timeout=3_000)
            count = int(_COUNT_RE.search(tab.inner_text()).group(1).replace(",", ""))
        except AssertionError:
            pass

        tab.click()
        # Without this, a tab whose count equals the previous tab's count would
        # "pass" against the old table before it reloads.
        self._wait_until_active(tab)
        self.expect_table_loaded()
        if count is not None:
            self.expect_total_entries(count)

    def _wait_until_active(self, tab: Locator) -> None:
        try:
            self.page.wait_for_function(
                _IS_ACTIVE_TAB_JS,
                arg=tab.element_handle(timeout=PAGE_LOAD_TIMEOUT_MS),
                timeout=PAGE_LOAD_TIMEOUT_MS,
            )
        except PlaywrightTimeoutError:
            raise AssertionError(
                f"Tab {tab.inner_text()!r} was clicked but never looked selected. "
                "Check how a selected tab is marked in the HTML and update _IS_ACTIVE_TAB_JS."
            ) from None

    # ---------- reading values ----------

    def get_status_count(self, status: str) -> int:
        """'Pending Member Review (44)' → 44"""
        tab = self.status_tab(status)
        expect(tab).to_contain_text(_COUNT_RE, timeout=PAGE_LOAD_TIMEOUT_MS)
        match = _COUNT_RE.search(tab.inner_text())
        assert match, f"No count in tab {status!r}: {tab.inner_text()!r}"
        return int(match.group(1).replace(",", ""))

    def get_total_entries(self) -> int:
        """'Showing 1 to 44 of 44 entries' → 44"""
        return self.get_entries_range()[2]

    def get_entries_range(self) -> tuple[int, int, int]:
        """'Showing 51 to 100 of 4,583 entries' → (51, 100, 4583)"""
        text = self.entries_info.inner_text()
        match = re.search(r"Showing\s+([\d,]+)\s+to\s+([\d,]+)\s+of\s+([\d,]+)", text)
        assert match, f"Entries text not understood: {text!r}"
        start, end, total = (int(g.replace(",", "")) for g in match.groups())
        return start, end, total

    def member_ids(self) -> list[str]:
        """Ind list only, current page only.
        First cell of each row: '10033939 User ID 193803 Pending' → '10033939'."""
        # One browser call for all rows (instead of one call per row)
        first_cells = self.rows.evaluate_all(
            "rows => rows.map(r => (r.querySelector('[role=gridcell], td') || {}).innerText || '')"
        )
        return [m.group(0) for text in first_cells if (m := re.search(r"\d+", text))]

    def get_page_size(self) -> int:
        return int(self.page_size_select.input_value())

    # ---------- page size & pagination ----------

    def set_page_size(self, size: int) -> None:
        """Choose 10 / 25 / 50 / 100 in 'Show [..] entries' and wait for the table."""
        _, _, total = self.get_entries_range()
        self.page_size_select.select_option(str(size))
        expect(self.page_size_select).to_have_value(str(size))
        # Wait for the new END value -- "Showing 1 to" was already there before the change
        end = min(size, total)
        self._wait_for_range(1 if total else 0, end)

    def go_to_next_page(self) -> None:
        start, _, total = self.get_entries_range()
        size = self.get_page_size()
        self.next_button.click()
        new_start = start + size
        self._wait_for_range(new_start, min(new_start + size - 1, total))

    def go_to_previous_page(self) -> None:
        start, _, _ = self.get_entries_range()
        size = self.get_page_size()
        self.previous_button.click()
        new_start = max(start - size, 1)
        self._wait_for_range(new_start, new_start + size - 1)

    def go_to_first_page(self) -> None:
        _, _, total = self.get_entries_range()
        size = self.get_page_size()
        self.first_button.click()
        self._wait_for_range(1 if total else 0, min(size, total))

    def go_to_last_page(self) -> None:
        _, _, total = self.get_entries_range()
        size = self.get_page_size()
        last_start = ((total - 1) // size) * size + 1 if total else 0
        self.last_button.click()
        self._wait_for_range(last_start, total)

    def go_to_page(self, number: int) -> None:
        _, _, total = self.get_entries_range()
        size = self.get_page_size()
        new_start = (number - 1) * size + 1
        assert new_start <= total, f"Page {number} doesn't exist: only {total} entries at {size} per page"
        self.pagination.get_by_text(str(number), exact=True).click()
        self._wait_for_range(new_start, min(new_start + size - 1, total))

    def _wait_for_range(self, start: int, end: int) -> None:
        """Wait until the table shows 'Showing <start> to <end> of ...' (the new page has loaded)."""
        expect(self.entries_info).to_contain_text(
            re.compile(rf"Showing\s+{_num(start)}\s+to\s+{_num(end)}\s+of"),
            timeout=PAGE_LOAD_TIMEOUT_MS,
        )

    # ---------- checks ----------

    def expect_total_entries(self, count: int) -> None:
        """Wait until 'Showing ... of N entries' shows `count` (retries while the table reloads)."""
        expect(self.entries_info).to_contain_text(
            re.compile(rf"of\s+{_num(count)}\s+entries"), timeout=PAGE_LOAD_TIMEOUT_MS
        )

    def expect_loaded(self, statuses: tuple[str, ...] | None = None) -> None:
        """Check the given status tabs (default: all tabs of this list) and the table are shown."""
        for status in self.status_tabs if statuses is None else statuses:
            expect(self.status_tab(status), f"Status tab {status!r} not shown").to_be_visible(
                timeout=PAGE_LOAD_TIMEOUT_MS
            )
        self.expect_table_loaded()

    def expect_table_loaded(self) -> None:
        first_column = self.columns[0]  # "ID" on Ind, "Dates" on Group
        expect(
            self.column_header(first_column), f"Table header {first_column!r} not shown"
        ).to_be_visible(timeout=PAGE_LOAD_TIMEOUT_MS)
        expect(self.entries_info, "'Showing ... entries' text not shown").to_be_visible(
            timeout=PAGE_LOAD_TIMEOUT_MS
        )