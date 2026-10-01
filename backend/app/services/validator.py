from collections import Counter
from typing import Any

try:
    from app.models.analysis import IssueSeverity
except ImportError:
    from backend.app.models.analysis import IssueSeverity


class ValidationResult:
    def __init__(
        self,
        issues: list[dict[str, Any]],
        field_coverage: list[dict[str, Any]],
        has_blocking_errors: bool = False,
    ):
        self.issues = issues
        self.field_coverage = field_coverage
        self.has_blocking_errors = has_blocking_errors


class DataQualityValidator:
    """Production data quality engine for placement datasets."""

    CRITICAL_CANONICAL_FIELDS = (
        ("student_identifier", "Student Identifier", True),
        ("student_name", "Student Name", True),
        ("department", "Department", False),
        ("placement_status", "Placement Status", True),
        ("company_name", "Company Name", False),
        ("package_value", "Package / CTC", False),
    )

    @classmethod
    def analyze_field_coverage(cls, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Calculates exact missing counts and data coverage percentage per canonical field."""
        total_records = len(records)
        if total_records == 0:
            return []

        coverage_list = []
        for field_key, field_label, _ in cls.CRITICAL_CANONICAL_FIELDS:
            missing_count = sum(1 for r in records if r.get(field_key) is None or str(r.get(field_key)).strip() == "")
            present_count = total_records - missing_count
            cov_pct = round((present_count / total_records) * 100.0, 1)

            coverage_list.append(
                {
                    "field": field_key,
                    "field_label": field_label,
                    "total_records": total_records,
                    "missing_count": missing_count,
                    "present_count": present_count,
                    "coverage_percentage": cov_pct,
                }
            )

        return coverage_list

    @classmethod
    def detect_duplicates(cls, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Identifies duplicate students by identifier or name + department combination."""
        issues = []

        # Check student identifiers
        id_counter = Counter(
            str(r["student_identifier"]).strip()
            for r in records
            if r.get("student_identifier") and str(r.get("student_identifier")).strip()
        )
        duplicate_ids = {k: v for k, v in id_counter.items() if v > 1}
        if duplicate_ids:
            total_affected = sum(duplicate_ids.values())
            sample_ids = list(duplicate_ids.keys())[:3]
            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "duplicate_records",
                    "field": "student_identifier",
                    "affected_records": total_affected,
                    "message": f"{total_affected} records share duplicate student identifiers (e.g. {', '.join(sample_ids)}).",
                }
            )

        # Check name + department combinations
        name_dept_counter = Counter(
            f"{str(r.get('student_name', '')).strip().lower()}:::{str(r.get('department', '')).strip().lower()}"
            for r in records
            if r.get("student_name")
        )
        duplicate_names = {k: v for k, v in name_dept_counter.items() if v > 1}
        # Only report name duplicates if no identifier duplication was already flagged
        if duplicate_names and not duplicate_ids:
            total_affected = sum(duplicate_names.values())
            issues.append(
                {
                    "severity": IssueSeverity.INFO.value,
                    "type": "duplicate_names",
                    "field": "student_name",
                    "affected_records": total_affected,
                    "message": f"{total_affected} records share identical student names within the same department.",
                }
            )

        return issues

    @classmethod
    def detect_inconsistencies(cls, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Identifies logical contradictions in placement records."""
        issues = []

        # 1. Placed student with missing company
        placed_no_company = sum(
            1 for r in records if r.get("placement_status") == "PLACED" and not r.get("company_name")
        )
        if placed_no_company > 0:
            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "missing_company_for_placed",
                    "field": "company_name",
                    "affected_records": placed_no_company,
                    "message": f"{placed_no_company} placed records have no company or recruiter assigned.",
                }
            )

        # 2. Placed student with missing package value
        placed_no_package = sum(
            1
            for r in records
            if r.get("placement_status") == "PLACED" and (r.get("package_value") is None or r.get("package_value") == 0)
        )
        if placed_no_package > 0:
            issues.append(
                {
                    "severity": IssueSeverity.INFO.value,
                    "type": "missing_package_for_placed",
                    "field": "package_value",
                    "affected_records": placed_no_package,
                    "message": f"{placed_no_package} placed records have no salary or CTC package specified (excluded from package calculations).",
                }
            )

        # 3. Unplaced student but company or package specified
        unplaced_with_offer = sum(
            1
            for r in records
            if r.get("placement_status") == "UNPLACED" and (r.get("company_name") or r.get("package_value"))
        )
        if unplaced_with_offer > 0:
            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "conflicting_unplaced_status",
                    "field": "placement_status",
                    "affected_records": unplaced_with_offer,
                    "message": f"{unplaced_with_offer} records are marked UNPLACED but contain company or package details.",
                }
            )

        return issues

    @classmethod
    def detect_package_anomalies(cls, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Detects invalid, negative, or extreme numeric packages."""
        issues = []
        valid_packages = [
            r["package_value"]
            for r in records
            if r.get("package_value") is not None and isinstance(r.get("package_value"), (int, float))
        ]

        if not valid_packages:
            return issues

        # Negative or zero packages
        non_positive = sum(1 for p in valid_packages if p <= 0)
        if non_positive > 0:
            issues.append(
                {
                    "severity": IssueSeverity.ERROR.value,
                    "type": "invalid_package_values",
                    "field": "package_value",
                    "affected_records": non_positive,
                    "message": f"{non_positive} records contain impossible non-positive package values (<= 0).",
                }
            )

        # Extremely suspicious packages (> 20 Crores INR or < 50,000 INR annual)
        extreme_packages = sum(1 for p in valid_packages if p > 200000000.0 or (p > 0 and p < 50000.0))
        if extreme_packages > 0:
            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "suspicious_package_values",
                    "field": "package_value",
                    "affected_records": extreme_packages,
                    "message": f"{extreme_packages} records have suspicious package values (< 50,000 INR or > 20 Crores INR).",
                }
            )

        return issues

    @classmethod
    def validate_records(cls, records: list[dict[str, Any]]) -> ValidationResult:
        """Executes full suite of data quality checks on normalized records."""
        issues: list[dict[str, Any]] = []
        total_records = len(records)

        # 1. Total empty dataset check (Blocking)
        if total_records == 0:
            issues.append(
                {
                    "severity": IssueSeverity.ERROR.value,
                    "type": "empty_dataset",
                    "field": None,
                    "affected_records": 0,
                    "message": "The dataset contains zero records.",
                }
            )
            return ValidationResult(issues=issues, field_coverage=[], has_blocking_errors=True)

        # 2. Field coverage analysis
        coverage = cls.analyze_field_coverage(records)

        # 3. Missing critical identifiers check
        missing_identifiers = sum(1 for r in records if not r.get("student_name") and not r.get("student_identifier"))
        if missing_identifiers == total_records:
            issues.append(
                {
                    "severity": IssueSeverity.ERROR.value,
                    "type": "missing_required_fields",
                    "field": "student_name",
                    "affected_records": missing_identifiers,
                    "message": "All records in the dataset lack student names and identifiers. Analysis cannot proceed reliably.",
                }
            )
            return ValidationResult(issues=issues, field_coverage=coverage, has_blocking_errors=True)
        elif missing_identifiers > 0:
            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "missing_required_fields",
                    "field": "student_name",
                    "affected_records": missing_identifiers,
                    "message": f"{missing_identifiers} records have neither a student name nor identifier.",
                }
            )

        # 4. Missing department check
        missing_depts = sum(1 for r in records if not r.get("department"))
        if missing_depts > 0:
            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "missing_value",
                    "field": "department",
                    "affected_records": missing_depts,
                    "message": f"{missing_depts} records have no department or branch specified.",
                }
            )

        # 5. Duplicates
        issues.extend(cls.detect_duplicates(records))

        # 6. Inconsistencies
        issues.extend(cls.detect_inconsistencies(records))

        # 7. Package Anomalies
        issues.extend(cls.detect_package_anomalies(records))

        # Check for blocking errors
        has_blocking = any(i["severity"] == IssueSeverity.ERROR.value for i in issues)

        return ValidationResult(
            issues=issues,
            field_coverage=coverage,
            has_blocking_errors=has_blocking,
        )
