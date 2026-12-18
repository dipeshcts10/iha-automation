"""Securus → New Enrollments (Ind and Group): the "Pending Response" tab."""
import re

import pytest
from playwright.sync_api import expect

from pages.new_enrollment_page import NewEnrollmentsPage
from pages.partner_dashboard_page import PartnerDashboardPage

pytestmark = pytest.mark.regression

# TODO: check the exact tab label in the app (e.g. "Pending Response" vs "Pending Member Response").
STATUS = "Pending Response"

# TODO: open the Ind "Pending Response" tab, read the badge under the ID, and put it here.
# Until it is filled in, the badge test is skipped.
RESPONSE_BADGE: str | None = None

# Badges of other tabs. A row on Pending Response must not show any of these.
# Add more as you learn them (e.g. the Pending Underwriting badge once you have it).
OTHER_BADGES: list[str] = ["Pending"]

# Other tabs a member must NOT also be in while on Pending Response.
OTHER_STATUSES = ["Pending Member Review", "Pending Underwriting"]


# ---------- fixtures ----------

@pytest.fixture(params=["Ind", "Group"])
def enrollments(request, partner_dashboard: PartnerDashboardPage) -> NewEnrollmentsPage:
    """Runs each test on both lists."""
    return partner_dashboard.open_new_enrollments(request.param)


@pytest.fixture
def ind_enrollments(partner_dashboard: PartnerDashboardPage) -> NewEnrollmentsPage:
    return partner_dashboard.open_new_enrollments("Ind")


@pytest.fixture
def response_tab(enrollments: NewEnrollmentsPage) -> NewEnrollmentsPage:
    """Pending Response open, with at least one record (else skip)."""
    if enrollments.get_status_count(STATUS) == 0:
        pytest.skip(f"No records on '{STATUS}' ({enrollments.enrollment_type}) today")
    enrollments.select_status(STATUS)
    return enrollments


def whole_word(text: str) -> re.Pattern:
    """Match `text` as a whole badge, e.g. 'Pending' won't match 'Pending UW'."""
    return re.compile(rf"(?<!\w){re.escape(text)}(?!\s*\w)", re.I)


def ids_on_tab(page: NewEnrollmentsPage, status: str, limit: int = 100) -> set[str]:
    """Member IDs on the first `limit` rows of a tab."""
    page.select_status(status)
    page.set_page_size(limit)
    expect(page.rows).to_have_count(min(limit, page.get_total_entries()))
    return set(page.member_ids())


# ---------- tab and table ----------

def test_response_tab_is_shown_with_count(enrollments: NewEnrollmentsPage):
    expect(enrollments.status_tab(STATUS)).to_be_visible()
    assert enrollments.get_status_count(STATUS) >= 0


def test_response_count_matches_table(enrollments: NewEnrollmentsPage):
    tab_count = enrollments.get_status_count(STATUS)
    enrollments.select_status(STATUS)
    assert enrollments.get_total_entries() == tab_count, (
        f"{enrollments.enrollment_type}: tab shows ({tab_count}) "
        f"but table has {enrollments.get_total_entries()} entries"
    )


def test_response_shows_all_columns(response_tab: NewEnrollmentsPage):
    for column in response_tab.columns:
        expect(response_tab.column_header(column), f"Column {column!r}").to_be_visible()


def test_response_first_page_row_count(response_tab: NewEnrollmentsPage):
    total = response_tab.get_total_entries()
    response_tab.set_page_size(10)
    # to_have_count retries, so it waits for the table to really shrink to 10
    expect(response_tab.rows).to_have_count(min(10, total))


def test_response_empty_tab(enrollments: NewEnrollmentsPage):
    if enrollments.get_status_count(STATUS) != 0:
        pytest.skip(f"'{STATUS}' has records today, so it is not empty")
    enrollments.status_tab(STATUS).click()
    expect(enrollments.entries_info).to_contain_text("Showing 0 to 0 of 0 entries")


def test_response_pagination(response_tab: NewEnrollmentsPage):
    total = response_tab.get_total_entries()
    if total <= 10:
        pytest.skip(f"Only {total} records on '{STATUS}', need more than 10 for 2 pages")
    response_tab.set_page_size(10)
    expect(response_tab.rows).to_have_count(10)

    response_tab.go_to_next_page()
    start, end, _ = response_tab.get_entries_range()
    assert (start, end) == (11, min(20, total))

    response_tab.go_to_last_page()
    _, end, _ = response_tab.get_entries_range()
    assert end == total


# ---------- rows belong to Pending Response (Ind) ----------

def test_ind_response_rows_show_response_badge(ind_enrollments: NewEnrollmentsPage):
    if RESPONSE_BADGE is None:
        pytest.skip("Fill in RESPONSE_BADGE at the top of this file first")
    if ind_enrollments.get_status_count(STATUS) == 0:
        pytest.skip(f"No records on '{STATUS}' today")

    ind_enrollments.select_status(STATUS)
    ind_enrollments.set_page_size(10)
    expected_rows = min(10, ind_enrollments.get_total_entries())
    expect(ind_enrollments.rows).to_have_count(expected_rows)

    others = [b for b in OTHER_BADGES if b.lower() != RESPONSE_BADGE.lower()]
    for i in range(expected_rows):
        first_cell = ind_enrollments.rows.nth(i).get_by_role("gridcell").first
        expect(first_cell, f"Row {i + 1}").to_contain_text(whole_word(RESPONSE_BADGE))
        for badge in others:
            expect(first_cell, f"Row {i + 1} still has the {badge!r} badge").not_to_contain_text(
                whole_word(badge)
            )


@pytest.mark.parametrize("other_status", OTHER_STATUSES)
def test_ind_response_members_not_in_other_tab(ind_enrollments: NewEnrollmentsPage, other_status: str):
    """A member in Pending Response should not also be in another pending tab.
    Only compares the first 100 rows of each tab."""
    for status in (STATUS, other_status):
        if ind_enrollments.get_status_count(status) == 0:
            pytest.skip(f"No records on '{status}' today")

    response_ids = ids_on_tab(ind_enrollments, STATUS)
    other_ids = ids_on_tab(ind_enrollments, other_status)

    overlap = response_ids & other_ids
    assert not overlap, f"Members in both '{STATUS}' and '{other_status}': {sorted(overlap)}"