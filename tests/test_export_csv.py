import csv

from config import DOWNLOAD_DIR

# TODO: fill in the columns the CSV must contain, e.g. ["Rep", "Member", "Status"]
EXPECTED_COLUMNS: list[str] = []


def test_export_csv_downloads_valid_file(approval_dashboard):
    approval_dashboard.select_tab("New enrollments")
    download = approval_dashboard.export_csv()

    assert download.failure() is None, f"Download failed: {download.failure()}"
    assert download.suggested_filename.lower().endswith(".csv"), download.suggested_filename

    DOWNLOAD_DIR.mkdir(exist_ok=True)
    path = DOWNLOAD_DIR / download.suggested_filename
    download.save_as(path)

    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))

    assert rows, "CSV is empty"
    header = [h.strip() for h in rows[0]]
    assert any(header), "CSV has no header row"

    missing = [c for c in EXPECTED_COLUMNS if c not in header]
    assert not missing, f"Missing columns {missing}; got {header}"