import pytest
from playwright.sync_api import expect

from config import TEST_PARTNER
from pages.home_dashboard_page import HomeDashboardPage
from pages.partner_dashboard_page import PartnerDashboardPage

pytestmark = pytest.mark.regression


@pytest.mark.smoke
def test_open_partner_dashboard_from_search(home_dashboard: HomeDashboardPage):
    # Step by step, so a failure shows exactly which step broke
    home_dashboard.search_partners(TEST_PARTNER)
    home_dashboard.expect_shown_partner_count(1)
    home_dashboard.partner_card(TEST_PARTNER).first.click()

    dashboard = PartnerDashboardPage(home_dashboard.page, TEST_PARTNER)
    dashboard.expect_loaded()
    expect(dashboard.banner).to_contain_text(dashboard.partner_name_pattern)


def test_partner_dashboard_loads(partner_dashboard: PartnerDashboardPage):
    partner_dashboard.expect_loaded()


def test_partner_dashboard_shows_main_sections(partner_dashboard: PartnerDashboardPage):
    for name in ("Overview", "Enrollment", "Rep breakdown", "Level report"):
        expect(partner_dashboard.section_heading(name)).to_be_visible()