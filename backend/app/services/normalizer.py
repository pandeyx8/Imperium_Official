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
            "student fullname",
            "student full name",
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
            "reg code",
            "registration code",
            "registration id",
            "roll code",
            "student id",
            "student identifier",
            "application no",
            "application number",
            "roll_no",
            "reg_no",
            "enrollment number",
            "usn",
            "id",
            "univ roll no",
            "registration no",
            "student code",
            "candidate id",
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
            "program branch",
            "dept name",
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
            "degree program",
            "degree name",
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
            "offer status",
            "selection result",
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
            "hired by",
            "recruiting company",
            "placed company",
            "offer company",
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
            "package_amount",
            "package amount",
            "annual salary",
            "salary in lpa",
            "offer package",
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
            "pass out year",
            "graduation year",
            "batch year",
            "batch_year",
            "placement period",
            "academic session",
        ],
    },
    "gender": {
        "label": "Gender",
        "description": "Gender of the student",
        "aliases": ["gender", "sex"],
    },
}

CANONICAL_FIELD_ALIASES: dict[str, str] = {
    "package_amount": "package_value",
    "package": "package_value",
    "ctc": "package_value",
    "salary": "package_value",
    "annual_ctc": "package_value",
    "student_id": "student_identifier",
    "roll_no": "student_identifier",
    "registration_no": "student_identifier",
    "reg_code": "student_identifier",
    "registration_code": "student_identifier",
    "batch_year": "placement_period",
    "year": "placement_period",
    "passing_year": "placement_period",
    "course": "programme",
    "degree": "programme",
    "branch": "department",
    "company": "company_name",
    "recruiter": "company_name",
    "status": "placement_status",
    "offer_status": "placement_status",
    "hired_by": "company_name",
    "passing year": "placement_period",
    "pass out year": "placement_period",
    "graduation year": "placement_period",
}

NONESSENTIAL_COLUMNS = {
    "remarks",
    "remark",
    "comments",
    "comment",
    "notes",
    "note",
    "observation",
    "observations",
    "other details",
    "additional info",
    "address",
    "phone",
    "mobile",
    "email",
    "linkedin",
    "photo",
    "signature",
    "attachment",
    "attachments",
    "s no",
    "serial no",
    "sl no",
    "sr no",
    "job role",
    "job profile",
    "designation",
    "recruitment type",
    "offer date",
    "joining bonus",
    "work location",
    "base location",
    "student opted out",
    "opted out",
}

NONESSENTIAL_SEGMENT_HINTS = (
    "s no",
    "serial no",
    "sl no",
    "sr no",
    "remarks",
    "note",
    "comment",
    "address",
    "phone",
    "email",
    "linkedin",
    "attachment",
    "work location",
    "base location",
    "designation",
    "job role",
    "job profile",
    "recruitment type",
    "offer date",
    "joining bonus",
    "student opted out",
    "opted out",
)


def resolve_canonical_field(field_name: str | None) -> str | None:
    """Resolves standard and alternate canonical field identifiers to system canonical keys."""
    if not field_name:
        return None
    cleaned = str(field_name).strip()
    normalized = re.sub(r"[_\-\/\s]+", " ", cleaned.lower()).strip()
    if not normalized:
        return None
    return CANONICAL_FIELD_ALIASES.get(normalized, cleaned)



