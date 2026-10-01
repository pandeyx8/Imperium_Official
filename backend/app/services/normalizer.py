import math
import re
from typing import Any

CANONICAL_FIELDS = {
    "student_name": {
        "label": "Student Name",
        "description": "Full name of the student/candidate",
        "aliases": [
            "student name",
            "name",
            "candidate name",
            "student",
            "full name",
            "candidate",
            "name of student",
            "student_name",
            "candidate_name",
        ],
    },
    "student_identifier": {
        "label": "Student Identifier",
        "description": "Unique institutional ID, Roll Number, or Registration Number",
        "aliases": [
            "roll no",
            "roll number",
            "registration number",
            "enrollment no",
            "reg no",
            "roll_no",
            "reg_no",
            "enrollment number",
            "usn",
            "id",
            "student id",
            "univ roll no",
            "registration no",
        ],
    },
    "department": {
        "label": "Department / Branch",
        "description": "Academic department, branch, or engineering stream",
        "aliases": [
            "department",
            "branch",
            "dept",
            "stream",
            "discipline",
            "specialization",
            "branch name",
            "department name",
        ],
    },
    "programme": {
        "label": "Programme / Course",
        "description": "Degree or programme (e.g. B.Tech, M.Tech, MCA, MBA)",
        "aliases": [
            "programme",
            "program",
            "course",
            "degree",
            "program name",
        ],
    },
    "placement_status": {
        "label": "Placement Status",
        "description": "Placement outcome (Placed vs Unplaced)",
        "aliases": [
            "placement status",
            "status",
            "placed",
            "placement",
            "selection status",
            "placed / unplaced",
            "placed status",
        ],
    },
    "company_name": {
        "label": "Company / Recruiter",
        "description": "Hiring company or organization name",
        "aliases": [
            "company",
            "company name",
            "recruiter",
            "recruiter name",
            "organization",
            "employer",
            "firm",
            "company placed",
        ],
    },
    "package_value": {
        "label": "Package / CTC",
        "description": "Annual compensation or CTC offered",
        "aliases": [
            "package",
            "ctc",
            "salary",
            "annual package",
            "compensation",
            "ctc lpa",
            "package lpa",
            "annual ctc",
            "salary package",
            "ctc in lpa",
            "package in lpa",
            "ctc in inr",
        ],
    },
    "placement_period": {
        "label": "Placement Year / Period",
        "description": "Batch, academic year, or passing year",
        "aliases": [
            "placement year",
            "year",
            "batch",
            "session",
            "academic year",
            "passing year",
            "batch year",
        ],
    },
    "gender": {
        "label": "Gender",
        "description": "Gender of the student",
        "aliases": ["gender", "sex"],
    },
}


class ColumnNormalizer:
    """Matches raw spreadsheet columns to canonical data schema."""

    @staticmethod
    def clean_column_name(col_name: str) -> str:
        """Standardizes raw column name by lowercasing, stripping punctuation, and normal spaces."""
        s = str(col_name or "").strip().lower()
        # Replace underscores, hyphens, slashes with space
        s = re.sub(r"[_\-\/\.]+", " ", s)
        # Remove parenthetical details like (in lpa)
        s = re.sub(r"\(.*?\)", "", s)
        # Collapse multiple spaces
        s = re.sub(r"\s+", " ", s).strip()
        return s

    @classmethod
    def match_column(cls, raw_col_name: str) -> tuple[str | None, float]:
        """
        Determines canonical field match and confidence score (0.0 to 1.0).
        """
        cleaned = cls.clean_column_name(raw_col_name)
        if not cleaned:
            return None, 0.0

        best_field: str | None = None
        best_score = 0.0

        for field_key, meta in CANONICAL_FIELDS.items():
            aliases = meta["aliases"]

            # Exact match with alias
            for alias in aliases:
                if cleaned == alias:
                    return field_key, 1.0
                elif alias in cleaned or cleaned in alias:
                    # Partial match
                    ratio = len(alias) / max(len(cleaned), len(alias))
                    score = 0.70 + (0.20 * ratio)
                    if score > best_score:
                        best_score = score
                        best_field = field_key

        return best_field, round(best_score, 2)


