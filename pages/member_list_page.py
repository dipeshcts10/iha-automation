from playwright.sync_api import Page, expect

from config import PAGE_LOAD_TIMEOUT_MS
from pages.file_downloads_page import FileDownloadsPage


class MemberListPage:
    """Partner member list, reached from 'Open member list'."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.file_downloads_link = page.get_by_role("link", name="File Downloads")
        # TODO: add a locator for the member table / heading once you inspect it,
        # e.g. page.get_by_role("heading", name="Members")

    def expect_loaded(self) -> None:
        self.page.wait_for_load_state()
        expect(self.file_downloads_link).to_be_visible(timeout=PAGE_LOAD_TIMEOUT_MS)

    def open_file_downloads(self) -> FileDownloadsPage:
        self.file_downloads_link.click()
        downloads = FileDownloadsPage(self.page)
        downloads.expect_loaded()
        return downloads