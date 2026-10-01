import io
import re
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd

try:
    from app.core.logging import logger
except ImportError:
    from backend.app.core.logging import logger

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
    "company",
    "recruiter",
    "package",
    "ctc",
    "salary",
    "compensation",
    "lpa",
    "offer",
    "batch",
    "year",
    "gender",
}


class SheetInfo:
    def __init__(self, name: str, row_count: int, col_count: int, placement_score: float = 0.0):
        self.name = name
        self.row_count = row_count
        self.col_count = col_count
        self.placement_score = placement_score

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "row_count": self.row_count,
            "col_count": self.col_count,
            "placement_score": round(self.placement_score, 2),
        }


class ParsedSheet:
    def __init__(
        self,
        sheet_name: str,
        header_row_index: int,
        columns: list[str],
        records: list[dict[str, Any]],
        sample_previews: dict[str, list[Any]],
    ):
        self.sheet_name = sheet_name
        self.header_row_index = header_row_index
        self.columns = columns
        self.records = records
        self.sample_previews = sample_previews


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


class SpreadsheetParser:
    """Production-grade parser supporting non-standard Excel/CSV spreadsheets."""

    @staticmethod
    def _clean_token(val: Any) -> str:
        if val is None or pd.isna(val):
            return ""
        # Remove special characters and lowercase
        cleaned = re.sub(r"[^a-zA-Z0-9\s]", "", str(val)).strip().lower()
        return cleaned

    @classmethod
    def score_row_for_header(cls, row_values: list[Any]) -> tuple[int, list[str]]:
        """Calculates header confidence score based on placement keyword density."""
        cleaned_cells = [cls._clean_token(v) for v in row_values if v is not None and str(v).strip()]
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
        """
        Scans the top rows of a dataframe to identify the actual table header row,
        bypassing title or college banner metadata rows.
        """
        best_row_idx = 0
        max_score = -1

        search_limit = min(max_search_rows, len(df_raw))
        for r_idx in range(search_limit):
            row_vals = df_raw.iloc[r_idx].dropna().tolist()
            score, _ = cls.score_row_for_header(row_vals)
            # Favor rows with higher unique keyword matches
            if score > max_score:
                max_score = score
                best_row_idx = r_idx

        # If no significant keywords were found, default to first row with > 2 non-empty cells
        if max_score <= 1:
            for r_idx in range(search_limit):
                if df_raw.iloc[r_idx].count() >= 2:
                    return r_idx
            return 0

        return best_row_idx

    @classmethod
    def _score_sheet(cls, sheet_name: str, df_preview: pd.DataFrame) -> float:
        """Determines likelihood that this sheet contains student placement records."""
        score = 0.0
        clean_name = cls._clean_token(sheet_name)
        if any(kw in clean_name for kw in ["placement", "placed", "final", "selected"]):
            score += 5.0
        elif any(kw in clean_name for kw in ["student", "data", "sheet"]):
            score += 1.0

        # Sample top 10 rows for keywords
        preview_rows = df_preview.head(10).values.flatten()
        kw_hits, _ = cls.score_row_for_header(list(preview_rows))
        score += float(kw_hits)
        return score

    @classmethod
    def parse_csv(cls, file_bytes: bytes) -> ParsedWorkbook:
        """Parses CSV format data."""
        # Try utf-8 first, fallback to latin-1
        try:
            df_raw = pd.read_csv(io.BytesIO(file_bytes), header=None, dtype=str)
        except UnicodeDecodeError:
            df_raw = pd.read_csv(io.BytesIO(file_bytes), header=None, dtype=str, encoding="latin-1")

        # Detect header row
        header_idx = cls.detect_header_row(df_raw)

        # Build clean dataframe using detected header row
        headers = [
            str(col).strip() if pd.notna(col) else f"Column_{i + 1}" for i, col in enumerate(df_raw.iloc[header_idx])
        ]
        # Disambiguate duplicate header names
        seen = {}
        unique_headers = []
        for h in headers:
            base_h = h if h else "Column"
            if base_h in seen:
                seen[base_h] += 1
                unique_headers.append(f"{base_h}_{seen[base_h]}")
            else:
                seen[base_h] = 0
                unique_headers.append(base_h)

        data_df = df_raw.iloc[header_idx + 1 :].copy()
        data_df.columns = unique_headers

        # Drop entirely empty rows and columns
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

        # Extract sample values (up to 5 non-null values per column)
        sample_previews = {}
        for col in columns:
            series = data_df[col].dropna()
            non_empty = [str(v).strip() for v in series if str(v).strip()]
            sample_previews[col] = non_empty[:5]

        sheet_info = SheetInfo(
            name="CSV Data",
            row_count=len(records),
            col_count=len(columns),
            placement_score=10.0,
        )
        parsed_sheet = ParsedSheet(
            sheet_name="CSV Data",
            header_row_index=header_idx,
            columns=columns,
            records=records,
            sample_previews=sample_previews,
        )

        return ParsedWorkbook(
            sheets=[sheet_info],
            primary_sheet_name="CSV Data",
            parsed_primary_sheet=parsed_sheet,
        )

    @classmethod
    def parse_xlsx(cls, file_bytes: bytes) -> ParsedWorkbook:
        """Parses multi-sheet XLSX format workbooks."""
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
        sheet_names = wb.sheetnames
        wb.close()

        sheets_info: list[SheetInfo] = []
        best_sheet_name = sheet_names[0]
        highest_score = -1.0

        for s_name in sheet_names:
            try:
                # Read first 20 rows to evaluate structure
                df_preview = pd.read_excel(
                    io.BytesIO(file_bytes),
                    sheet_name=s_name,
                    header=None,
                    nrows=25,
                    dtype=str,
                )
                score = cls._score_sheet(s_name, df_preview)
                # Count non-empty rows roughly
                sheets_info.append(
                    SheetInfo(
                        name=s_name,
                        row_count=len(df_preview),
                        col_count=len(df_preview.columns),
                        placement_score=score,
                    )
                )
                if score > highest_score:
                    highest_score = score
                    best_sheet_name = s_name
            except Exception as e:
                logger.warning(f"Error inspecting sheet '{s_name}': {e}")
                sheets_info.append(SheetInfo(name=s_name, row_count=0, col_count=0, placement_score=0.0))

        # Parse primary sheet completely
        df_raw = pd.read_excel(io.BytesIO(file_bytes), sheet_name=best_sheet_name, header=None, dtype=str)
        header_idx = cls.detect_header_row(df_raw)

        raw_headers = [
            str(col).strip() if pd.notna(col) else f"Column_{i + 1}" for i, col in enumerate(df_raw.iloc[header_idx])
        ]
        seen = {}
        unique_headers = []
        for h in raw_headers:
            base_h = h if h else "Column"
            if base_h in seen:
                seen[base_h] += 1
                unique_headers.append(f"{base_h}_{seen[base_h]}")
            else:
                seen[base_h] = 0
                unique_headers.append(base_h)

        data_df = df_raw.iloc[header_idx + 1 :].copy()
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

        parsed_sheet = ParsedSheet(
            sheet_name=best_sheet_name,
            header_row_index=header_idx,
            columns=columns,
            records=records,
            sample_previews=sample_previews,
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
