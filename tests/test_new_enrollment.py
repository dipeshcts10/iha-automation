"""Securus → New Enrollments (Ind and Group): page size, pagination, tab counts and status badges."""
import pytest
from playwright.sync_api import expect

from pages.new_enrollment_page import GROUP_STATUS_TABS, IND_STATUS_TABS, NewEnrollmentsPage
from pages.partner_dashboard_page import PartnerDashboardPage

pytestmark = pytest.mark.regression

# "ALL" exists on both lists and has many records, so it always has several pages
BIG_TAB = "ALL"

# Status tabs without "ALL" (ALL mixes every status)
IND_TABS = [t for t in IND_STATUS_TABS if t != "ALL"]
GROUP_TABS = [t for t in GROUP_STATUS_TABS if t != "ALL"]

# Badge text under the ID in each row, per status tab (Ind list only).
# TODO: open each tab, read the badge, then remove the "#" and fill it in.
IND_STATUS_BADGES = {
    "Pending Member Review": "Pending",
    # "Pending Underwriting": "?",
    # "Pending Response": "?",
    # "Ready To Activate": "?",
    # "Declined by UW": "?",
    # "Active": "?",
    "Termed": "TERMED",
}


# ---------- fixtures ----------

@pytest.fixture
def big_tab(new_enrollments: NewEnrollmentsPage) -> NewEnrollmentsPage:
    """New Enrollments (Ind and Group) with the ALL tab open."""
    new_enrollments.select_status(BIG_TAB)
    expect(new_enrollments.rows.first).to_be_visible()
    return new_enrollments


@pytest.fixture
def ind_enrollments(partner_dashboard: PartnerDashboardPage) -> NewEnrollmentsPage:
    """Only the Ind list."""
    return partner_dashboard.open_new_enrollments("Ind")


@pytest.fixture
def group_enrollments(partner_dashboard: PartnerDashboardPage) -> NewEnrollmentsPage:
    """Only the Group list."""
    return partner_dashboard.open_new_enrollments("Group")


# ---------- show entries (Ind and Group) ----------

def test_default_page_size_is_50(new_enrollments: NewEnrollmentsPage):
    assert new_enrollments.get_page_size() == 50


@pytest.mark.parametrize("size", [10, 25, 100])
def test_change_page_size(big_tab: NewEnrollmentsPage, size: int):
    big_tab.set_page_size(size)
    start, end, total = big_tab.get_entries_range()

    expected = min(size, total)
    assert (start, end) == (1, expected), f"Expected 'Showing 1 to {expected}', got {start} to {end}"
    expect(big_tab.rows).to_have_count(expected)


# ---------- pagination (Ind and Group) ----------

def test_next_page(big_tab: NewEnrollmentsPage):
    size = big_tab.get_page_size()
    page1_ids = big_tab.member_ids() if big_tab.enrollment_type == "Ind" else None

    big_tab.go_to_next_page()

    start, end, total = big_tab.get_entries_range()
    assert start == size + 1
    assert end == min(size * 2, total)
    expect(big_tab.rows).to_have_count(end - start + 1)
    if page1_ids is not None:
        assert not set(page1_ids) & set(big_tab.member_ids()), "Same member on page 1 and page 2"


def test_previous_page_goes_back(big_tab: NewEnrollmentsPage):
    first_row_before = big_tab.rows.first.inner_text()

    big_tab.go_to_next_page()
    big_tab.go_to_previous_page()

    start, _, _ = big_tab.get_entries_range()
    assert start == 1
    assert big_tab.rows.first.inner_text() == first_row_before


def test_last_page(big_tab: NewEnrollmentsPage):
    big_tab.go_to_last_page()

    start, end, total = big_tab.get_entries_range()
    assert end == total, f"Last page should end at {total}, ends at {end}"
    expect(big_tab.rows).to_have_count(end - start + 1)


def test_first_page_after_last(big_tab: NewEnrollmentsPage):
    big_tab.go_to_last_page()
    big_tab.go_to_first_page()

    start, _, _ = big_tab.get_entries_range()
    assert start == 1


def test_click_page_number(big_tab: NewEnrollmentsPage):
    size = big_tab.get_page_size()
    big_tab.go_to_page(3)

    start, _, _ = big_tab.get_entries_range()
    assert start == size * 2 + 1


# ---------- Ind list ----------

@pytest.mark.parametrize("status", IND_TABS)
def test_ind_tab_count_matches_table(ind_enrollments: NewEnrollmentsPage, status: str):
    tab_count = ind_enrollments.get_status_count(status)
    ind_enrollments.select_status(status)
    # Retries until the table has switched to this tab
    ind_enrollments.expect_total_entries(tab_count)


@pytest.mark.parametrize("status, badge", list(IND_STATUS_BADGES.items()))
def test_ind_rows_match_selected_status(ind_enrollments: NewEnrollmentsPage, status: str, badge: str):
    tab_count = ind_enrollments.get_status_count(status)
    if tab_count == 0:
        pytest.skip(f"No records on '{status}' today")

    ind_enrollments.select_status(status)
    ind_enrollments.expect_total_entries(tab_count)
    ind_enrollments.set_page_size(10)  # checking 10 rows is enough and faster
    expect(ind_enrollments.rows.first).to_be_visible()

    for i in range(ind_enrollments.rows.count()):
        first_cell = ind_enrollments.rows.nth(i).get_by_role("gridcell").first
        expect(first_cell, f"Row {i + 1} on '{status}' tab").to_contain_text(badge, ignore_case=True)


# ---------- Group list ----------

def test_group_shows_all_status_tabs(group_enrollments: NewEnrollmentsPage):
    group_enrollments.expect_loaded()  # every Group tab + the table


def test_group_shows_all_columns(group_enrollments: NewEnrollmentsPage):
    for column in group_enrollments.columns:
        expect(group_enrollments.column_header(column), f"Column {column!r}").to_be_visible()


@pytest.mark.parametrize("status", GROUP_TABS)
def test_group_tab_count_matches_table(group_enrollments: NewEnrollmentsPage, status: str):
    tab_count = group_enrollments.get_status_count(status)
    group_enrollments.select_status(status)
    group_enrollments.expect_total_entries(tab_count)