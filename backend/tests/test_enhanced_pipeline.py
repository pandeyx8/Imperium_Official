"""
Comprehensive automated tests for enhanced placement pipeline:
1. Multi-row and merged Excel header reconstruction
2. Data-value profiling (types, patterns, ranges, units)
3. Worksheet classification (student records vs summaries vs internships)
4. College-specific mapping profile persistence and reuse
5. Post-mapping cross-column validation
6. Context-aware value normalization (LPA, INR, Monthly stipend * 12)
7. Deterministic analytics calculations
"""

import io
from datetime import date
import openpyxl
import pytest
from sqlalchemy import select

from app.core.database import async_session_maker
from app.models.analysis import MappingProfile
from app.services.analyzer import PlacementAnalyzer
from app.services.mapping_profile import MappingProfileService
from app.services.normalizer import ColumnNormalizer, DatasetProcessor, ValueNormalizer
from app.services.parser import HeaderScorer, ParsedSheet, SpreadsheetParser, WorksheetClassifier
from app.services.profiler import DataProfiler
from app.services.validator import DataQualityValidator


def create_merged_header_workbook() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Placement Data"

    # Row 1: Banner Title
    ws.cell(row=1, column=1, value="NATIONAL INSTITUTE OF TECHNOLOGY - BATCH 2024")
    # Row 2: Empty row
    # Row 3: Merged parent headers
    ws.cell(row=3, column=1, value="Student Info")
    ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=3)
    ws.cell(row=3, column=4, value="Placement Details")
    ws.merge_cells(start_row=3, start_column=4, end_row=3, end_column=5)
    ws.cell(row=3, column=6, value="Status")

    # Row 4: Child headers
    ws.cell(row=4, column=1, value="Roll No")
    ws.cell(row=4, column=2, value="Full Name")
    ws.cell(row=4, column=3, value="Branch")
    ws.cell(row=4, column=4, value="Company")
    ws.cell(row=4, column=5, value="Annual CTC (LPA)")
    ws.cell(row=4, column=6, value="Result")

    # Data Rows (Rows 5 to 8)
    data = [
        ("CS101", "Aarav Sharma", "Computer Science", "Google", "24.5 LPA", "Placed"),
        ("CS102", "Priya Patel", "Electronics", "Microsoft", "18.0 LPA", "Selected"),
        ("ME101", "Rohan Verma", "Mechanical", "Tata Motors", "6.5 LPA", "Placed"),
        ("CE101", "Neha Singh", "Civil", None, None, "Unplaced"),
    ]
    for row_idx, row_vals in enumerate(data, start=5):
        for col_idx, val in enumerate(row_vals, start=1):
            ws.cell(row=row_idx, column=col_idx, value=val)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_multi_row_merged_header_parsing():
    file_bytes = create_merged_header_workbook()
    parsed = SpreadsheetParser.parse_file("nit_placements.xlsx", file_bytes)

    assert parsed.primary_sheet_name == "Placement Data"
    sheet = parsed.parsed_sheet
    assert sheet.header_row_index == 2  # 0-indexed row 3 (parent) / row 4 (child)
    assert sheet.header_row_count == 2

    # Check reconstructed hierarchy
    expected_reconstructed = [
        "Student Info - Roll No",
        "Student Info - Full Name",
        "Student Info - Branch",
        "Placement Details - Company",
        "Placement Details - Annual CTC (LPA)",
        "Status - Result",
    ]
    assert sheet.columns == expected_reconstructed
    assert len(sheet.records) == 4

    # Verify original headers were preserved
    assert "Roll No" in sheet.original_headers
    assert "Annual CTC (LPA)" in sheet.original_headers


def test_data_value_profiling():
    file_bytes = create_merged_header_workbook()
    parsed = SpreadsheetParser.parse_file("nit_placements.xlsx", file_bytes)
    profiles = parsed.parsed_sheet.profiles

    ctc_col = "Placement Details - Annual CTC (LPA)"
    assert ctc_col in profiles
    ctc_prof = profiles[ctc_col]
    assert ctc_prof.inferred_type == "currency_lpa"
    assert ctc_prof.patterns["has_lpa_terms"] is True
    assert ctc_prof.field_compatibilities["package_value"] >= 0.85

    roll_col = "Student Info - Roll No"
    roll_prof = profiles[roll_col]
    assert roll_prof.inferred_type == "identifier"
    assert roll_prof.field_compatibilities["student_identifier"] >= 0.85

    status_col = "Status - Result"
    status_prof = profiles[status_col]
    assert status_prof.inferred_type == "status_boolean"
    assert status_prof.field_compatibilities["placement_status"] >= 0.90


