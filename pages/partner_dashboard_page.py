import re

from playwright.sync_api import Locator, Page, expect

from config import PAGE_LOAD_TIMEOUT_MS
from pages.member_list_page import MemberListPage
from pages.new_enrollment_page import NewEnrollmentsPage


class PartnerDashboardPage:
    """A single partner's dashboard, e.g. Securus.

    The partner name is not a heading. It appears as text in the top
    navigation bar ("Securus Dashboard File Management").
    """

    def __init__(self, page: Page, partner_name: str) -> None:
        self.page = page
        self.partner_name = partner_name
        self.partner_name_pattern = re.compile(rf"\b{re.escape(partner_name)}\b", re.I)

        self.banner = page.get_by_role("banner")
        self.overview_heading = page.get_by_role("heading", name="Overview", level=2)
        self.main_menu = page.get_by_role("list", name="Main menu")
        self.open_member_list_link = page.get_by_role("link", name="Open member list")

    def section_heading(self, name: str) -> Locator:
        return self.page.get_by_role("heading", name=name, exact=True)

    def expect_loaded(self) -> None:
        self.page.wait_for_load_state()
        expect(self.page).not_to_have_url(
            re.compile(r"/home/?$"), timeout=PAGE_LOAD_TIMEOUT_MS
        )
        expect(self.banner).to_contain_text(
            self.partner_name_pattern, timeout=PAGE_LOAD_TIMEOUT_MS
        )
        expect(self.overview_heading).to_be_visible(timeout=PAGE_LOAD_TIMEOUT_MS)
        expect(self.main_menu).to_be_visible(timeout=PAGE_LOAD_TIMEOUT_MS)

    def open_new_enrollments(self, enrollment_type: str = "Ind") -> NewEnrollmentsPage:
        """enrollment_type: 'Ind' or 'Group' -> clicks 'Ind - New Enrollments' etc."""
        self.page.get_by_role("button", name=f"{enrollment_type} - New Enrollments").click()
        enrollments = NewEnrollmentsPage(self.page, enrollment_type)
        enrollments.expect_loaded()
        return enrollments

    def open_member_list(self) -> MemberListPage:
        self.open_member_list_link.click()
        member_list = MemberListPage(self.page)
        member_list.expect_loaded()
        return member_list