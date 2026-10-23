"""
Production-grade Excel and CSV spreadsheet parser with:
- Multi-row & merged header detection and reconstruction
- Robust multi-factor header candidate scoring
- Worksheet & table classification (student records vs summaries vs internships)
- Data value profiling integration
"""

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd

try:
    from app.core.logging import logger
    from app.services.profiler import ColumnProfile, DataProfiler
except ImportError:
    from backend.app.core.logging import logger
    from backend.app.services.profiler import ColumnProfile, DataProfiler

PLACEMENT_KEYWORDS = {
    "placement",
    "placed",
    "status",
    "student",
    "candidate",
    "roll",
    "reg",
    "enrollment",
    "name",
    "department",
    "branch",
    "dept",
    "course",
    "programme",
    "program",
    "degree",
    "company",
    "recruiter",
    "employer",
    "organization",
    "package",
    "ctc",
    "salary",
    "compensation",
    "lpa",
    "offer",
    "batch",
    "year",
    "gender",
    "sex",
    "category",
    "cgpa",
    "percentage",
}


class SheetInfo:
    def __init__(
        self,
        name: str,
        row_count: int,
        col_count: int,
        placement_score: float = 0.0,
        classification: str = "STUDENT_PLACEMENTS",
        classification_confidence: float = 1.0,
    ):
        self.name = name
        self.row_count = row_count
        self.col_count = col_count
        self.placement_score = placement_score
        self.classification = classification
        self.classification_confidence = classification_confidence

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "row_count": self.row_count,
            "col_count": self.col_count,
            "placement_score": round(self.placement_score, 2),
            "classification": self.classification,
            "classification_confidence": round(self.classification_confidence, 2),
        }


class ParsedSheet:
    def __init__(
        self,
        sheet_name: str,
        header_row_index: int,
        header_row_count: int = 1,
        columns: list[str] | None = None,
        original_headers: list[str] | None = None,
        records: list[dict[str, Any]] | None = None,
        sample_previews: dict[str, list[Any]] | None = None,
        classification: str = "STUDENT_PLACEMENTS",
        profiles: dict[str, ColumnProfile] | None = None,
    ):
        self.sheet_name = sheet_name
        self.header_row_index = header_row_index
        self.header_row_count = header_row_count
        self.columns = columns or []
        self.original_headers = original_headers or self.columns
        self.records = records or []
        self.sample_previews = sample_previews or {}
        self.classification = classification
        self.profiles = profiles or {}


class ParsedWorkbook:
    def __init__(
        self,
        sheets: list[SheetInfo],
        primary_sheet_name: str,
        parsed_primary_sheet: ParsedSheet,
    ):
        self.sheets = sheets
        self.primary_sheet_name = primary_sheet_name
        self.parsed_sheet = parsed_primary_sheet


class WorksheetClassifier:
    """Classifies worksheets into functional categories to prevent double-counting summaries."""

    @classmethod
    def classify_sheet(cls, sheet_name: str, df: pd.DataFrame) -> tuple[str, float]:
        name_clean = sheet_name.lower().strip()

        # 1. Check for Internship sheets
        if any(kw in name_clean for kw in ["intern", "internship", "summer", "stipend"]):
            return "INTERNSHIPS", 0.90

        # 2. Check for Company Summary sheets
        if any(kw in name_clean for kw in ["company wise", "recruiter wise", "employer summary", "company summary"]):
            return "COMPANY_SUMMARY", 0.95

        # 3. Check for Department Summary sheets
        if any(
            kw in name_clean
            for kw in [
                "branch wise",
                "dept wise",
                "department wise",
                "stream wise",
                "discipline summary",
                "dept stats",
                "department stats",
                "branch stats",
                "dept summary",
            ]
        ):
            return "DEPARTMENT_SUMMARY", 0.95

        # 4. Check for Overview / Dashboard sheets
        if any(kw in name_clean for kw in ["overview", "guideline", "dashboard", "notice", "instructions", "summary stats"]):
            return "DASHBOARD_STATS", 0.85

        # 5. Inspect top rows and headers in content
        top_text = " ".join([str(v).lower() for v in df.head(10).values.flatten() if pd.notna(v)])

        if any(kw in top_text for kw in ["stipend", "internship duration"]):
            return "INTERNSHIPS", 0.85

        # Check for aggregate table indicators (Total placed, % placed without student rows)
        has_student_identifiers = any(
            kw in top_text for kw in ["roll no", "enrollment", "student name", "candidate name", "usn", "reg no"]
        )
        has_summary_aggregates = any(
            kw in top_text for kw in ["total placed", "total offers", "placement %", "pass out batch"]
        ) and not has_student_identifiers

        if has_summary_aggregates:
            if "department" in top_text or "branch" in top_text:
                return "DEPARTMENT_SUMMARY", 0.80
            return "COMPANY_SUMMARY", 0.80

        if has_student_identifiers or any(kw in name_clean for kw in ["placement", "placed", "final", "selected"]):
            return "STUDENT_PLACEMENTS", 0.95

        return "UNKNOWN", 0.50


