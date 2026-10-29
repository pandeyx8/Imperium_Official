from app.services.validator import DataQualityValidator


def test_field_coverage_analysis():
    records = [
        {
            "student_identifier": "CS01",
            "student_name": "Aarav",
            "department": "CSE",
            "placement_status": "PLACED",
            "company_name": "Google",
            "package_value": 1200000.0,
        },
        {
            "student_identifier": "CS02",
            "student_name": "Ananya",
            "department": None,
            "placement_status": "PLACED",
            "company_name": "Microsoft",
            "package_value": 1400000.0,
        },
        {
            "student_identifier": "CS03",
            "student_name": "Rohan",
            "department": "ECE",
            "placement_status": "UNPLACED",
            "company_name": None,
            "package_value": None,
        },
    ]

    coverage = DataQualityValidator.analyze_field_coverage(records)
    cov_dict = {c["field"]: c["coverage_percentage"] for c in coverage}

    assert cov_dict["student_identifier"] == 100.0
    assert cov_dict["student_name"] == 100.0
    assert cov_dict["placement_status"] == 100.0
    # Department is missing in 1 of 3 rows (66.7%)
    assert cov_dict["department"] == 66.7
    # Company is missing in 1 of 3 rows (66.7%)
    assert cov_dict["company_name"] == 66.7


def test_detect_duplicates():
    records = [
        {"student_identifier": "REG101", "student_name": "Amit", "department": "CSE"},
        {"student_identifier": "REG101", "student_name": "Amit", "department": "CSE"},
        {"student_identifier": "REG102", "student_name": "Pooja", "department": "ECE"},
    ]

    issues = DataQualityValidator.detect_duplicates(records)
    assert len(issues) == 1
    assert issues[0]["type"] == "duplicate_records"
    assert issues[0]["affected_records"] == 2
    assert "REG101" in issues[0]["message"]


def test_identical_name_with_distinct_roll_numbers_is_not_duplicate():
    records = [
        {"student_identifier": "REG101", "student_name": "Amit", "department": "CSE"},
        {"student_identifier": "REG102", "student_name": "Amit", "department": "CSE"},
    ]

    issues = DataQualityValidator.detect_duplicates(records)

    assert issues == []


def test_identical_name_without_roll_numbers_is_duplicate_candidate():
    records = [
        {"student_name": "Amit", "department": "CSE"},
        {"student_name": "Amit", "department": "CSE"},
    ]

    issues = DataQualityValidator.detect_duplicates(records)

    assert len(issues) == 1
    assert issues[0]["type"] == "duplicate_names"
    assert issues[0]["affected_rows"] == [1, 2]


def test_detect_inconsistencies():
    records = [
        # Placed with no company
        {"student_identifier": "S01", "placement_status": "PLACED", "company_name": None, "package_value": 600000.0},
        # Placed with no package
        {"student_identifier": "S02", "placement_status": "PLACED", "company_name": "TCS", "package_value": None},
        # Unplaced but has offer
        {
            "student_identifier": "S03",
            "placement_status": "UNPLACED",
            "company_name": "Wipro",
            "package_value": 450000.0,
        },
    ]

    issues = DataQualityValidator.detect_inconsistencies(records)
    types = {i["type"] for i in issues}

    assert "missing_company_for_placed" in types
    assert "missing_package_for_placed" in types
    assert "conflicting_unplaced_status" in types


def test_detect_package_anomalies():
    records = [
        {"package_value": -50000.0},
        {"package_value": 500000000.0},  # 50 Crores -> extreme outlier
        {"package_value": 800000.0},
    ]

    issues = DataQualityValidator.detect_package_anomalies(records)
    types = {i["type"] for i in issues}

    assert "invalid_package_values" in types
    assert "suspicious_package_values" in types


def test_empty_dataset_validation():
    res = DataQualityValidator.validate_records([])
    assert res.has_blocking_errors is True
    assert res.issues[0]["type"] == "empty_dataset"
