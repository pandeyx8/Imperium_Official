import io
import uuid
from datetime import UTC, datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

try:
    from app.schemas.narrative import NarrativeInsightsResponse
    from app.schemas.results import AnalysisResultsResponse
except ImportError:
    from backend.app.schemas.narrative import NarrativeInsightsResponse
    from backend.app.schemas.results import AnalysisResultsResponse


def _format_inr(val: float | None) -> str:
    if val is None or val <= 0:
        return "N/A"
    if val >= 100000:
        return f"Rs. {(val / 100000):.2f} LPA"
    return f"Rs. {val:,.0f}"


class PDFReportGenerator:
    """
    Produces executive print-ready PDF reports formatted for University Deans,
    Placement Officers, and NAAC/NIRF accreditation committees.
    """

    @classmethod
    def generate_report(
        cls,
        analysis_id: uuid.UUID,
        results: AnalysisResultsResponse,
        narrative: NarrativeInsightsResponse | None = None,
    ) -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#1e1b4b"),
        )
        subtitle_style = ParagraphStyle(
            "DocSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#475569"),
        )
        section_style = ParagraphStyle(
            "SectionHeader",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#312e81"),
            spaceBefore=12,
            spaceAfter=6,
        )
        body_style = ParagraphStyle(
            "BodyDark",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#1e293b"),
        )
        bullet_style = ParagraphStyle(
            "BulletText",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#334155"),
            leftIndent=12,
        )

        elements = []

        # Header Title
        elements.append(Paragraph("INSTITUTIONAL PLACEMENT INTELLIGENCE REPORT", title_style))
        elements.append(
            Paragraph(
                f"Evaluation: <b>{results.title}</b> | Reference ID: {analysis_id} | Date: {datetime.now(UTC).strftime('%d %B %Y')}",
                subtitle_style,
            )
        )
        elements.append(
            Paragraph(
                "Framework Alignment: NAAC Criteria 5.2.1 / NIRF Placement Quality & Audit Metric",
                subtitle_style,
            )
        )
        elements.append(Spacer(1, 8))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#4338ca"), spaceAfter=12))

        # Section 1: Executive KPI Overview
        elements.append(Paragraph("1. Executive Summary & Ground-Truth KPIs", section_style))
        kpis = results.kpis
        kpi_data = [
            [
                "Total Registered",
                str(kpis.total_students),
                "Placed Candidates",
                f"{kpis.placed_students} ({kpis.placement_percentage}%)",
            ],
            [
                "Unplaced Pool",
                str(kpis.unplaced_students),
                "Eligibility Verified",
                f"{kpis.eligible_students} (Determinable)" if kpis.eligibility_determinable else "Not Provided",
            ],
            [
                "Average CTC",
                _format_inr(kpis.average_package),
                "Median CTC",
                _format_inr(kpis.median_package),
            ],
            [
                "Highest Package",
                _format_inr(kpis.highest_package),
                "Minimum Package",
                _format_inr(kpis.lowest_package),
            ],
        ]

        kpi_table = Table(kpi_data, colWidths=[120, 145, 120, 145])
        kpi_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0f172a")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ]
            )
        )
        elements.append(kpi_table)
        elements.append(Spacer(1, 10))

        # Narrative Synthesis if present
        if narrative:
            elements.append(Paragraph("Executive Narrative Synthesis (Qualitative AI Assessment)", section_style))
            elements.append(Paragraph(narrative.executive_summary, body_style))
            elements.append(Spacer(1, 6))

            if narrative.institutional_strengths:
                elements.append(Paragraph("<b>Key Institutional Strengths:</b>", body_style))
                for s in narrative.institutional_strengths[:3]:
                    elements.append(Paragraph(f"• {s}", bullet_style))
                elements.append(Spacer(1, 4))

            if narrative.vulnerability_areas:
                elements.append(Paragraph("<b>Vulnerability & Risk Areas:</b>", body_style))
                for v in narrative.vulnerability_areas[:2]:
                    elements.append(Paragraph(f"• {v}", bullet_style))
                elements.append(Spacer(1, 4))

            if narrative.strategic_recommendations:
                elements.append(Paragraph("<b>Strategic TPO Recommendations:</b>", body_style))
                for r in narrative.strategic_recommendations[:3]:
                    elements.append(Paragraph(f"• {r}", bullet_style))
                elements.append(Spacer(1, 8))

        # Section 2: Department-wise Placement Performance
        elements.append(Paragraph("2. Academic Department Breakdown", section_style))
        dept_rows = [["Department", "Registered", "Placed", "Placement %", "Average CTC", "Top Recruiter"]]
        for d in results.departments:
            top_rec = d.top_recruiters[0].company_name if d.top_recruiters else "None"
            dept_rows.append(
                [
                    d.department,
                    str(d.total_students),
                    str(d.placed_students),
                    f"{d.placement_percentage}%",
                    _format_inr(d.average_package),
                    top_rec,
                ]
            )

        dept_table = Table(dept_rows, colWidths=[120, 65, 65, 75, 95, 110])
        dept_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312e81")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        elements.append(dept_table)
        elements.append(Spacer(1, 10))

        # Section 3: Leading Recruiter Leaderboard
        elements.append(Paragraph("3. Top Recruiting Partners", section_style))
        rec_rows = [["Company Name", "Offers Count", "Batch Contribution", "Average Package", "Highest Offer"]]
        for r in results.recruiters[:8]:
            rec_rows.append(
                [
                    r.company_name,
                    str(r.hires_count),
                    f"{r.placement_contribution_pct}%",
                    _format_inr(r.average_package),
                    _format_inr(r.highest_package),
                ]
            )

        rec_table = Table(rec_rows, colWidths=[160, 75, 100, 100, 95])
        rec_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e1b4b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        elements.append(rec_table)
        elements.append(Spacer(1, 10))

        # Section 4: Data Governance & Integrity Disclosure
        elements.append(Paragraph("4. Data Governance & Accreditation Audit Guarantee", section_style))
        disclosure_text = (
            "This report is generated strictly using deterministic mathematical routines in compliance with "
            "PRD Section 43 Ground Truth arithmetic. No student personal identifiers (PII) were transmitted "
            "to public AI providers. All calculations are 100% reproducible from the raw spreadsheet upload."
        )
        elements.append(Paragraph(disclosure_text, body_style))

        doc.build(elements)
        buffer.seek(0)
        return buffer