class ValueNormalizer:
    """Normalizes raw cell values into standard numerical / canonical forms."""

    @staticmethod
    def normalize_package(raw_val: Any) -> tuple[float | None, str | None]:
        """
        Normalizes various CTC / salary representations to annual numeric float in INR.
        Examples:
          "8 LPA" -> 800000.0
          "₹8.5 LPA" -> 850000.0
          "8,00,000" -> 800000.0
          "800000" -> 800000.0
          "12.0" -> 1200000.0 (if small float < 100, treated as LPA)
        Returns (normalized_value, explanation_reason).
        """
        if raw_val is None or str(raw_val).strip() in (
            "",
            "-",
            "N/A",
            "NA",
            "nil",
            "none",
        ):
            return None, None

        s = str(raw_val).strip()

        # Remove currency symbols and formatting characters
        cleaned = re.sub(r"[₹$,\s/\-]", "", s).lower()

        # Check for explicit LPA / Lakhs suffix
        is_lpa = bool(re.search(r"(lpa|lakh|lakhs|lac|lacs)", s.lower()))

        # Strip text words from cleaned
        num_str = re.sub(r"[^\d.]", "", cleaned)
        if not num_str:
            return None, f"Could not parse numeric amount from '{raw_val}'"

        try:
            val = float(num_str)
        except ValueError:
            return None, f"Invalid numeric value '{raw_val}'"

        # Heuristic: If explicitly mentioned LPA, or if number is small (e.g. 3.5 <= val <= 150),
        # it represents Lacs Per Annum.
        if is_lpa or (val > 0.5 and val <= 150):
            annual_val = val * 100000.0
            return (
                annual_val,
                "Package value normalized from LPA to annual numeric amount",
            )
        elif val > 150:
            return val, "Package value normalized to annual numeric amount"

        return val, "Package value preserved as annual numeric amount"

    @staticmethod
    def normalize_status(raw_val: Any) -> tuple[str, str | None]:
        """
        Normalizes placement status into standard 'PLACED' or 'UNPLACED'.
        """
        if raw_val is None or str(raw_val).strip() in ("", "-", "N/A", "NA"):
            return "UNPLACED", "Empty status interpreted as UNPLACED"

        s = str(raw_val).strip().lower()

        placed_tokens = {"placed", "yes", "y", "selected", "p", "offer", "placed."}
        unplaced_tokens = {
            "not placed",
            "unplaced",
            "no",
            "n",
            "rejected",
            "np",
            "not_placed",
        }

        if s in unplaced_tokens or "not" in s or "unplaced" in s or s in {"no", "n", "rejected", "np"}:
            return "UNPLACED", "Normalized to UNPLACED based on source keyword"
        elif s in placed_tokens or any(t in s for t in ["selected", "placed"]):
            return "PLACED", "Normalized to PLACED based on source keyword"

        return "UNKNOWN", f"Unrecognized status '{raw_val}'"

    @staticmethod
    def normalize_department(raw_val: Any) -> str | None:
        if raw_val is None or str(raw_val).strip().lower() in (
            "",
            "nan",
            "none",
            "null",
        ):
            return None
        s = str(raw_val).strip()
        # Common acronym mappings
        upper_s = s.upper().replace(".", "").replace(" ", "")
        acronyms = {
            "CSE": "CSE",
            "CS": "CSE",
            "COMPUTERSCIENCE": "CSE",
            "IT": "IT",
            "INFORMATIONTECHNOLOGY": "IT",
            "ECE": "ECE",
            "ELECTRONICS": "ECE",
            "EEE": "EEE",
            "MECH": "MECH",
            "MECHANICAL": "MECH",
            "CIVIL": "CIVIL",
            "AI": "AIML",
            "AIML": "AIML",
            "AIDS": "AIDS",
        }
        if upper_s in acronyms:
            return acronyms[upper_s]
        return s.strip()

    @staticmethod
    def normalize_company(raw_val: Any) -> str | None:
        """
        Standardizes obvious whitespace differences without destructive merging.
        As mandated in PRD Section 9: 'Google' and 'Google India' must NOT be merged.
        """
        if raw_val is None or str(raw_val).strip().lower() in (
            "",
            "nan",
            "none",
            "null",
        ):
            return None
        s = str(raw_val).strip()
        # Normalize internal whitespace
        normalized = re.sub(r"\s+", " ", s)
        # Title case if all lower or all upper, otherwise keep original casing
        if normalized.islower() or normalized.isupper():
            return normalized.title()
        return normalized


class DatasetProcessor:
    """Transforms raw parsed sheet into normalized records and database entities."""

    @classmethod
    def process_records(
        cls,
        columns: list[str],
        column_mappings: dict[str, str | None],
        raw_records: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """
        Maps raw rows into canonical schema, performing value normalizations while
        preserving both raw_data and normalized_data.
        """
        processed_rows = []

        for row_idx, raw_row in enumerate(raw_records):
            normalized_row: dict[str, Any] = {}

            # Map raw fields to canonical fields
            for raw_col, canonical_field in column_mappings.items():
                if not canonical_field:
                    continue

                raw_val = raw_row.get(raw_col)

                if canonical_field == "package_value":
                    norm_val, _ = ValueNormalizer.normalize_package(raw_val)
                    normalized_row["package_value"] = norm_val
                    normalized_row["package_currency"] = "INR"
                    normalized_row["package_period"] = "annual"
                elif canonical_field == "placement_status":
                    norm_val, _ = ValueNormalizer.normalize_status(raw_val)
                    normalized_row["placement_status"] = norm_val
                elif canonical_field == "department":
                    normalized_row["department"] = ValueNormalizer.normalize_department(raw_val)
                elif canonical_field == "company_name":
                    normalized_row["company_name"] = ValueNormalizer.normalize_company(raw_val)
                elif canonical_field == "student_name":
                    normalized_row["student_name"] = str(raw_val).strip() if raw_val is not None else None
                elif canonical_field == "student_identifier":
                    normalized_row["student_identifier"] = str(raw_val).strip() if raw_val is not None else None
                else:
                    normalized_row[canonical_field] = raw_val

            # Infer placement status if student has a valid package or company but status is missing
            if ("placement_status" not in normalized_row or normalized_row["placement_status"] == "UNKNOWN") and (
                normalized_row.get("package_value") or normalized_row.get("company_name")
            ):
                normalized_row["placement_status"] = "PLACED"

            is_valid = bool(normalized_row.get("student_name") or normalized_row.get("student_identifier"))

            # Ensure all values are JSON-serializable (no float('nan') or pd.NA)
            clean_raw = {
                k: (
                    None
                    if (
                        v is None
                        or (isinstance(v, float) and math.isnan(v))
                        or str(v).lower() in ("nan", "none", "null")
                    )
                    else v
                )
                for k, v in raw_row.items()
            }
            clean_norm = {
                k: (None if (v is None or (isinstance(v, float) and math.isnan(v))) else v)
                for k, v in normalized_row.items()
            }

            processed_rows.append(
                {
                    "row_index": row_idx,
                    "raw_data": clean_raw,
                    "normalized_data": clean_norm,
                    "is_valid": is_valid,
                }
            )

        return processed_rows