def test_worksheet_classification():
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "Final Placements 2024"
    ws1.cell(row=1, column=1, value="Roll No")
    ws1.cell(row=1, column=2, value="Student")
    ws1.cell(row=1, column=3, value="Company")
    ws1.cell(row=2, column=1, value="CS01")
    ws1.cell(row=2, column=2, value="Aarav")
    ws1.cell(row=2, column=3, value="TCS")

    ws2 = wb.create_sheet(title="Summer Internships")
    ws2.cell(row=1, column=1, value="Intern Name")
    ws2.cell(row=1, column=2, value="Stipend")
    ws2.cell(row=2, column=1, value="Aarav")
    ws2.cell(row=2, column=2, value="25000")

    ws3 = wb.create_sheet(title="Company Wise Summary")
    ws3.cell(row=1, column=1, value="Company")
    ws3.cell(row=1, column=2, value="Total Offers")
    ws3.cell(row=2, column=1, value="TCS")
    ws3.cell(row=2, column=2, value="10")

    ws4 = wb.create_sheet(title="Dept Stats")
    ws4.cell(row=1, column=1, value="Department")
    ws4.cell(row=1, column=2, value="Placed Count")
    ws4.cell(row=2, column=1, value="CSE")
    ws4.cell(row=2, column=2, value="50")

    buf = io.BytesIO()
    wb.save(buf)
    file_bytes = buf.getvalue()

    parsed = SpreadsheetParser.parse_file("multi_sheet.xlsx", file_bytes)
    sheet_map = {s.name: s.classification for s in parsed.sheets}

    assert sheet_map["Final Placements 2024"] == "STUDENT_PLACEMENTS"
    assert sheet_map["Summer Internships"] == "INTERNSHIPS"
    assert sheet_map["Company Wise Summary"] == "COMPANY_SUMMARY"
    assert sheet_map["Dept Stats"] == "DEPARTMENT_SUMMARY"
    # Primary sheet must be student placement records
    assert parsed.primary_sheet_name == "Final Placements 2024"


def test_value_normalization_lpa_and_monthly():
    # 1. Standard LPA expression
    norm_val, _ = ValueNormalizer.normalize_package("24.5 LPA")
    assert norm_val == 2450000.0

    # 2. Currency symbol + LPA
    norm_val2, _ = ValueNormalizer.normalize_package("₹ 18.5 LPA")
    assert norm_val2 == 1850000.0

    # 3. Currency symbol formatted INR string
    norm_val3, _ = ValueNormalizer.normalize_package("₹ 7,50,000")
    assert norm_val3 == 750000.0

    # 4. Monthly compensation context
    norm_monthly, _ = ValueNormalizer.normalize_package("50,000", column_context="Monthly Stipend / Salary")
    assert norm_monthly == 600000.0  # 50,000 * 12 = 6,00,000 INR annual


def test_unplaced_status_with_company_preserved():
    # If a student interviewed with a company but was Rejected, placement_status must remain UNPLACED
    norm_status, _ = ValueNormalizer.normalize_status("Rejected")
    assert norm_status == "UNPLACED"

    norm_status2, _ = ValueNormalizer.normalize_status("Not Placed")
    assert norm_status2 == "UNPLACED"


