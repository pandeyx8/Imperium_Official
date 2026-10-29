"""
Production data quality and cross-column validation engine for placement datasets.
Performs pre-analytics auditing of normalized records:
- Missing critical fields & field coverage
- Duplicate candidate & identifier consistency
- Cross-column placement status vs company and package
- Compensation outlier and unit validation
- Offer date vs joining date logic
- Audit trail with affected row numbers, original/normalized values, and severity
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from typing import Any

try:
    from app.models.analysis import IssueSeverity
except ImportError:
    from app.models.analysis import IssueSeverity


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
            missing_count = sum(
                1 for r in records if r.get(field_key) is None or str(r.get(field_key)).strip() == ""
            )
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
    def detect_duplicates(
        cls,
        records: list[dict[str, Any]],
        raw_records: list[dict[str, Any]] | None = None,
        sheet_name: str = "Sheet1",
    ) -> list[dict[str, Any]]:
        """Identifies duplicate students by identifier or name + department combination."""
        issues = []

        # Map student identifiers to row indices and record details
        id_to_rows: dict[str, list[int]] = defaultdict(list)
        id_to_names: dict[str, set[str]] = defaultdict(set)
        id_to_placements: dict[str, list[tuple[str | None, Any]]] = defaultdict(list)

        for idx, r in enumerate(records):
            row_num = idx + 1
            raw_id = r.get("student_identifier")
            if raw_id is not None and str(raw_id).strip():
                clean_id = str(raw_id).strip()
                id_to_rows[clean_id].append(row_num)
                if r.get("student_name"):
                    id_to_names[clean_id].add(str(r["student_name"]).strip())
                if r.get("placement_status") == "PLACED":
                    id_to_placements[clean_id].append((r.get("company_name"), r.get("package_value")))

        # 1. Duplicate Identifiers
        duplicate_ids = {k: rows for k, rows in id_to_rows.items() if len(rows) > 1}
        if duplicate_ids:
            total_affected = sum(len(rows) for rows in duplicate_ids.values())
            all_affected_rows = [row for rows in duplicate_ids.values() for row in rows]
            sample_ids = list(duplicate_ids.keys())[:3]
            sample_details = []
            for sample_id in sample_ids:
                rows = duplicate_ids[sample_id]
                sample_details.append({
                    "student_identifier": sample_id,
                    "rows": rows[:5],
                    "count": len(rows),
                    "reason": f"Identifier appears {len(rows)} times",
                })

            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "duplicate_records",
                    "field": "student_identifier",
                    "affected_records": total_affected,
                    "affected_rows": all_affected_rows[:50],
                    "sheet_name": sheet_name,
                    "sample_details": sample_details,
                    "message": f"{total_affected} records share duplicate student identifiers (e.g. {', '.join(sample_ids)}).",
                }
            )

        # 2. Inconsistent Name vs Student Identifier (e.g. same Roll No, conflicting names)
        inconsistent_names = {k: names for k, names in id_to_names.items() if len(names) > 1}
        if inconsistent_names:
            total_affected = sum(len(id_to_rows[k]) for k in inconsistent_names)
            sample_details = [
                {
                    "student_identifier": k,
                    "names_found": list(names),
                    "rows": id_to_rows[k][:5],
                    "reason": "Single student ID associated with multiple distinct names",
                }
                for k, names in list(inconsistent_names.items())[:3]
            ]
            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "inconsistent_student_id_name",
                    "field": "student_name",
                    "affected_records": total_affected,
                    "sheet_name": sheet_name,
                    "sample_details": sample_details,
                    "message": f"{len(inconsistent_names)} student identifiers map to conflicting student names.",
                }
            )

        # 3. Fall back to name + department only when the affected rows do not
        # have usable identifiers. Distinct roll numbers represent distinct
        # students even when their names and departments are identical.
        name_dept_rows: dict[str, list[tuple[int, str | None]]] = defaultdict(list)
        for idx, record in enumerate(records):
            name = str(record.get("student_name") or "").strip()
            if not name:
                continue
            department = str(record.get("department") or "").strip()
            raw_id = record.get("student_identifier")
            clean_id = str(raw_id).strip() if raw_id is not None and str(raw_id).strip() else None
            key = f"{name.lower()}:::{department.lower()}"
            name_dept_rows[key].append((idx + 1, clean_id))

        duplicate_names = {
            key: rows
            for key, rows in name_dept_rows.items()
            if len(rows) > 1 and not any(identifier for _, identifier in rows)
        }
        if duplicate_names:
            total_affected = sum(len(rows) for rows in duplicate_names.values())
            issues.append(
                {
                    "severity": IssueSeverity.INFO.value,
                    "type": "duplicate_names",
                    "field": "student_name",
                    "affected_records": total_affected,
                    "sheet_name": sheet_name,
                    "affected_rows": [
                        row_number
                        for rows in duplicate_names.values()
                        for row_number, _ in rows
                    ][:50],
                    "message": (
                        f"{total_affected} records share identical student names within "
                        "the same department, but no roll/student identifier was available "
                        "to verify whether they are distinct students."
                    ),
                }
            )

        return issues

    @classmethod
    def detect_inconsistencies(
        cls,
        records: list[dict[str, Any]],
        raw_records: list[dict[str, Any]] | None = None,
        sheet_name: str = "Sheet1",
    ) -> list[dict[str, Any]]:
        """Identifies logical contradictions in placement records."""
        issues = []

        placed_no_company_rows = []
        placed_no_package_rows = []
        unplaced_with_offer_rows = []
        unplaced_offer_details = []
        date_conflict_rows = []
        date_conflict_details = []

        for idx, r in enumerate(records):
            row_num = idx + 1
            status = r.get("placement_status")
            company = r.get("company_name")
            package = r.get("package_value")

            # 1. Placed student with missing company
            if status == "PLACED" and not company:
                placed_no_company_rows.append(row_num)

            # 2. Placed student with missing package value
            if status == "PLACED" and (package is None or package == 0):
                placed_no_package_rows.append(row_num)

            # 3. Unplaced student but company or package specified
            if status == "UNPLACED" and (company or (package is not None and package > 0)):
                unplaced_with_offer_rows.append(row_num)
                if len(unplaced_offer_details) < 5:
                    orig_pkg = None
                    if raw_records and idx < len(raw_records):
                        orig_pkg = raw_records[idx].get("Package") or raw_records[idx].get("Salary")
                    unplaced_offer_details.append({
                        "row_index": row_num,
                        "placement_status": status,
                        "company_name": company,
                        "package_value": package,
                        "original_package": orig_pkg,
                        "reason": "Record is flagged UNPLACED but contains recruiter or positive CTC",
                    })

            # 4. Offer Date vs Joining Date consistency
            offer_date_val = r.get("offer_date")
            joining_date_val = r.get("joining_date")
            if offer_date_val and joining_date_val:
                try:
                    d_offer = cls._parse_date_safe(offer_date_val)
                    d_joining = cls._parse_date_safe(joining_date_val)
                    if d_offer and d_joining and d_joining < d_offer:
                        date_conflict_rows.append(row_num)
                        if len(date_conflict_details) < 5:
                            date_conflict_details.append({
                                "row_index": row_num,
                                "offer_date": str(offer_date_val),
                                "joining_date": str(joining_date_val),
                                "reason": "Joining date precedes offer date",
                            })
                except Exception:
                    pass

        if placed_no_company_rows:
            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "missing_company_for_placed",
                    "field": "company_name",
                    "affected_records": len(placed_no_company_rows),
                    "affected_rows": placed_no_company_rows[:50],
                    "sheet_name": sheet_name,
                    "message": f"{len(placed_no_company_rows)} placed records have no company or recruiter assigned.",
                }
            )

        if placed_no_package_rows:
            issues.append(
                {
                    "severity": IssueSeverity.INFO.value,
                    "type": "missing_package_for_placed",
                    "field": "package_value",
                    "affected_records": len(placed_no_package_rows),
                    "affected_rows": placed_no_package_rows[:50],
                    "sheet_name": sheet_name,
                    "message": f"{len(placed_no_package_rows)} placed records have no salary or CTC package specified (excluded from package calculations).",
                }
            )

        if unplaced_with_offer_rows:
            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "conflicting_unplaced_status",
                    "field": "placement_status",
                    "affected_records": len(unplaced_with_offer_rows),
                    "affected_rows": unplaced_with_offer_rows[:50],
                    "sheet_name": sheet_name,
                    "sample_details": unplaced_offer_details,
                    "message": f"{len(unplaced_with_offer_rows)} records are marked UNPLACED but contain company or package details.",
                }
            )

        if date_conflict_rows:
            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "joining_before_offer_date",
                    "field": "joining_date",
                    "affected_records": len(date_conflict_rows),
                    "affected_rows": date_conflict_rows[:50],
                    "sheet_name": sheet_name,
                    "sample_details": date_conflict_details,
                    "message": f"{len(date_conflict_rows)} records show joining dates earlier than offer dates.",
                }
            )

        return issues

    @classmethod
    def detect_package_anomalies(
        cls,
        records: list[dict[str, Any]],
        raw_records: list[dict[str, Any]] | None = None,
        sheet_name: str = "Sheet1",
    ) -> list[dict[str, Any]]:
        """Detects invalid, negative, or extreme numeric packages."""
        issues = []
        non_positive_rows = []
        extreme_rows = []
        extreme_details = []

        for idx, r in enumerate(records):
            row_num = idx + 1
            pkg = r.get("package_value")
            if pkg is None or not isinstance(pkg, (int, float)):
                continue

            if pkg <= 0:
                non_positive_rows.append(row_num)
            elif pkg > 200000000.0 or pkg < 50000.0:
                extreme_rows.append(row_num)
                if len(extreme_details) < 5:
                    orig_val = None
                    if raw_records and idx < len(raw_records):
                        for k, v in raw_records[idx].items():
                            if any(w in str(k).lower() for w in ["package", "ctc", "salary"]):
                                orig_val = v
                                break
                    extreme_details.append({
                        "row_index": row_num,
                        "normalized_inr": pkg,
                        "original_value": orig_val,
                        "reason": "Exceeds 20 Crores INR" if pkg > 200000000.0 else "Below 50,000 INR annual CTC",
                    })

        if non_positive_rows:
            issues.append(
                {
                    "severity": IssueSeverity.ERROR.value,
                    "type": "invalid_package_values",
                    "field": "package_value",
                    "affected_records": len(non_positive_rows),
                    "affected_rows": non_positive_rows[:50],
                    "sheet_name": sheet_name,
                    "message": f"{len(non_positive_rows)} records contain impossible non-positive package values (<= 0).",
                }
            )

        if extreme_rows:
            issues.append(
                {
                    "severity": IssueSeverity.WARNING.value,
                    "type": "suspicious_package_values",
                    "field": "package_value",
                    "affected_records": len(extreme_rows),
                    "affected_rows": extreme_rows[:50],
                    "sheet_name": sheet_name,
                    "sample_details": extreme_details,
                    "message": f"{len(extreme_rows)} records have suspicious package values (< 50,000 INR or > 20 Crores INR).",
                }
            )

        return issues

    @classmethod
    def detect_department_anomalies(
        cls,
        records: list[dict[str, Any]],
        sheet_name: str = "Sheet1",
    ) -> list[dict[str, Any]]:
        """Detects suspiciously malformed or sentence-like department values."""
        issues = []
        suspicious_depts = []

        for idx, r in enumerate(records):
            dept = r.get("department")
            if not dept or not isinstance(dept, str):
                continue
            dept_clean = dept.strip()
            # If department is longer than 60 characters or looks like a full sentence/disclaimer
            if len(dept_clean) > 60 or len(dept_clean.split()) > 7:
                suspicious_depts.append((idx + 1, dept_clean))

        if suspicious_depts:
            sample_vals = [d[1][:30] + "..." for d in suspicious_depts[:3]]
            issues.append(
                {
                    "severity": IssueSeverity.INFO.value,
                    "type": "unusual_department_labels",
                    "field": "department",
                    "affected_records": len(suspicious_depts),
                    "affected_rows": [d[0] for d in suspicious_depts[:50]],
                    "sheet_name": sheet_name,
                    "message": f"{len(suspicious_depts)} records have unusually long department labels (e.g. '{sample_vals[0]}').",
                }
            )

        return issues

    @classmethod
    def validate_cross_sheet_consistency(
        cls,
        student_records: list[dict[str, Any]],
        summary_records: list[dict[str, Any]],
        summary_type: str = "DEPARTMENT_SUMMARY",
        sheet_name: str = "Summary",
    ) -> list[dict[str, Any]]:
        """
        Reconciles student-level record counts against aggregate summary sheets.
        Emits non-blocking warnings/info if numbers diverge significantly.
        """
        issues = []
        total_students = len(student_records)
        placed_students = sum(1 for r in student_records if r.get("placement_status") == "PLACED")

        # Attempt to extract total from summary records
        summary_totals = []
        for row in summary_records:
            for k, v in row.items():
                if any(w in str(k).lower() for w in ["total", "count", "placed"]):
                    try:
                        val = float(str(v).replace(",", "").strip())
                        if val > 0:
                            summary_totals.append(val)
                    except (ValueError, TypeError):
                        pass

        if summary_totals and placed_students > 0:
            max_summary_placed = max(summary_totals)
            # If summary total differs from student placement count by > 20%
            diff_ratio = abs(max_summary_placed - placed_students) / max(placed_students, 1)
            if diff_ratio > 0.20 and max_summary_placed != total_students:
                issues.append(
                    {
                        "severity": IssueSeverity.INFO.value,
                        "type": "summary_count_discrepancy",
                        "field": "placement_status",
                        "affected_records": int(abs(max_summary_placed - placed_students)),
                        "sheet_name": sheet_name,
                        "message": (
                            f"Summary sheet '{sheet_name}' indicates {int(max_summary_placed)} placements, "
                            f"whereas student record sheet contains {placed_students} placed students."
                        ),
                    }
                )

        return issues

    @classmethod
    def validate_records(
        cls,
        records: list[dict[str, Any]],
        raw_records: list[dict[str, Any]] | None = None,
        sheet_name: str = "Sheet1",
    ) -> ValidationResult:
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
                    "sheet_name": sheet_name,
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
                    "sheet_name": sheet_name,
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
                    "sheet_name": sheet_name,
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
                    "sheet_name": sheet_name,
                    "message": f"{missing_depts} records have no department or branch specified.",
                }
            )

        # 5. Duplicates & Student Consistency
        issues.extend(cls.detect_duplicates(records, raw_records, sheet_name))

        # 6. Inconsistencies (Status vs Company/Package, Dates)
        issues.extend(cls.detect_inconsistencies(records, raw_records, sheet_name))

        # 7. Package Anomalies
        issues.extend(cls.detect_package_anomalies(records, raw_records, sheet_name))

        # 8. Department Anomalies
        issues.extend(cls.detect_department_anomalies(records, sheet_name))

        # Check for blocking errors
        has_blocking = any(i["severity"] == IssueSeverity.ERROR.value for i in issues)

        return ValidationResult(
            issues=issues,
            field_coverage=coverage,
            has_blocking_errors=has_blocking,
        )

    @staticmethod
    def _parse_date_safe(val: Any) -> date | None:
        if isinstance(val, (datetime, date)):
            return val if isinstance(val, date) else val.date()
        if isinstance(val, str):
            for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d"):
                try:
                    return datetime.strptime(val.strip(), fmt).date()
                except ValueError:
                    continue
        return None
