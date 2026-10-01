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

    assert ValueNormalizer.normalize_status("Not Placed")[0] == "UNPLACED"
    assert ValueNormalizer.normalize_status("No")[0] == "UNPLACED"
    assert ValueNormalizer.normalize_status("N")[0] == "UNPLACED"
    assert ValueNormalizer.normalize_status("Unplaced")[0] == "UNPLACED"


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
