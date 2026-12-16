import pytest

from config import TEST_PARTNER


@pytest.mark.smoke
def test_partner_dashboard_opens(partner_dashboard):
    # open_partner_dashboard() + expect_loaded() already check banner, Overview, menu
    assert partner_dashboard.partner_name == TEST_PARTNER


@pytest.mark.smoke
def test_member_approval_dashboard_opens(approval_dashboard):
    # goto() already checks the URL and that the tabs are visible
    pass