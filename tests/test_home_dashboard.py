import pytest
from playwright.sync_api import expect

from config import OTHER_PARTNER, TEST_PARTNER
from pages.home_dashboard_page import HomeDashboardPage

pytestmark = pytest.mark.regression

NONEXISTENT_PARTNER = "zzz-no-such-partner"


@pytest.mark.smoke
def test_dashboard_loads_with_partners(home_dashboard: HomeDashboardPage):
    shown, total = home_dashboard.get_partner_counts()
    assert total > 0, "Dashboard shows no partners"
    assert shown == total, "Without a search, all partners should be shown"


@pytest.mark.smoke
def test_search_filters_partners(home_dashboard: HomeDashboardPage):
    home_dashboard.search_partners(TEST_PARTNER.lower())
    home_dashboard.expect_shown_partner_count(1)
    expect(home_dashboard.partner_card(TEST_PARTNER).first).to_be_visible()
    expect(home_dashboard.partner_card(OTHER_PARTNER)).to_have_count(0)


def test_search_with_no_match_shows_nothing(home_dashboard: HomeDashboardPage):
    home_dashboard.search_partners(NONEXISTENT_PARTNER)
    home_dashboard.expect_shown_partner_count(0)
    expect(home_dashboard.partner_card(TEST_PARTNER)).to_have_count(0)


def test_clearing_search_shows_all_partners(home_dashboard: HomeDashboardPage):
    _, total = home_dashboard.get_partner_counts()
    home_dashboard.search_partners(TEST_PARTNER)
    home_dashboard.expect_shown_partner_count(1)
    home_dashboard.clear_search()
    expect(home_dashboard.partner_summary).to_contain_text(f"{total} partners")
    expect(home_dashboard.partner_summary).not_to_contain_text(" of ")