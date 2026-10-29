from app.services.normalizer import (
    ColumnNormalizer,
    DatasetProcessor,
    ValueNormalizer,
)


def test_column_matching():
    # Test typical variations matching
    col1, score1 = ColumnNormalizer.match_column("Candidate Name")
    assert col1 == "student_name"
    assert score1 >= 0.85

    col2, score2 = ColumnNormalizer.match_column("Enrollment Number")
    assert col2 == "student_identifier"
    assert score2 >= 0.85

    col3, score3 = ColumnNormalizer.match_column("Annual Package (LPA)")
    assert col3 == "package_value"
    assert score3 >= 0.85

    col4, score4 = ColumnNormalizer.match_column("Placed (Y/N)")
    assert col4 == "placement_status"
    assert score4 >= 0.70

    col5, score5 = ColumnNormalizer.match_column("Recruiter Name")
    assert col5 == "company_name"
    assert score5 >= 0.85


def test_column_matching_handles_inconsistent_headers_and_nonessential_columns():
    reg_code, reg_score = ColumnNormalizer.match_column("Reg Code")
    assert reg_code == "student_identifier"
    assert reg_score >= 0.75

    hired_by, hired_score = ColumnNormalizer.match_column("Hired By")
    assert hired_by == "company_name"
    assert hired_score >= 0.75

    passing_year, year_score = ColumnNormalizer.match_column("Passing Year")
    assert passing_year == "placement_period"
    assert year_score >= 0.80

    extra_col, extra_score = ColumnNormalizer.match_column("Remarks")
    assert extra_col is None
    assert extra_score == 0.0


def test_column_matching_handles_grouped_complex_sections():
    grouped_headers = [
        "Student & Academic Details - S. No.",
        "Student & Academic Details - Roll No / Scholar ID",
        "Student & Academic Details - Student Name",
        "Student & Academic Details - Programme",
        "Student & Academic Details - Branch / Dept.",
        "Recruitment / Offer Details - Company / Employer",
        "Recruitment / Offer Details - Job Profile / Designation",
        "Recruitment / Offer Details - Offer Status",
        "Compensation Details - CTC (LPA)",
        "Status & Follow-up - Student Opted Out?",
    ]

    expected = [
        (None, 0.0),
        ("student_identifier", 0.75),
        ("student_name", 0.85),
        ("programme", 0.85),
        ("department", 0.85),
        ("company_name", 0.80),
        (None, 0.0),
        ("placement_status", 0.80),
        ("package_value", 0.80),
        (None, 0.0),
    ]

    for header, (expected_field, minimum_score) in zip(grouped_headers, expected):
        field, score = ColumnNormalizer.match_column(header)
        assert field == expected_field
        if expected_field is None:
            assert score == 0.0
        else:
            assert score >= minimum_score


def test_package_normalization():
    # "8 LPA" -> 800000.0
    val1, _ = ValueNormalizer.normalize_package("8 LPA")
    assert val1 == 800000.0

    # "₹8.5 LPA" -> 850000.0
    val2, _ = ValueNormalizer.normalize_package("₹8.5 LPA")
    assert val2 == 850000.0

    # "6,50,000" -> 650000.0
    val3, _ = ValueNormalizer.normalize_package("6,50,000")
    assert val3 == 650000.0

    # "800000" -> 800000.0
    val4, _ = ValueNormalizer.normalize_package("800000")
    assert val4 == 800000.0

    # "18.5" -> 1850000.0 (small float interpreted as LPA)
    val5, _ = ValueNormalizer.normalize_package("18.5")
    assert val5 == 1850000.0

    # None / empty
    val6, _ = ValueNormalizer.normalize_package(None)
    assert val6 is None


def test_status_normalization():
    assert ValueNormalizer.normalize_status("Placed")[0] == "PLACED"
    assert ValueNormalizer.normalize_status("PLACED")[0] == "PLACED"
    assert ValueNormalizer.normalize_status("Yes")[0] == "PLACED"
    assert ValueNormalizer.normalize_status("Y")[0] == "PLACED"
    assert ValueNormalizer.normalize_status("Selected")[0] == "PLACED"
    assert ValueNormalizer.normalize_status("Offer Received")[0] == "PLACED"
    assert ValueNormalizer.normalize_status("Offer Released")[0] == "PLACED"

    assert ValueNormalizer.normalize_status("Not Placed")[0] == "UNPLACED"
    assert ValueNormalizer.normalize_status("No")[0] == "UNPLACED"
    assert ValueNormalizer.normalize_status("N")[0] == "UNPLACED"
    assert ValueNormalizer.normalize_status("Unplaced")[0] == "UNPLACED"


def test_unknown_explicit_status_is_not_inferred_from_package():
    processed = DatasetProcessor.process_records(
        columns=["Student Name", "Status", "Package"],
        column_mappings={
            "Student Name": "student_name",
            "Status": "placement_status",
            "Package": "package_value",
        },
        raw_records=[{"Student Name": "Aarav", "Status": "Ineligible", "Package": "8 LPA"}],
    )

    assert processed[0]["normalized_data"]["placement_status"] == "UNKNOWN"


def test_department_and_company_normalization():
    assert ValueNormalizer.normalize_department("Computer Science") == "CSE"
    assert ValueNormalizer.normalize_department("CSE") == "CSE"
    assert ValueNormalizer.normalize_department("information technology") == "IT"

    # Preserves specific company names without merging
    assert ValueNormalizer.normalize_company("Google") == "Google"
    assert ValueNormalizer.normalize_company("google india") == "Google India"


def test_dataset_record_processing():
    columns = [
        "Enrollment Number",
        "Candidate Name",
        "Recruiter",
        "Annual Package (LPA)",
        "Placed (Y/N)",
    ]
    mappings = {
        "Enrollment Number": "student_identifier",
        "Candidate Name": "student_name",
        "Recruiter": "company_name",
        "Annual Package (LPA)": "package_value",
        "Placed (Y/N)": "placement_status",
    }
    raw_records = [
        {
            "Enrollment Number": "MIT001",
            "Candidate Name": "Rahul",
            "Recruiter": "Amazon",
            "Annual Package (LPA)": "24 LPA",
            "Placed (Y/N)": "Yes",
        }
    ]

    processed = DatasetProcessor.process_records(columns, mappings, raw_records)
    assert len(processed) == 1
    assert processed[0]["is_valid"] is True
    norm_data = processed[0]["normalized_data"]
    assert norm_data["student_name"] == "Rahul"
    assert norm_data["package_value"] == 2400000.0
    assert norm_data["placement_status"] == "PLACED"
    # Raw record preserved
    assert processed[0]["raw_data"]["Annual Package (LPA)"] == "24 LPA"
