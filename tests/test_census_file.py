import pytest
from playwright.sync_api import expect

from config import PAGE_LOAD_TIMEOUT_MS


@pytest.fixture
def file_downloads(partner_dashboard):
    return partner_dashboard.open_member_list().open_file_downloads()


def test_generate_census_modal_opens_and_cancels(file_downloads):
    file_downloads.open_census_section()
    file_downloads.open_generate_modal()
    file_downloads.cancel_generate()