class HeaderScorer:
    """Multi-factor header candidate evaluation and multi-row header detector."""

    @staticmethod
    def _clean_token(val: Any) -> str:
        if val is None or pd.isna(val):
            return ""
        return re.sub(r"[^a-zA-Z0-9\s]", "", str(val)).strip().lower()

    @classmethod
    def evaluate_row(cls, row_vals: list[Any]) -> tuple[float, list[str]]:
        non_empty = [str(v).strip() for v in row_vals if v is not None and pd.notna(v) and str(v).strip()]
        if not non_empty:
            return -10.0, []

        total_cols = len(row_vals)
        non_empty_count = len(non_empty)
        density = non_empty_count / total_cols if total_cols > 0 else 0.0

        # Check for disclaimer / sentence rows (usually long text in 1 or 2 cells)
        avg_len = sum(len(s) for s in non_empty) / non_empty_count
        if non_empty_count <= 2 and (avg_len > 40 or total_cols >= 5):
            return -5.0, []

        first_val = non_empty[0].lower()
        if any(first_val.startswith(p) for p in ["note:", "disclaimer:", "office of", "report generated", "page "]):
            return -8.0, []

        # Find placement keyword matches
        matches = []
        for cell in non_empty:
            cell_tokens = set(re.findall(r"[a-z0-9]+", cell.lower()))
            matched = cell_tokens.intersection(PLACEMENT_KEYWORDS)
            if matched:
                matches.extend(list(matched))
            else:
                for kw in PLACEMENT_KEYWORDS:
                    if kw in cell.lower():
                        matches.append(kw)
                        break

        unique_matches = list(set(matches))
        unique_labels = len(set(non_empty))
        distinct_ratio = unique_labels / non_empty_count if non_empty_count > 0 else 0.0

        # Multi-factor score formula
        score = (len(unique_matches) * 3.0) + (density * 2.0) + (distinct_ratio * 1.5)
        return score, unique_matches

    @classmethod
    def detect_header(
        cls,
        df_raw: pd.DataFrame,
        merged_ranges: list[tuple[int, int, int, int, str]] | None = None,
        max_search_rows: int = 15,
    ) -> tuple[int, int, list[str], list[str]]:
        """
        Scans top rows to find optimal single or multi-row table headers.
        Returns: (header_row_index, header_row_count, reconstructed_headers, original_headers)
        """
        if df_raw.empty or len(df_raw) == 0:
            return 0, 1, ["Column_1"], ["Column_1"]

        search_limit = min(max_search_rows, len(df_raw))
        best_single_idx = 0
        max_single_score = -100.0

        for r_idx in range(search_limit):
            row_vals = df_raw.iloc[r_idx].tolist()
            score, _ = cls.evaluate_row(row_vals)
            if score > max_single_score:
                max_single_score = score
                best_single_idx = r_idx

        # If no keywords matched well, find first row with >= 2 non-empty cells
        if max_single_score <= 1.0:
            for r_idx in range(search_limit):
                if df_raw.iloc[r_idx].count() >= 2:
                    best_single_idx = r_idx
                    break

        # Check for multi-row headers (Row r_idx - 1 parent + Row r_idx child, OR Row r_idx + r_idx + 1)
        # 1. Excel Merged Cell Hierarchy
        if merged_ranges:
            # Check if best_single_idx has a parent row directly above it with merged spans
            parent_idx = best_single_idx - 1
            if parent_idx >= 0:
                parent_merged = [
                    (min_c, max_c, val)
                    for (min_c, min_r, max_c, max_r, val) in merged_ranges
                    if min_r - 1 <= parent_idx <= max_r - 1 and min_c < max_c and val
                ]
                if parent_merged:
                    # Construct multi-row header
                    child_vals = [
                        str(col).strip() if pd.notna(col) else f"Column_{i + 1}"
                        for i, col in enumerate(df_raw.iloc[best_single_idx])
                    ]
                    reconstructed = []
                    for col_idx, child in enumerate(child_vals):
                        parent_val = None
                        for min_c, max_c, p_val in parent_merged:
                            if min_c - 1 <= col_idx <= max_c - 1:
                                parent_val = str(p_val).strip()
                                break
                        if not parent_val and col_idx < len(df_raw.columns):
                            raw_p = df_raw.iloc[parent_idx, col_idx]
                            if pd.notna(raw_p) and str(raw_p).strip() and len(str(raw_p).strip()) < 40:
                                parent_val = str(raw_p).strip()

                        if parent_val and parent_val.lower() not in child.lower():
                            reconstructed.append(f"{parent_val} - {child}")
                        else:
                            reconstructed.append(child)

                    return parent_idx, 2, reconstructed, child_vals

        # 2. CSV / Plain Adjacent Header Row Pattern
        if best_single_idx > 0:
            candidate_parent = df_raw.iloc[best_single_idx - 1].tolist()
            p_score, p_matches = cls.evaluate_row(candidate_parent)
            # If parent row has sparse headers and is immediately above a child header row
            p_non_empty = [v for v in candidate_parent if pd.notna(v) and str(v).strip()]
            if 1 <= len(p_non_empty) < len(candidate_parent) and p_score >= 0.0:
                child_vals = [
                    str(col).strip() if pd.notna(col) else f"Column_{i + 1}"
                    for i, col in enumerate(df_raw.iloc[best_single_idx])
                ]
                # Forward-fill parent labels across blanks
                filled_parents: list[str | None] = []
                last_p = None
                for p_cell in candidate_parent:
                    if pd.notna(p_cell) and str(p_cell).strip():
                        last_p = str(p_cell).strip()
                    filled_parents.append(last_p)

                reconstructed = []
                for p_label, c_label in zip(filled_parents, child_vals):
                    if p_label and p_label.lower() not in c_label.lower() and len(p_label) < 40:
                        reconstructed.append(f"{p_label} - {c_label}")
                    else:
                        reconstructed.append(c_label)

                return best_single_idx - 1, 2, reconstructed, child_vals

        # Single row header default
        raw_headers = [
            str(col).strip() if pd.notna(col) else f"Column_{i + 1}"
            for i, col in enumerate(df_raw.iloc[best_single_idx])
        ]
        return best_single_idx, 1, raw_headers, raw_headers