@pytest.mark.asyncio
async def test_college_mapping_profile_service():
    async with async_session_maker() as db:
        # Save a new institutional mapping profile
        custom_mappings = {
            "Reg_Code": "student_identifier",
            "Candidate": "student_name",
            "Specialization": "department",
            "Hired_By": "company_name",
            "Salary_Lakhs": "package_value",
            "Offer_Status": "placement_status",
        }
        saved_prof = await MappingProfileService.save_profile(
            db=db,
            institution_name="Apex University of Technology",
            column_mappings=custom_mappings,
            profile_name="Batch 2024 Custom",
        )
        assert saved_prof.id is not None

        # Verify retrieval by institution name
        retrieved = await MappingProfileService.get_profile_by_institution("Apex University of Technology", db=db)
        assert retrieved is not None
        assert retrieved.column_mappings["Salary_Lakhs"] == "package_value"

        # Verify profile discovery by matching incoming column headers
        test_headers = ["Reg_Code", "Candidate", "Specialization", "Hired_By", "Salary_Lakhs", "Offer_Status"]
        matched = await MappingProfileService.find_profile_by_headers(headers=test_headers, db=db)
        assert matched is not None
        assert matched.institution_name == "Apex University of Technology"

        # Match column with college profile evidence
        matched_field, conf, evidence = ColumnNormalizer.match_column_with_evidence(
            "Salary_Lakhs", college_profile=matched.column_mappings
        )
        assert matched_field == "package_value"
        assert conf == 1.0
        assert evidence["source"] == "college_profile"


def test_post_mapping_cross_column_validation():
    records = [
        # Student 1: Valid placed
        {
            "student_identifier": "NIT01",
            "student_name": "Aditya Rao",
            "department": "CSE",
            "placement_status": "PLACED",
            "company_name": "Amazon",
            "package_value": 2800000.0,
            "offer_date": "2024-03-01",
            "joining_date": "2024-07-01",
        },
        # Student 2: Conflicting UNPLACED with compensation
        {
            "student_identifier": "NIT02",
            "student_name": "Bhavna Jain",
            "department": "ECE",
            "placement_status": "UNPLACED",
            "company_name": "Oracle",
            "package_value": 1200000.0,
        },
        # Student 3: Joining date before offer date
        {
            "student_identifier": "NIT03",
            "student_name": "Chetan Kumar",
            "department": "MECH",
            "placement_status": "PLACED",
            "company_name": "L&T",
            "package_value": 700000.0,
            "offer_date": "2024-08-01",
            "joining_date": "2024-05-01",  # Joining precedes offer
        },
        # Student 4: Duplicate ID NIT01 with conflicting name
        {
            "student_identifier": "NIT01",
            "student_name": "Different Name",
            "department": "CSE",
            "placement_status": "PLACED",
            "company_name": "Adobe",
            "package_value": 3200000.0,
        },
        # Student 5: Extreme suspicious package
        {
            "student_identifier": "NIT05",
            "student_name": "Divya Sharma",
            "department": "IT",
            "placement_status": "PLACED",
            "company_name": "Meta",
            "package_value": 500000000.0,  # 50 Crores
        },
    ]

    res = DataQualityValidator.validate_records(records, sheet_name="Final Placements")
    issue_types = {i["type"] for i in res.issues}

    # Verify all expected anomalies are detected
    assert "duplicate_records" in issue_types
    assert "inconsistent_student_id_name" in issue_types
    assert "conflicting_unplaced_status" in issue_types
    assert "joining_before_offer_date" in issue_types
    assert "suspicious_package_values" in issue_types

    # Verify audit details
    dup_issue = next(i for i in res.issues if i["type"] == "duplicate_records")
    assert dup_issue["sheet_name"] == "Final Placements"
    assert len(dup_issue["affected_rows"]) > 0


def test_full_pipeline_end_to_end_deterministic_math():
    file_bytes = create_merged_header_workbook()
    parsed = SpreadsheetParser.parse_file("nit_placements.xlsx", file_bytes)

    # 1. Map columns using evidence
    col_mappings = {}
    for col in parsed.parsed_sheet.columns:
        prof = parsed.parsed_sheet.profiles.get(col)
        matched_field, _, _ = ColumnNormalizer.match_column_with_evidence(col, profile=prof)
        col_mappings[col] = matched_field

    # 2. Process records
    processed = DatasetProcessor.process_records(
        columns=parsed.parsed_sheet.columns,
        column_mappings=col_mappings,
        raw_records=parsed.parsed_sheet.records,
    )
    norm_records = [r["normalized_data"] for r in processed]

    # 3. Compute deterministic KPIs
    kpis = PlacementAnalyzer.compute_overview_kpis(norm_records)
    assert kpis.total_students == 4
    assert kpis.placed_students == 3
    assert kpis.unplaced_students == 1
    assert kpis.placement_percentage == 75.0
    assert kpis.highest_package == 2450000.0
    assert kpis.lowest_package == 650000.0
    assert kpis.average_package == round((2450000.0 + 1800000.0 + 650000.0) / 3, 2)
