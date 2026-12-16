import re

from playwright.sync_api import Locator, Page, expect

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
        # Data rows only: the header row has columnheaders, not gridcells
        self.rows = self.grid.get_by_role("row").filter(has=page.get_by_role("gridcell"))
        # "Showing 1 to 44 of 44 entries"
        self.entries_info = page.get_by_role("status").filter(
            has_text=re.compile(r"Showing .* entries", re.I)
        )
        self.filters_button = page.get_by_role("button", name="Filters")

        # "Show [50] entries" dropdown (DataTables puts it in #data-table_length)
        self.page_size_select = page.locator("#data-table_length select, .dataTables_length select").first

        # Pagination bar: First / Previous / 1 2 3 ... 92 / Next / Last
        self.pagination = page.locator("#data-table_paginate, .dataTables_paginate").first
        self.first_button = self.pagination.get_by_text("First", exact=True)
        self.previous_button = self.pagination.get_by_text("Previous", exact=True)
        self.next_button = self.pagination.get_by_text("Next", exact=True)
        self.last_button = self.pagination.get_by_text("Last", exact=True)

    # ---------- locators ----------

    def _tab(self, name: str) -> Locator:
        pattern = re.compile(rf"^\s*{re.escape(name)}", re.I)
        return (
            self.page.get_by_role("link", name=pattern)
            .or_(self.page.get_by_role("tab", name=pattern))
            .first
        )

    def status_tab(self, status: str) -> Locator:
        return self._tab(status)
    
    def column_header(self, name: str) -> Locator:
        pattern = re.escape(name).replace("/", r"\/")   # <- the fix
        return self.grid.get_by_role(
            "columnheader", name=re.compile(rf"^\s*{pattern}\b", re.I)
        )

    def member_row(self, member_id: str) -> Locator:
        return self.rows.filter(has_text=member_id)

    # ---------- actions ----------

    def select_sub_partner(self, name: str) -> None:
        """'Overall', 'Nuera' or 'Enroll Prime'."""
        self._tab(name).click()
        self.expect_table_loaded()

    def select_status(self, status: str) -> None:
        tab = self.status_tab(status)
        expect(tab).to_be_visible(timeout=PAGE_LOAD_TIMEOUT_MS)

        # "Pending Member Review (44)" → 44 (some tabs, e.g. ALL, may have no count)
        match = re.search(r"\(([\d,]+)\)", tab.inner_text())

        tab.click()
        self.expect_table_loaded()

        # Wait until the table really shows this tab's records
        if match:
            self.expect_total_entries(int(match.group(1).replace(",", "")))

    # ---------- reading values ----------

    def get_status_count(self, status: str) -> int:
        """'Pending Member Review (44)' → 44"""
        tab = self.status_tab(status)
        expect(tab).to_contain_text(re.compile(r"\([\d,]+\)"), timeout=PAGE_LOAD_TIMEOUT_MS)
        match = re.search(r"\(([\d,]+)\)", tab.inner_text())
        assert match, f"No count in tab {status!r}: {tab.inner_text()!r}"
        return int(match.group(1).replace(",", ""))

    def get_total_entries(self) -> int:
        """'Showing 1 to 44 of 44 entries' → 44"""
        text = self.entries_info.inner_text()
        match = re.search(r"of\s+([\d,]+)\s+entries", text)
        assert match, f"Entries text not understood: {text!r}"
        return int(match.group(1).replace(",", ""))

    def member_ids(self) -> list[str]:
        """Ind list only. First cell of each row: '10033939 User ID 193803 Pending' → '10033939'."""
        ids = []
        for i in range(self.rows.count()):
            first_cell = self.rows.nth(i).get_by_role("gridcell").first.inner_text()
            match = re.search(r"\d+", first_cell)
            if match:
                ids.append(match.group(0))
        return ids

    def get_entries_range(self) -> tuple[int, int, int]:
        """'Showing 51 to 100 of 4,583 entries' → (51, 100, 4583)"""
        text = self.entries_info.inner_text()
        match = re.search(r"Showing\s+([\d,]+)\s+to\s+([\d,]+)\s+of\s+([\d,]+)", text)
        assert match, f"Entries text not understood: {text!r}"
        start, end, total = (int(g.replace(",", "")) for g in match.groups())
        return start, end, total

    def get_page_size(self) -> int:
        return int(self.page_size_select.input_value())

    # ---------- page size & pagination ----------

    def set_page_size(self, size: int) -> None:
        """Choose 10 / 25 / 50 / 100 in 'Show [..] entries' and wait for the table."""
        self.page_size_select.select_option(str(size))
        expect(self.page_size_select).to_have_value(str(size))
        self._wait_for_start(1)

    def go_to_next_page(self) -> None:
        start, _, _ = self.get_entries_range()
        size = self.get_page_size()
        self.next_button.click()
        self._wait_for_start(start + size)

    def go_to_previous_page(self) -> None:
        start, _, _ = self.get_entries_range()
        size = self.get_page_size()
        self.previous_button.click()
        self._wait_for_start(start - size)

    def go_to_first_page(self) -> None:
        self.first_button.click()
        self._wait_for_start(1)

    def go_to_last_page(self) -> None:
        _, _, total = self.get_entries_range()
        size = self.get_page_size()
        last_start = ((total - 1) // size) * size + 1
        self.last_button.click()
        self._wait_for_start(last_start)

    def go_to_page(self, number: int) -> None:
        size = self.get_page_size()
        self.pagination.get_by_text(str(number), exact=True).click()
        self._wait_for_start((number - 1) * size + 1)

    def _wait_for_start(self, start: int) -> None:
        """Wait until the table shows 'Showing <start> to ...' (i.e. the new page has loaded)."""
        expect(self.entries_info).to_contain_text(
            re.compile(rf"Showing\s+({start}|{start:,})\s+to"), timeout=PAGE_LOAD_TIMEOUT_MS
        )

    # ---------- checks ----------

    def expect_total_entries(self, count: int) -> None:
        """Wait until 'Showing ... of N entries' shows `count` (retries while the table reloads)."""
        expect(self.entries_info).to_contain_text(
            re.compile(rf"of\s+({count}|{count:,})\s+entries"), timeout=PAGE_LOAD_TIMEOUT_MS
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