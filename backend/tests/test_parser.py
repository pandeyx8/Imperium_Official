from pathlib import Path

from app.services.parser import SpreadsheetParser

DATA_DIR = Path(__file__).parent / "data"


def test_parse_clean_dataset():
    filepath = DATA_DIR / "dataset1_clean.xlsx"
    file_bytes = filepath.read_bytes()

    parsed = SpreadsheetParser.parse_file(filepath.name, file_bytes)
    assert parsed.primary_sheet_name == "Sheet1"
    assert parsed.parsed_sheet.header_row_index == 0
    assert "Roll No" in parsed.parsed_sheet.columns
    assert "Student Name" in parsed.parsed_sheet.columns
    assert "Package" in parsed.parsed_sheet.columns
    assert len(parsed.parsed_sheet.records) == 6


def test_parse_messy_multi_sheet_dataset():
    filepath = DATA_DIR / "dataset2_messy.xlsx"
    file_bytes = filepath.read_bytes()

    parsed = SpreadsheetParser.parse_file(filepath.name, file_bytes)
    # Asserts candidate placement sheet detected is 'Final Placements' rather than 'Overview & Guidelines'
    assert parsed.primary_sheet_name == "Final Placements"
    # Header was placed on row 3 (0-indexed) after 2 title rows and 1 empty row
    assert parsed.parsed_sheet.header_row_index == 3
    assert "Enrollment Number" in parsed.parsed_sheet.columns
    assert "Candidate Name" in parsed.parsed_sheet.columns
    assert "Annual Package (LPA)" in parsed.parsed_sheet.columns
    assert len(parsed.parsed_sheet.records) == 6


def test_parse_csv_dataset():
    filepath = DATA_DIR / "dataset3_missing.csv"
    file_bytes = filepath.read_bytes()

    parsed = SpreadsheetParser.parse_file(filepath.name, file_bytes)
    assert parsed.parsed_sheet.header_row_index == 0
    assert "Registration No" in parsed.parsed_sheet.columns
    assert "Dept" in parsed.parsed_sheet.columns
    assert len(parsed.parsed_sheet.records) == 6
