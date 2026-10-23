"""
Data Value Profiling Engine.
Analyzes column cell values to determine data types, patterns, statistics,
and semantic compatibility with canonical placement fields.
"""

from __future__ import annotations

import re
import statistics
from typing import Any


class ColumnProfile:
    def __init__(
        self,
        column_name: str,
        inferred_type: str,
        total_count: int,
        non_empty_count: int,
        null_percentage: float,
        unique_count: int,
        uniqueness_ratio: float,
        sample_values: list[Any],
        patterns: dict[str, Any],
        field_compatibilities: dict[str, float],
        profile_evidence: list[str],
    ):
        self.column_name = column_name
        self.inferred_type = inferred_type
        self.total_count = total_count
        self.non_empty_count = non_empty_count
        self.null_percentage = null_percentage
        self.unique_count = unique_count
        self.uniqueness_ratio = uniqueness_ratio
        self.sample_values = sample_values
        self.patterns = patterns
        self.field_compatibilities = field_compatibilities
        self.profile_evidence = profile_evidence

    def to_dict(self) -> dict[str, Any]:
        return {
            "column_name": self.column_name,
            "inferred_type": self.inferred_type,
            "total_count": self.total_count,
            "non_empty_count": self.non_empty_count,
            "null_percentage": round(self.null_percentage, 1),
            "unique_count": self.unique_count,
            "uniqueness_ratio": round(self.uniqueness_ratio, 3),
            "sample_values": self.sample_values[:5],
            "patterns": self.patterns,
            "field_compatibilities": {k: round(v, 2) for k, v in self.field_compatibilities.items()},
            "profile_evidence": self.profile_evidence,
        }