class SpreadsheetParser:
    """Production-grade parser supporting multi-sheet and non-standard Excel/CSV spreadsheets."""

    @staticmethod
    def _disambiguate_headers(headers: list[str]) -> list[str]:
        seen: dict[str, int] = {}
        unique_headers = []
        for h in headers:
            base_h = h if h and str(h).strip() else "Column"
            if base_h in seen:
                seen[base_h] += 1
                unique_headers.append(f"{base_h}_{seen[base_h]}")
            else:
                seen[base_h] = 0
                unique_headers.append(base_h)
        return unique_headers

    @classmethod
    def score_row_for_header(cls, row_values: list[Any]) -> tuple[int, list[str]]:
        """Backwards-compatible keyword scoring for legacy tests."""
        cleaned_cells = [
            re.sub(r"[^a-zA-Z0-9\s]", "", str(v)).strip().lower()
            for v in row_values
            if v is not None and pd.notna(v) and str(v).strip()
        ]
        if not cleaned_cells:
            return 0, []

        matches = []
        for cell in cleaned_cells:
            tokens = set(cell.split())
            matched = tokens.intersection(PLACEMENT_KEYWORDS)
            if matched:
                matches.extend(list(matched))
            else:
                for kw in PLACEMENT_KEYWORDS:
                    if kw in cell:
                        matches.append(kw)
                        break

        unique_matches = list(set(matches))
        return len(unique_matches), unique_matches

    @classmethod
    def detect_header_row(cls, df_raw: pd.DataFrame, max_search_rows: int = 15) -> int:
        """Backwards-compatible method returning detected header row index."""
        header_idx, _, _, _ = HeaderScorer.detect_header(df_raw, max_search_rows=max_search_rows)
        return header_idx

    @classmethod
    def parse_csv(cls, file_bytes: bytes) -> ParsedWorkbook:
        """Parses CSV format data with multi-row detection and value profiling."""
        import csv
        try:
            df_raw = pd.read_csv(io.BytesIO(file_bytes), header=None, dtype=str)
        except Exception:
            try:
                text = file_bytes.decode("utf-8")
            except UnicodeDecodeError:
                text = file_bytes.decode("latin-1", errors="replace")
            reader = csv.reader(io.StringIO(text))
            rows = [r for r in reader if any(str(c).strip() for c in r)]
            if rows:
                max_cols = max(len(r) for r in rows)
                padded_rows = [r + [""] * (max_cols - len(r)) for r in rows]
                df_raw = pd.DataFrame(padded_rows, dtype=str)
            else:
                df_raw = pd.DataFrame(dtype=str)

        # Classify CSV table
        classification, class_conf = WorksheetClassifier.classify_sheet("CSV Data", df_raw)

        # Detect header and multi-row headers
        header_idx, header_count, reconstructed_headers, orig_headers = HeaderScorer.detect_header(df_raw)
        unique_headers = cls._disambiguate_headers(reconstructed_headers)

        # Build clean data slice
        data_df = df_raw.iloc[header_idx + header_count :].copy()
        data_df.columns = unique_headers

        data_df.dropna(how="all", inplace=True)
        data_df = data_df.loc[:, ~data_df.columns.str.startswith("Unnamed")]
        data_df.dropna(axis=1, how="all", inplace=True)

        columns = list(data_df.columns)
        data_df = data_df.where(pd.notna(data_df), None)
        raw_dict_list = data_df.to_dict(orient="records")
        records = [
            {
                k: (None if (pd.isna(v) or str(v).strip().lower() in ("nan", "none", "null")) else str(v).strip())
                for k, v in r.items()
            }
            for r in raw_dict_list
        ]

        sample_previews = {}
        for col in columns:
            series = data_df[col].dropna()
            non_empty = [str(v).strip() for v in series if str(v).strip()]
            sample_previews[col] = non_empty[:5]

        # Profile dataset values
        profiles = DataProfiler.profile_dataset(columns, records)

        sheet_info = SheetInfo(
            name="CSV Data",
            row_count=len(records),
            col_count=len(columns),
            placement_score=10.0,
            classification=classification,
            classification_confidence=class_conf,
        )
        parsed_sheet = ParsedSheet(
            sheet_name="CSV Data",
            header_row_index=header_idx,
            header_row_count=header_count,
            columns=columns,
            original_headers=orig_headers,
            records=records,
            sample_previews=sample_previews,
            classification=classification,
            profiles=profiles,
        )

        return ParsedWorkbook(
            sheets=[sheet_info],
            primary_sheet_name="CSV Data",
            parsed_primary_sheet=parsed_sheet,
        )

    @classmethod
    def parse_xlsx(cls, file_bytes: bytes) -> ParsedWorkbook:
        """Parses multi-sheet XLSX format workbooks with merged cell metadata and sheet classification."""
        # Load workbook with openpyxl to inspect merged cells and true sheet names
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
        sheet_names = wb.sheetnames

        sheets_info: list[SheetInfo] = []
        sheet_dfs: dict[str, pd.DataFrame] = {}
        sheet_merged_ranges: dict[str, list[tuple[int, int, int, int, str]]] = {}

        best_sheet_name = sheet_names[0]
        highest_score = -100.0

        for s_name in sheet_names:
            ws = wb[s_name]

            # Extract merged ranges for this sheet (min_col, min_row, max_col, max_row, value)
            merged_info = []
            for rng in ws.merged_cells.ranges:
                cell_val = ws.cell(rng.min_row, rng.min_col).value
                merged_info.append((rng.min_col, rng.min_row, rng.max_col, rng.max_row, str(cell_val or "")))
            sheet_merged_ranges[s_name] = merged_info

            try:
                df_sheet = pd.read_excel(io.BytesIO(file_bytes), sheet_name=s_name, header=None, dtype=str)
                sheet_dfs[s_name] = df_sheet

                classification, class_conf = WorksheetClassifier.classify_sheet(s_name, df_sheet)

                # Score sheet: Prioritize student placement records over summary sheets
                base_score = 0.0
                if classification == "STUDENT_PLACEMENTS":
                    base_score += 15.0
                elif classification == "INTERNSHIPS":
                    base_score += 8.0
                elif classification in ("COMPANY_SUMMARY", "DEPARTMENT_SUMMARY"):
                    base_score += 3.0  # Kept lower so summaries are not chosen as primary candidate rows

                # Evaluate header score
                h_idx, _, _, _ = HeaderScorer.detect_header(df_sheet, merged_ranges=merged_info)
                h_score, _ = HeaderScorer.evaluate_row(df_sheet.iloc[h_idx].tolist())
                total_sheet_score = base_score + h_score

                # Calculate true row and col count
                non_empty_rows = df_sheet.dropna(how="all")
                s_info = SheetInfo(
                    name=s_name,
                    row_count=len(non_empty_rows),
                    col_count=len(df_sheet.columns),
                    placement_score=total_sheet_score,
                    classification=classification,
                    classification_confidence=class_conf,
                )
                sheets_info.append(s_info)

                if total_sheet_score > highest_score:
                    highest_score = total_sheet_score
                    best_sheet_name = s_name

            except Exception as e:
                logger.warning(f"Error inspecting sheet '{s_name}': {e}")
                sheets_info.append(SheetInfo(name=s_name, row_count=0, col_count=0, placement_score=0.0))

        wb.close()

        # Parse selected primary sheet
        df_primary = sheet_dfs[best_sheet_name]
        merged_info = sheet_merged_ranges.get(best_sheet_name, [])

        h_idx, h_count, reconstructed_headers, orig_headers = HeaderScorer.detect_header(
            df_primary, merged_ranges=merged_info
        )
        unique_headers = cls._disambiguate_headers(reconstructed_headers)

        data_df = df_primary.iloc[h_idx + h_count :].copy()
        data_df.columns = unique_headers
        data_df.dropna(how="all", inplace=True)
        data_df.dropna(axis=1, how="all", inplace=True)

        columns = list(data_df.columns)
        data_df = data_df.where(pd.notna(data_df), None)
        raw_dict_list = data_df.to_dict(orient="records")
        records = [
            {
                k: (None if (pd.isna(v) or str(v).strip().lower() in ("nan", "none", "null")) else str(v).strip())
                for k, v in r.items()
            }
            for r in raw_dict_list
        ]

        # Update actual count for primary sheet
        for s in sheets_info:
            if s.name == best_sheet_name:
                s.row_count = len(records)
                s.col_count = len(columns)

        sample_previews = {}
        for col in columns:
            series = data_df[col].dropna()
            non_empty = [str(v).strip() for v in series if str(v).strip()]
            sample_previews[col] = non_empty[:5]

        # Profile dataset values
        profiles = DataProfiler.profile_dataset(columns, records)

        primary_classification = "STUDENT_PLACEMENTS"
        for s in sheets_info:
            if s.name == best_sheet_name:
                primary_classification = s.classification

        parsed_sheet = ParsedSheet(
            sheet_name=best_sheet_name,
            header_row_index=h_idx,
            header_row_count=h_count,
            columns=columns,
            original_headers=orig_headers,
            records=records,
            sample_previews=sample_previews,
            classification=primary_classification,
            profiles=profiles,
        )

        return ParsedWorkbook(
            sheets=sheets_info,
            primary_sheet_name=best_sheet_name,
            parsed_primary_sheet=parsed_sheet,
        )

    @classmethod
    def parse_file(cls, filename: str, file_bytes: bytes) -> ParsedWorkbook:
        ext = Path(filename).suffix.lower()
        if ext == ".csv":
            return cls.parse_csv(file_bytes)
        elif ext == ".xlsx":
            return cls.parse_xlsx(file_bytes)
        else:
            raise ValueError(f"Unsupported format: {ext}")
