import pytest
from playwright.sync_api import expect


@pytest.mark.parametrize("tab_name", ["New enrollments", "Renewals"])
def test_switch_tabs(approval_dashboard, tab_name):
    approval_dashboard.select_tab(tab_name)


def test_renewal_date_filter(approval_dashboard):
    approval_dashboard.select_tab("Renewals")
    approval_dashboard.set_renewal_date("2026-12-09")


@pytest.mark.parametrize("kind", ["All", "Individual", "Group"])
def test_enrollment_type_filter(approval_dashboard, kind):
    approval_dashboard.select_tab("New enrollments")
    approval_dashboard.filter_enrollment_type(kind)
    # TODO: once you know the table, also assert the data changed, e.g.
    # every visible row shows the selected type.


@pytest.mark.parametrize("kind", ["Individual", "Group"])
def test_rep_breakdown_filter(approval_dashboard, kind):
    approval_dashboard.filter_rep_breakdown(kind)


@pytest.mark.parametrize("view", ["Overall", "Individual", "Group"])
def test_level_report_views(approval_dashboard, view):
    expect(approval_dashboard.level_report_heading).to_be_visible()
    approval_dashboard.set_level_report_view(view)

    assert approval_dashboard.selected_level_report_views() == [view]

def test_view_all_reps_navigates_away(approval_dashboard):
    approval_dashboard.open_all_reps()