class ColumnNormalizer:
    """Matches raw spreadsheet columns to canonical data schema using multi-signal heuristics."""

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
    def match_column_with_evidence(
        cls,
        raw_col_name: str,
        profile: Any | None = None,
        college_profile: dict[str, str] | None = None,
    ) -> tuple[str | None, float, dict[str, Any]]:
        """
        Determines canonical field match, confidence score (0.0 to 1.0), and rich evidence dictionary.
        Combines header alias similarity, data-value profiling, and institutional memory.
        """
        evidence: dict[str, Any] = {
            "header_evidence": None,
            "profile_evidence": [],
            "source": "deterministic_heuristics",
            "competing_candidates": [],
            "warnings": [],
        }

        # 1. College-specific mapping profile check (highest priority)
        if college_profile:
            raw_clean = str(raw_col_name).strip()
            clean_name = cls.clean_column_name(raw_col_name)
            for prof_col, target in college_profile.items():
                if raw_clean.lower() == str(prof_col).strip().lower() or clean_name == cls.clean_column_name(prof_col):
                    resolved = resolve_canonical_field(target)
                    evidence["source"] = "college_profile"
                    evidence["header_evidence"] = f"Matched approved institutional profile column '{prof_col}'."
                    return resolved, 1.0, evidence

        cleaned = cls.clean_column_name(raw_col_name)
        if not cleaned:
            return None, 0.0, evidence

        if cleaned in NONESSENTIAL_COLUMNS or any(token in cleaned for token in ["remarks", "comment", "note", "address", "phone", "email", "linkedin", "photo", "signature"]):
            evidence["warnings"].append(f"Column '{raw_col_name}' is treated as non-essential metadata and excluded from canonical mapping.")
            return None, 0.0, evidence

        def alias_similarity(a: str, b: str) -> float:
            a_norm = cls.clean_column_name(a)
            b_norm = cls.clean_column_name(b)
            if not a_norm or not b_norm:
                return 0.0
            if any(hint in a_norm for hint in NONESSENTIAL_SEGMENT_HINTS):
                return 0.0
            if a_norm == b_norm:
                return 1.0
            if a_norm in b_norm or b_norm in a_norm:
                overlap = len(a_norm) / max(len(b_norm), len(a_norm))
                return min(0.95, 0.70 + (0.20 * overlap))

            a_tokens = set(a_norm.split())
            b_tokens = set(b_norm.split())
            if not a_tokens or not b_tokens:
                return 0.0
            overlap = len(a_tokens & b_tokens) / max(len(a_tokens | b_tokens), 1)
            if overlap > 0:
                return min(0.9, 0.55 + (0.35 * overlap))
            return 0.0

        def header_candidates(raw_name: str) -> list[str]:
            cleaned_name = cls.clean_column_name(raw_name)
            candidates: list[str] = [cleaned_name]
            generic_group_words = {"student", "academic", "details", "status", "follow", "up", "offer", "recruitment", "compensation", "placement", "training", "cell", "office", "campus"}

            raw_parts = re.split(r"\s*[-/:|&]\s*", str(raw_name).strip())
            for part in raw_parts:
                cleaned_part = cls.clean_column_name(part)
                if cleaned_part and cleaned_part not in candidates:
                    candidates.append(cleaned_part)
            for part in re.split(r"\s*/\s*", str(raw_name).strip()):
                cleaned_part = cls.clean_column_name(part)
                if cleaned_part and cleaned_part not in candidates:
                    candidates.append(cleaned_part)

            if any(sep in str(raw_name) for sep in ["-", "/", "&"]):
                filtered: list[str] = []
                for cand in candidates:
                    tokens = set(cand.split())
                    if tokens and tokens.issubset(generic_group_words):
                        continue
                    filtered.append(cand)
                candidates = filtered

            de_duped: list[str] = []
            for cand in candidates:
                if cand not in de_duped:
                    de_duped.append(cand)
            return de_duped

        # 2. Header alias scoring across all canonical fields
        header_scores: dict[str, float] = {}
        for field_key, meta in CANONICAL_FIELDS.items():
            aliases = meta["aliases"]
            best_f_score = 0.0
            best_alias = None
            for candidate_name in header_candidates(cleaned):
                for alias in aliases:
                    candidate_score = alias_similarity(candidate_name, alias)
                    if candidate_score > best_f_score:
                        best_f_score = candidate_score
                        best_alias = alias
                    if candidate_score >= 1.0:
                        best_alias = alias
                        break
                if best_alias is not None and best_f_score >= 0.85:
                    break
            if best_alias is not None and best_f_score >= 0.85:
                evidence["header_evidence"] = f"Strong alias match with '{best_alias}'"
            header_scores[field_key] = best_f_score

        # 3. Data value profiling score incorporation
        combined_scores: dict[str, float] = {}
        profile_compatibilities = getattr(profile, "field_compatibilities", {}) if profile else {}
        if profile and getattr(profile, "profile_evidence", None):
            evidence["profile_evidence"] = list(profile.profile_evidence)

        for field_key in CANONICAL_FIELDS:
            h_score = header_scores.get(field_key, 0.0)
            p_score = profile_compatibilities.get(field_key, 0.0)

            if p_score > 0.0 and h_score > 0.0:
                # Strong corroboration between header and values
                combined = min(1.0, (0.55 * h_score) + (0.45 * p_score) + 0.10)
            elif h_score >= 0.85 and p_score == 0.0 and profile and getattr(profile, "non_empty_count", 0) > 0:
                # Header matches strongly but values conflict
                combined = h_score * 0.75
                evidence["warnings"].append(f"Header indicates '{field_key}' but value patterns do not corroborate.")
            elif h_score > 0.0:
                combined = h_score
            elif p_score >= 0.80:
                # Header had no keyword match, but data values clearly fit (e.g. unknown abbreviation)
                combined = p_score * 0.85
                evidence["profile_evidence"].append(f"Inferred '{field_key}' primarily from value distribution.")
            else:
                combined = 0.0

            combined_scores[field_key] = combined

        explicit_field_hints = {
            "student_identifier": (
                "roll",
                "reg",
                "registration",
                "enrollment",
                "scholar",
                "student id",
                "student identifier",
                "application no",
                "candidate id",
            ),
            "student_name": ("student name", "candidate name", "full name", "student full name", "student fullname", "candidate"),
            "programme": ("programme", "program", "course", "degree"),
            "department": ("branch", "dept", "department", "discipline", "specialization"),
            "company_name": ("company", "recruiter", "employer", "organization", "firm"),
            "package_value": ("ctc", "package", "salary", "compensation"),
            "placement_status": ("status", "placed", "unplaced", "offer status"),
        }
        for field_key, hints in explicit_field_hints.items():
            if any(hint in cleaned for hint in hints):
                combined_scores[field_key] = min(1.0, combined_scores.get(field_key, 0.0) + 0.20)

        # Rank candidates
        ranked = sorted(combined_scores.items(), key=lambda x: x[1], reverse=True)
        best_field, best_score = ranked[0] if ranked else (None, 0.0)
        if best_score < 0.5:
            return None, 0.0, evidence

        # Detect competing ambiguous candidates
        competing = [
            {"canonical_field": f, "score": round(s, 2)}
            for f, s in ranked[1:4]
            if s >= 0.50 and best_score - s <= 0.20
        ]
        if competing:
            evidence["competing_candidates"] = competing
            evidence["warnings"].append("Multiple candidate canonical fields match with similar confidence.")

        return best_field, round(best_score, 2), evidence

    @classmethod
    def match_column(
        cls,
        raw_col_name: str,
        profile: Any | None = None,
        college_profile: dict[str, str] | None = None,
    ) -> tuple[str | None, float]:
        """
        Backwards-compatible interface returning (canonical_field, confidence_score).
        """
        field, score, _ = cls.match_column_with_evidence(raw_col_name, profile, college_profile)
        return field, score