class ExcelExportGenerator:
    """
    Produces clean, standardized multi-sheet Excel workbooks containing
    executive summaries, department analytics, recruiter leaderboards,
    clean normalized candidate records, and data quality logs.
    """

    @classmethod
    def generate_workbook(
        cls,
        analysis_id: uuid.UUID,
        results: AnalysisResultsResponse,
        raw_records: list[dict],
    ) -> io.BytesIO:
        wb = Workbook()

        # Styles
        header_fill = PatternFill(start_color="312E81", end_color="312E81", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        title_font = Font(name="Calibri", size=14, bold=True, color="1E1B4B")
        bold_font = Font(name="Calibri", size=10, bold=True)
        regular_font = Font(name="Calibri", size=10)
        thin_border = Border(
            left=Side(style="thin", color="CBD5E1"),
            right=Side(style="thin", color="CBD5E1"),
            top=Side(style="thin", color="CBD5E1"),
            bottom=Side(style="thin", color="CBD5E1"),
        )

        # -------------------------------------------------------------
        # Sheet 1: Executive Overview
        # -------------------------------------------------------------
        ws_kpi = wb.active
        ws_kpi.title = "Executive Overview"
        ws_kpi.views.sheetView[0].showGridLines = True

        ws_kpi.cell(row=1, column=1, value="INSTITUTIONAL PLACEMENT AUDIT OVERVIEW").font = title_font
        ws_kpi.cell(row=2, column=1, value=f"Analysis Reference ID: {analysis_id}").font = regular_font
        ws_kpi.cell(row=3, column=1, value=f"Export Date: {datetime.now(UTC).strftime('%d %B %Y')}").font = regular_font

        kpis = results.kpis
        kpi_metrics = [
            ("Total Registered Students", kpis.total_students),
            ("Placed Candidates Count", kpis.placed_students),
            ("Unplaced Candidates Count", kpis.unplaced_students),
            ("Institutional Placement Rate (%)", f"{kpis.placement_percentage}%"),
            ("Average Package (INR)", _format_inr(kpis.average_package)),
            ("Median Package (INR)", _format_inr(kpis.median_package)),
            ("Highest Offer (INR)", _format_inr(kpis.highest_package)),
            ("Lowest Offer (INR)", _format_inr(kpis.lowest_package)),
            ("Eligibility Status", "Determinable" if kpis.eligibility_determinable else "Not Provided in Source"),
        ]

        ws_kpi.cell(row=5, column=1, value="Metric Description").font = header_font
        ws_kpi.cell(row=5, column=1).fill = header_fill
        ws_kpi.cell(row=5, column=2, value="Ground-Truth Value").font = header_font
        ws_kpi.cell(row=5, column=2).fill = header_fill

        for idx, (label, val) in enumerate(kpi_metrics, start=6):
            c1 = ws_kpi.cell(row=idx, column=1, value=label)
            c2 = ws_kpi.cell(row=idx, column=2, value=str(val))
            c1.font = bold_font
            c2.font = regular_font
            c1.border = thin_border
            c2.border = thin_border

        # -------------------------------------------------------------
        # Sheet 2: Department Breakdown
        # -------------------------------------------------------------
        ws_dept = wb.create_sheet(title="Department Analytics")
        ws_dept.views.sheetView[0].showGridLines = True
        dept_headers = [
            "Department",
            "Total Students",
            "Placed",
            "Unplaced",
            "Placement %",
            "Average CTC",
            "Median CTC",
            "Highest Offer",
            "Top Recruiter",
        ]
        for col_idx, h in enumerate(dept_headers, start=1):
            cell = ws_dept.cell(row=1, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")

        for r_idx, d in enumerate(results.departments, start=2):
            top_rec = d.top_recruiters[0].company_name if d.top_recruiters else "None"
            row_data = [
                d.department,
                d.total_students,
                d.placed_students,
                d.unplaced_students,
                f"{d.placement_percentage}%",
                _format_inr(d.average_package),
                _format_inr(d.median_package),
                _format_inr(d.highest_package),
                top_rec,
            ]
            for col_idx, val in enumerate(row_data, start=1):
                cell = ws_dept.cell(row=r_idx, column=col_idx, value=val)
                cell.font = regular_font
                cell.border = thin_border

        # -------------------------------------------------------------
        # Sheet 3: Recruiter Leaderboard
        # -------------------------------------------------------------
        ws_rec = wb.create_sheet(title="Recruiter Leaderboard")
        ws_rec.views.sheetView[0].showGridLines = True
        rec_headers = [
            "Company Name",
            "Offers Count",
            "Batch Share (%)",
            "Average CTC",
            "Highest CTC",
            "Departments Hired From",
        ]
        for col_idx, h in enumerate(rec_headers, start=1):
            cell = ws_rec.cell(row=1, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")

        for r_idx, r in enumerate(results.recruiters, start=2):
            row_data = [
                r.company_name,
                r.hires_count,
                f"{r.placement_contribution_pct}%",
                _format_inr(r.average_package),
                _format_inr(r.highest_package),
                ", ".join(r.departments_hired_from),
            ]
            for col_idx, val in enumerate(row_data, start=1):
                cell = ws_rec.cell(row=r_idx, column=col_idx, value=val)
                cell.font = regular_font
                cell.border = thin_border

        # -------------------------------------------------------------
        # Sheet 4: Clean Normalized Candidate Records
        # -------------------------------------------------------------
        ws_records = wb.create_sheet(title="Clean Student Records")
        ws_records.views.sheetView[0].showGridLines = True
        rec_headers = [
            "Row Index",
            "Student ID",
            "Student Name",
            "Department",
            "Placement Status",
            "Company Name",
            "Package (INR)",
            "Normalized Job Role",
        ]
        for col_idx, h in enumerate(rec_headers, start=1):
            cell = ws_records.cell(row=1, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")

        for r_idx, r in enumerate(raw_records, start=2):
            pkg = r.get("package_value") if r.get("package_value") is not None else r.get("package_amount")
            row_data = [
                r_idx - 1,
                r.get("student_identifier") or r.get("student_id") or "N/A",
                r.get("student_name") or "N/A",
                r.get("department") or "N/A",
                r.get("placement_status") or "N/A",
                r.get("company_name") or "N/A",
                _format_inr(pkg) if pkg else "N/A",
                r.get("job_role") or "N/A",
            ]
            for col_idx, val in enumerate(row_data, start=1):
                cell = ws_records.cell(row=r_idx, column=col_idx, value=val)
                cell.font = regular_font
                cell.border = thin_border

        # -------------------------------------------------------------
        # Sheet 5: Data Quality & Audit Log
        # -------------------------------------------------------------
        ws_audit = wb.create_sheet(title="Data Quality & Audit Log")
        ws_audit.views.sheetView[0].showGridLines = True
        audit_headers = ["Anomaly ID", "Category", "Description", "Student Reference"]
        for col_idx, h in enumerate(audit_headers, start=1):
            cell = ws_audit.cell(row=1, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill

        if not results.anomalies:
            row_data = [
                "VERIFIED_OK",
                "Data Integrity Verified",
                "Zero data discrepancies or severe mathematical anomalies identified in dataset.",
                "All Records",
            ]
            for col_idx, val in enumerate(row_data, start=1):
                cell = ws_audit.cell(row=2, column=col_idx, value=val)
                cell.font = regular_font
                cell.border = thin_border
        else:
            for r_idx, a in enumerate(results.anomalies, start=2):
                row_data = [a.id, a.category, a.description, a.student_reference or "N/A"]
                for col_idx, val in enumerate(row_data, start=1):
                    cell = ws_audit.cell(row=r_idx, column=col_idx, value=val)
                    cell.font = regular_font
                    cell.border = thin_border

        # Auto-adjust column widths across all sheets
        for sheet in wb.worksheets:
            for col in sheet.columns:
                max_len = 0
                col_letter = get_column_letter(col[0].column)
                for cell in col:
                    if cell.value:
                        max_len = max(max_len, len(str(cell.value)))
                sheet.column_dimensions[col_letter].width = max(max_len + 3, 12)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer
