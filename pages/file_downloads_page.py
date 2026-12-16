from playwright.sync_api import Page, expect

from config import PAGE_LOAD_TIMEOUT_MS
import re


class FileDownloadsPage:
    """File Downloads screen with the Census File section and generate modal."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.census_file_button = page.get_by_role("button", name="Census File Download")
        self.generate_census_trigger = page.get_by_text("Generate Census File")

        self.generate_modal = page.locator("#file-generate-modal")
        self.modal_cancel = self.generate_modal.locator(
            "button", has_text=re.compile(r"^\s*Close\s*$")
        )
        self.modal_confirm = page.locator("#file-generation-confirm")

    def expect_loaded(self) -> None:
        expect(self.census_file_button).to_be_visible(timeout=PAGE_LOAD_TIMEOUT_MS)

    def open_census_section(self) -> None:
        self.census_file_button.click()
        expect(self.generate_census_trigger).to_be_visible(timeout=PAGE_LOAD_TIMEOUT_MS)

    def open_generate_modal(self) -> None:
        self.generate_census_trigger.click()
        expect(self.generate_modal).to_be_visible(timeout=PAGE_LOAD_TIMEOUT_MS)

    def cancel_generate(self) -> None:
        self.modal_cancel.click()
        expect(self.generate_modal).to_be_hidden(timeout=PAGE_LOAD_TIMEOUT_MS)

    def confirm_generate(self) -> None:
        self.modal_confirm.click()
        expect(self.generate_modal).to_be_hidden(timeout=PAGE_LOAD_TIMEOUT_MS)