class ValueNormalizer:
    """Normalizes raw cell values into standard numerical / canonical forms."""

    @staticmethod
    def normalize_package(raw_val: Any, column_context: str | None = None) -> tuple[float | None, str | None]:
        """
        Normalizes various CTC / salary representations to annual numeric float in INR.
        Supports unit context awareness (LPA, INR, Per Month, Annual).
        """
        if raw_val is None or str(raw_val).strip() in (
            "",
            "-",
            "N/A",
            "NA",
            "nil",
            "none",
            "null",
        ):
            return None, None

        s = str(raw_val).strip()
        s_low = s.lower()
        ctx_low = (column_context or "").lower()

        # Check for monthly indicators in column header or cell value
        is_monthly = bool(re.search(r"\b(per month|monthly|pm|p\.m|/mo|stipend)\b", ctx_low + " " + s_low))

        # Check for explicit LPA in cell or column header
        is_lpa = bool(re.search(r"\b(lpa|lakh|lakhs|lac|lacs)\b", ctx_low + " " + s_low))

        # Check for explicit INR / Rupees declaration in column header
        is_explicit_inr = bool(re.search(r"\b(in inr|in rs|in rupees|amount in inr)\b", ctx_low))

        # Clean string of symbols
        cleaned = re.sub(r"[₹$,\s/\-]", "", s).lower()
        num_str = re.sub(r"[^\d.]", "", cleaned)
        if not num_str:
            return None, f"Could not parse numeric amount from '{raw_val}'"

        try:
            val = float(num_str)
        except ValueError:
            return None, f"Invalid numeric value '{raw_val}'"

        # Apply normalization rules
        if is_lpa or (val > 0.5 and val <= 150.0 and not is_explicit_inr):
            annual_val = val * 100000.0
            explanation = "Package value normalized from LPA to annual numeric amount"
        elif is_monthly:
            annual_val = val * 12.0
            explanation = "Monthly compensation annualized to 12 months"
        else:
            annual_val = val
            explanation = "Package value normalized to annual numeric amount"

        # Sanity warning for suspicious amounts
        if annual_val < 30000.0 and annual_val > 0:
            explanation += " (Warning: unusually low annual compensation < ₹30,000)"
        elif annual_val > 250000000.0:
            explanation += " (Warning: unusually high annual compensation > ₹25 Crores)"

        return annual_val, explanation


    @staticmethod
    def normalize_status(raw_val: Any) -> tuple[str, str | None]:
        """
        Normalizes placement status into standard 'PLACED' or 'UNPLACED'.
        """
        if raw_val is None or str(raw_val).strip() in ("", "-", "N/A", "NA"):
            return "UNPLACED", "Empty status interpreted as UNPLACED"

        s = str(raw_val).strip().lower()

        placed_tokens = {
            "placed",
            "yes",
            "y",
            "selected",
            "selected for hire",
            "p",
            "offer",
            "offer received",
            "offer released",
            "placed.",
        }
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

                resolved_field = resolve_canonical_field(canonical_field)
                raw_val = raw_row.get(raw_col)

                if resolved_field == "package_value":
                    norm_val, _ = ValueNormalizer.normalize_package(raw_val)
                    normalized_row["package_value"] = norm_val
                    normalized_row["package_amount"] = norm_val  # alias
                    normalized_row["package_currency"] = "INR"
                    normalized_row["package_period"] = "annual"
                elif resolved_field == "placement_status":
                    norm_val, _ = ValueNormalizer.normalize_status(raw_val)
                    normalized_row["placement_status"] = norm_val
                elif resolved_field == "department":
                    normalized_row["department"] = ValueNormalizer.normalize_department(raw_val)
                elif resolved_field == "company_name":
                    normalized_row["company_name"] = ValueNormalizer.normalize_company(raw_val)
                elif resolved_field == "student_name":
                    normalized_row["student_name"] = str(raw_val).strip() if raw_val is not None else None
                elif resolved_field == "student_identifier":
                    val = str(raw_val).strip() if raw_val is not None else None
                    normalized_row["student_identifier"] = val
                    normalized_row["student_id"] = val  # alias
                elif resolved_field == "placement_period":
                    val = str(raw_val).strip() if raw_val is not None else None
                    normalized_row["placement_period"] = val
                    normalized_row["batch_year"] = val  # alias
                elif resolved_field == "programme":
                    normalized_row["programme"] = str(raw_val).strip() if raw_val is not None else None
                else:
                    normalized_row[resolved_field or canonical_field] = raw_val

            # Infer placement status only when the source status is absent. An
            # explicit but unrecognized status must remain reviewable.
            if ("placement_status" not in normalized_row or normalized_row["placement_status"] is None) and (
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