class DataProfiler:
    """Profiles representative values of spreadsheet columns to generate evidence for mapping."""

    COMMON_DEPT_TOKENS = {
        "cse", "cs", "computer", "it", "information", "technology", "ece", "electronics",
        "communication", "eee", "electrical", "mech", "mechanical", "civil", "aiml", "ai",
        "ds", "data", "science", "biotech", "chemical", "aero", "aerospace", "automobile"
    }

    COMMON_DEGREE_TOKENS = {
        "btech", "b.tech", "mtech", "m.tech", "be", "b.e", "me", "m.e", "mca", "bca",
        "mba", "bba", "bsc", "b.sc", "msc", "m.sc", "bcom", "b.com", "phd", "diploma"
    }

    STATUS_PLACED_TOKENS = {"placed", "yes", "y", "selected", "p", "offer", "offered", "recruited"}
    STATUS_UNPLACED_TOKENS = {"unplaced", "no", "n", "not placed", "rejected", "np", "opted out", "opt-out"}

    GENDER_TOKENS = {"male", "female", "m", "f", "other", "transgender"}

    KNOWN_COMPANIES = {
        "google", "microsoft", "amazon", "apple", "meta", "nvidia", "adobe", "qualcomm",
        "intel", "cisco", "oracle", "salesforce", "ibm", "infosys", "tcs", "wipro",
        "cognizant", "accenture", "capgemini", "deloitte", "pwc", "ey", "kpmg",
        "goldman sachs", "jpmorgan", "morgan stanley", "barclays", "texas instruments",
        "maruti suzuki", "tata motors", "mahindra", "l&t", "bosch", "samsung", "uber"
    }

    @classmethod
    def profile_column(cls, col_name: str, values: list[Any]) -> ColumnProfile:
        total = len(values)
        non_empty = [v for v in values if v is not None and str(v).strip() != "" and str(v).lower() not in ("nan", "none", "null")]
        non_empty_count = len(non_empty)
        null_percentage = ((total - non_empty_count) / total * 100.0) if total > 0 else 100.0

        str_vals = [str(v).strip() for v in non_empty]
        unique_vals = list(set(str_vals))
        unique_count = len(unique_vals)
        uniqueness_ratio = (unique_count / non_empty_count) if non_empty_count > 0 else 0.0

        sample_preview = unique_vals[:5] if unique_count > 0 else []

        patterns: dict[str, Any] = {
            "has_lpa_terms": False,
            "has_currency_symbols": False,
            "is_numeric_like": False,
            "numeric_min": None,
            "numeric_max": None,
            "numeric_mean": None,
            "numeric_median": None,
            "is_identifier_like": False,
            "is_department_like": False,
            "is_degree_like": False,
            "is_status_like": False,
            "is_gender_like": False,
            "is_company_like": False,
            "is_year_like": False,
        }

        compatibilities: dict[str, float] = {
            "package_value": 0.0,
            "student_identifier": 0.0,
            "student_name": 0.0,
            "department": 0.0,
            "programme": 0.0,
            "placement_status": 0.0,
            "company_name": 0.0,
            "placement_period": 0.0,
            "gender": 0.0,
        }
        evidence: list[str] = []

        if non_empty_count == 0:
            return ColumnProfile(
                column_name=col_name,
                inferred_type="empty",
                total_count=total,
                non_empty_count=0,
                null_percentage=100.0,
                unique_count=0,
                uniqueness_ratio=0.0,
                sample_values=[],
                patterns=patterns,
                field_compatibilities=compatibilities,
                profile_evidence=["Column is completely empty or missing values."],
            )

        # 1. Test for Package / Salary / CTC values
        lpa_hits = sum(1 for s in str_vals if re.search(r"\b(lpa|lakh|lakhs|lac|lacs)\b", s, re.IGNORECASE))
        currency_hits = sum(1 for s in str_vals if re.search(r"[₹$,]", s))
        numeric_candidates: list[float] = []

        for s in str_vals:
            # If string contains letters other than LPA/lac/lakhs or currency, skip numeric parsing for this cell
            s_no_unit = re.sub(r"(lpa|lakh|lakhs|lac|lacs|inr|rs|₹|\$|,|\s)", "", s, flags=re.IGNORECASE)
            if not re.search(r"[A-Za-z]", s_no_unit):
                cleaned = re.sub(r"[₹$,\s/\-]", "", s).lower()
                num_only = re.sub(r"[^\d.]", "", cleaned)
                if num_only:
                    try:
                        numeric_candidates.append(float(num_only))
                    except ValueError:
                        pass

        is_predominantly_numeric = len(numeric_candidates) >= 0.7 * non_empty_count
        med = statistics.median(numeric_candidates) if numeric_candidates else 0.0

        # Check if values align with typical compensation
        is_compensation_like = False
        if is_predominantly_numeric and numeric_candidates:
            if (lpa_hits >= 0.2 * non_empty_count) or (currency_hits >= 0.2 * non_empty_count):
                is_compensation_like = True
            elif (1.0 <= med <= 150.0) or (50000.0 <= med <= 200000000.0):
                is_compensation_like = True

        # Detect structured student identifiers (e.g. MIT-2024-001, CS2001, 21BCE1001, or registration codes)
        # Exclude numeric compensation values (e.g. 1600000, 1800000, 24.5 LPA) from being marked as student identifiers
        has_alpha_code = 0
        for s in str_vals:
            s_no_units = re.sub(r"\b(lpa|lakh|lakhs|lac|lacs|inr|rs|ctc|package|annum|month)\b", "", s, flags=re.IGNORECASE)
            s_no_units = re.sub(r"[₹$,\s/\-]", "", s_no_units)
            if any(c.isalpha() for c in s_no_units) and any(c.isdigit() for c in s_no_units):
                has_alpha_code += 1

        id_regex = re.compile(r"^[A-Za-z0-9\-\/]{3,24}$")
        id_pattern_hits = sum(1 for s in str_vals if id_regex.match(s) and any(c.isdigit() for c in s))

        is_identifier = False
        if not is_compensation_like and has_alpha_code >= 0.5 * non_empty_count and uniqueness_ratio >= 0.70:
            is_identifier = True
        elif not is_compensation_like and id_pattern_hits >= 0.7 * non_empty_count and uniqueness_ratio >= 0.70:
            is_identifier = True

        patterns["is_identifier_like"] = is_identifier
        if is_identifier:
            compatibilities["student_identifier"] += 0.90
            evidence.append(f"Alphanumeric structured codes with high uniqueness ratio ({uniqueness_ratio:.2f}).")

        patterns["has_lpa_terms"] = lpa_hits > 0
        patterns["has_currency_symbols"] = currency_hits > 0
        patterns["is_numeric_like"] = is_predominantly_numeric and not is_identifier

        if numeric_candidates and not is_identifier:
            patterns["numeric_min"] = round(min(numeric_candidates), 2)
            patterns["numeric_max"] = round(max(numeric_candidates), 2)
            patterns["numeric_mean"] = round(statistics.mean(numeric_candidates), 2)
            patterns["numeric_median"] = round(med, 2)

            if (lpa_hits >= 0.2 * non_empty_count) or (currency_hits >= 0.2 * non_empty_count):
                compatibilities["package_value"] += 0.90
                evidence.append(f"Contains currency or LPA salary expressions ({lpa_hits} LPA tokens, {currency_hits} currency symbols).")
            elif is_predominantly_numeric and ((1.0 <= med <= 150.0) or (50000.0 <= med <= 20000000.0)):
                compatibilities["package_value"] += 0.90
                evidence.append(f"Numeric distribution aligns with graduate compensation values (median={med}).")

        # 2. Test for Placement Status
        status_hits = 0
        for s in str_vals:
            s_low = s.lower().strip()
            if (
                s_low in cls.STATUS_PLACED_TOKENS
                or s_low in cls.STATUS_UNPLACED_TOKENS
                or any(t in s_low for t in ["placed", "selected", "unplaced", "not placed", "offer"])
            ):
                status_hits += 1
        if status_hits >= 0.6 * non_empty_count and unique_count <= 8:
            patterns["is_status_like"] = True
            compatibilities["placement_status"] += 0.95
            evidence.append(f"Contains placement outcome keywords ({status_hits}/{non_empty_count} match placed/unplaced terms).")

        # 3. Test for Gender
        gender_hits = sum(1 for s in str_vals if s.lower() in cls.GENDER_TOKENS)
        if gender_hits >= 0.8 * non_empty_count and unique_count <= 4:
            patterns["is_gender_like"] = True
            compatibilities["gender"] += 0.95
            evidence.append("Categorical values match standard gender tokens (Male/Female/M/F).")

        # 4. Test for Department / Branch
        dept_hits = 0
        for s in str_vals:
            tokens = set(re.findall(r"[a-zA-Z]+", s.lower()))
            if tokens.intersection(cls.COMMON_DEPT_TOKENS):
                dept_hits += 1
        if dept_hits >= 0.5 * non_empty_count and unique_count <= 25 and not patterns["is_status_like"]:
            patterns["is_department_like"] = True
            compatibilities["department"] += 0.90
            evidence.append(f"Values match recognized engineering/academic disciplines ({dept_hits}/{non_empty_count} hits).")

        # 5. Test for Programme / Degree
        degree_hits = 0
        for s in str_vals:
            s_clean = s.lower().replace(".", "").replace(" ", "")
            if any(dt.replace(".", "") in s_clean for dt in cls.COMMON_DEGREE_TOKENS):
                degree_hits += 1
        if degree_hits >= 0.6 * non_empty_count and unique_count <= 10:
            patterns["is_degree_like"] = True
            compatibilities["programme"] += 0.90
            evidence.append(f"Values represent recognized university degrees/programmes ({degree_hits}/{non_empty_count} hits).")

        # 6. Test for Year / Batch / Period
        year_hits = sum(1 for s in str_vals if re.search(r"\b(20[123]\d)(\s*[-/]\s*(\d{2,4}))?\b", s))
        if year_hits >= 0.7 * non_empty_count and unique_count <= 8:
            patterns["is_year_like"] = True
            compatibilities["placement_period"] += 0.90
            evidence.append(f"Values match academic passing years or batches ({year_hits}/{non_empty_count} match 20xx patterns).")

        # 7. Test for Student Name
        name_like_hits = sum(
            1 for s in str_vals
            if re.match(r"^[A-Za-z\s\.\']{3,60}$", s) and not any(c.isdigit() for c in s) and len(s.split()) >= 1
        )
        if (
            name_like_hits >= 0.8 * non_empty_count
            and uniqueness_ratio >= 0.75
            and not patterns["is_department_like"]
            and not patterns["is_status_like"]
            and not patterns["is_gender_like"]
        ):
            compatibilities["student_name"] += 0.85
            evidence.append(f"Alphabetic proper names with high candidate uniqueness ({uniqueness_ratio:.2f}).")

        # 8. Test for Company / Recruiter
        company_hits = 0
        for s in str_vals:
            s_low = s.lower()
            if any(c in s_low for c in cls.KNOWN_COMPANIES) or any(
                term in s_low for term in ["technologies", "solutions", "services", "labs", "consultancy", "india", "pvt", "ltd"]
            ):
                company_hits += 1
        if (
            (company_hits >= 0.20 * non_empty_count or (0.05 < uniqueness_ratio < 0.85 and not is_predominantly_numeric))
            and not patterns["is_department_like"]
            and not patterns["is_status_like"]
            and not patterns["is_gender_like"]
            and not patterns["is_degree_like"]
        ):
            patterns["is_company_like"] = True
            compatibilities["company_name"] += 0.80
            evidence.append(f"Includes recognized hiring corporations or commercial enterprise names ({company_hits} hits).")

        # Determine inferred general data type
        inferred_type = "string"
        if patterns["has_lpa_terms"] or (patterns["has_currency_symbols"] and is_predominantly_numeric):
            inferred_type = "currency_lpa" if patterns["has_lpa_terms"] else "currency_inr"
        elif is_predominantly_numeric:
            inferred_type = "numeric"
        elif patterns["is_year_like"]:
            inferred_type = "year"
        elif patterns["is_status_like"]:
            inferred_type = "status_boolean"
        elif patterns["is_gender_like"]:
            inferred_type = "gender"
        elif is_identifier:
            inferred_type = "identifier"

        return ColumnProfile(
            column_name=col_name,
            inferred_type=inferred_type,
            total_count=total,
            non_empty_count=non_empty_count,
            null_percentage=null_percentage,
            unique_count=unique_count,
            uniqueness_ratio=uniqueness_ratio,
            sample_values=sample_preview,
            patterns=patterns,
            field_compatibilities=compatibilities,
            profile_evidence=evidence,
        )

    @classmethod
    def profile_dataset(cls, columns: list[str], records: list[dict[str, Any]]) -> dict[str, ColumnProfile]:
        """Profiles all columns in a parsed dataset."""
        profiles: dict[str, ColumnProfile] = {}
        for col in columns:
            vals = [r.get(col) for r in records]
            profiles[col] = cls.profile_column(col, vals)
        return profiles
