"""Super Admin Dashboard: loads, search, partner navigation, sidebar."""
import re

import pytest
from playwright.sync_api import Page, expect

from pages.home_dashboard_page import HomeDashboardPage

pytestmark = pytest.mark.regression


@pytest.mark.smoke
def test_dashboard_loads_with_partners(home_dashboard: HomeDashboardPage):
    home_dashboard.expect_loaded()
    shown, total = home_dashboard.partner_counts()
    assert total > 0, "Dashboard shows no partners"
    assert shown == total, "Without a search, all partners should be shown"


@pytest.mark.smoke
def test_search_filters_partners(home_dashboard: HomeDashboardPage):
    home_dashboard.search("securus")
    home_dashboard.expect_shown_count(1)
    expect(home_dashboard.partner_card("SECURUS").first).to_be_visible()
    expect(home_dashboard.partner_card("AGENTRA")).to_have_count(0)


def test_search_with_no_match_shows_nothing(home_dashboard: HomeDashboardPage):
    home_dashboard.search("zzz-no-such-partner")
    home_dashboard.expect_shown_count(0)
    expect(home_dashboard.partner_card("SECURUS")).to_have_count(0)


def test_clearing_search_shows_all_partners(home_dashboard: HomeDashboardPage):
    _, total = home_dashboard.partner_counts()
    home_dashboard.search("securus")
    home_dashboard.expect_shown_count(1)
    home_dashboard.clear_search()
    expect(home_dashboard.partner_summary).to_contain_text(f"{total} partners")
    expect(home_dashboard.partner_summary).not_to_contain_text(" of ")


@pytest.mark.parametrize("link_name", HomeDashboardPage.SIDEBAR_LINKS)
def test_sidebar_link_opens_page(home_dashboard: HomeDashboardPage, page: Page, link_name):
    start_url = page.url
    home_dashboard.sidebar_link(link_name).click()
    expect(page).not_to_have_url(start_url, timeout=20_000)
    expect(page.get_by_text(re.compile(r"\b(NaN|undefined)\b"))).to_have_count(0)