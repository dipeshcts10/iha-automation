"""Securus → New Enrollments (Ind and Group): the "Pending Underwriting" tab."""
import re

import pytest
from playwright.sync_api import expect

from pages.new_enrollment_page import NewEnrollmentsPage
from pages.partner_dashboard_page import PartnerDashboardPage

pytestmark = pytest.mark.regression

STATUS = "Pending Underwriting"

# TODO: open the Ind "Pending Underwriting" tab, read the badge under the ID, and put it here.
# Until it is filled in, the badge tests are skipped.
UW_BADGE: str | None = None

# Badge of the tab before it, so we can check rows did NOT stay in Member Review
MEMBER_REVIEW_BADGE = "Pending"


# Known app bug: on the Group list the tab shows (2) but the table has 3 entries.
# TODO: put the real ticket number in the reason. When the bug is fixed these tests
# show as "X" (unexpectedly passed) -- then delete this mark.
GROUP_UW_COUNT_BUG = pytest.mark.xfail(
    reason="BUG-XXX: Group 'Pending Underwriting' tab shows (2) but table has 3 entries",
    strict=False,
)


# ---------- fixtures ----------

@pytest.fixture(params=["Ind", pytest.param("Group", marks=GROUP_UW_COUNT_BUG)])
def enrollments(request, partner_dashboard: PartnerDashboardPage) -> NewEnrollmentsPage:
    """Runs each test on both lists."""
    return partner_dashboard.open_new_enrollments(request.param)


@pytest.fixture
def ind_enrollments(partner_dashboard: PartnerDashboardPage) -> NewEnrollmentsPage:
    return partner_dashboard.open_new_enrollments("Ind")


@pytest.fixture
def uw_tab(enrollments: NewEnrollmentsPage) -> NewEnrollmentsPage:
    """Pending Underwriting open, with at least one record (else skip)."""
    count = enrollments.get_status_count(STATUS)
    if count == 0:
        pytest.skip(f"No records on '{STATUS}' ({enrollments.enrollment_type}) today")
    enrollments.select_status(STATUS)
    return enrollments


def whole_word(text: str) -> re.Pattern:
    """Match `text` as a whole badge, e.g. 'Pending' won't match 'Pending UW'."""
    return re.compile(rf"(?<!\w){re.escape(text)}(?!\s*\w)", re.I)


# ---------- tab and table ----------

def test_uw_tab_is_shown_with_count(enrollments: NewEnrollmentsPage):
    expect(enrollments.status_tab(STATUS)).to_be_visible()
    assert enrollments.get_status_count(STATUS) >= 0


def test_uw_count_matches_table(enrollments: NewEnrollmentsPage):
    tab_count = enrollments.get_status_count(STATUS)
    enrollments.select_status(STATUS)
    assert enrollments.get_total_entries() == tab_count


def test_uw_shows_all_columns(uw_tab: NewEnrollmentsPage):
    for column in uw_tab.columns:
        expect(uw_tab.column_header(column), f"Column {column!r}").to_be_visible()


def test_uw_first_page_row_count(uw_tab: NewEnrollmentsPage):
    total = uw_tab.get_total_entries()
    uw_tab.set_page_size(10)
    # to_have_count retries, so it waits for the table to really shrink to 10
    expect(uw_tab.rows).to_have_count(min(10, total))


def test_uw_empty_tab(enrollments: NewEnrollmentsPage):
    if enrollments.get_status_count(STATUS) != 0:
        pytest.skip(f"'{STATUS}' has records today, so it is not empty")
    enrollments.status_tab(STATUS).click()
    expect(enrollments.entries_info).to_contain_text("Showing 0 to 0 of 0 entries")


def test_uw_pagination(uw_tab: NewEnrollmentsPage):
    total = uw_tab.get_total_entries()
    if total <= 10:
        pytest.skip(f"Only {total} records on '{STATUS}', need more than 10 for 2 pages")
    uw_tab.set_page_size(10)
    expect(uw_tab.rows).to_have_count(10)

    uw_tab.go_to_next_page()
    start, end, _ = uw_tab.get_entries_range()
    assert (start, end) == (11, min(20, total))

    uw_tab.go_to_last_page()
    _, end, _ = uw_tab.get_entries_range()
    assert end == total


# ---------- rows belong to Pending Underwriting (Ind) ----------

def test_ind_uw_rows_show_uw_badge(ind_enrollments: NewEnrollmentsPage):
    if UW_BADGE is None:
        pytest.skip("Fill in UW_BADGE at the top of this file first")
    if ind_enrollments.get_status_count(STATUS) == 0:
        pytest.skip(f"No records on '{STATUS}' today")

    ind_enrollments.select_status(STATUS)
    ind_enrollments.set_page_size(10)
    expected_rows = min(10, ind_enrollments.get_total_entries())
    expect(ind_enrollments.rows).to_have_count(expected_rows)

    for i in range(expected_rows):
        first_cell = ind_enrollments.rows.nth(i).get_by_role("gridcell").first
        expect(first_cell, f"Row {i + 1}").to_contain_text(whole_word(UW_BADGE))
        if UW_BADGE.lower() != MEMBER_REVIEW_BADGE.lower():
            expect(first_cell, f"Row {i + 1} still has the Member Review badge").not_to_contain_text(
                whole_word(MEMBER_REVIEW_BADGE)
            )


def test_ind_uw_members_not_in_member_review(ind_enrollments: NewEnrollmentsPage):
    """A member in Pending Underwriting should not also be in Pending Member Review.
    Only compares the first 100 rows of each tab."""
    for status in (STATUS, "Pending Member Review"):
        if ind_enrollments.get_status_count(status) == 0:
            pytest.skip(f"No records on '{status}' today")

    ind_enrollments.select_status(STATUS)
    ind_enrollments.set_page_size(100)
    expect(ind_enrollments.rows).to_have_count(min(100, ind_enrollments.get_total_entries()))
    uw_ids = set(ind_enrollments.member_ids())

    ind_enrollments.select_status("Pending Member Review")
    ind_enrollments.set_page_size(100)
    expect(ind_enrollments.rows).to_have_count(min(100, ind_enrollments.get_total_entries()))
    review_ids = set(ind_enrollments.member_ids())

    overlap = uw_ids & review_ids
    assert not overlap, f"Members in both tabs: {sorted(overlap)}"