import statistics
import uuid
from collections import Counter, defaultdict
from typing import Any

try:
    from app.schemas.results import (
        AnalysisResultsResponse,
        AnomalyItem,
        DepartmentMetric,
        MissingDataField,
        OverviewKPIs,
        PeriodTrendItem,
        RecruiterMetric,
        TopRecruiterItem,
        TopStudentItem,
        TrendAnalysisResult,
    )
    from app.services.normalizer import ValueNormalizer
except ImportError:
    from app.schemas.results import (
        AnalysisResultsResponse,
        AnomalyItem,
        DepartmentMetric,
        MissingDataField,
        OverviewKPIs,
        PeriodTrendItem,
        RecruiterMetric,
        TopRecruiterItem,
        TopStudentItem,
        TrendAnalysisResult,
    )
    from app.services.normalizer import ValueNormalizer


class PlacementAnalyzer:
    """
    Deterministic placement calculation engine.
    Computes 100% factual mathematical metrics adhering to PRD Sections 12-18, 43, 51.
    AI is NEVER the source of truth for numerical calculations.
    """

    @staticmethod
    def _extract_valid_packages(records: list[dict[str, Any]]) -> list[float]:
        """Extracts valid numeric packages from placed students only."""
        packages = []
        for r in records:
            if r.get("placement_status") == "PLACED":
                pkg = r.get("package_value")
                if pkg is None:
                    pkg = r.get("package_amount") or r.get("package") or r.get("ctc") or r.get("salary")
                if pkg is not None:
                    if isinstance(pkg, (int, float)) and pkg > 0:
                        packages.append(float(pkg))
                    elif isinstance(pkg, str) and pkg.strip():
                        val, _ = ValueNormalizer.normalize_package(pkg)
                        if val is not None and val > 0:
                            packages.append(float(val))
        return packages

    @classmethod
    def compute_overview_kpis(cls, records: list[dict[str, Any]]) -> OverviewKPIs:
        total_students = len(records)
        if total_students == 0:
            return OverviewKPIs(
                total_students=0,
                eligible_students=0,
                eligibility_determinable=False,
                eligibility_note="Dataset contains zero records.",
                placed_students=0,
                unplaced_students=0,
                placement_percentage=0.0,
                placed_with_package_count=0,
            )

        # Check for explicit eligibility information (PRD Section 12 & 51)
        has_explicit_eligibility = any("is_eligible" in r or "eligible" in r for r in records)
        if has_explicit_eligibility:
            eligible_students = sum(
                1
                for r in records
                if r.get("is_eligible") is True
                or str(r.get("eligible", "")).lower() in ("yes", "true", "1", "eligible")
            )
            eligibility_determinable = True
            eligibility_note = "Derived from explicit eligibility column in uploaded dataset."
        else:
            # PRD Section 12 & 51: Do not invent eligibility rule. Report all candidates as denominator with clear note.
            eligible_students = total_students
            eligibility_determinable = False
            eligibility_note = (
                "Eligibility criteria not explicitly provided in spreadsheet. Total candidate records used as base."
            )

        placed_students = sum(1 for r in records if r.get("placement_status") == "PLACED")
        unplaced_students = total_students - placed_students

        denominator = eligible_students if eligible_students > 0 else total_students
        placement_percentage = round((placed_students / denominator) * 100.0, 2)

        # Package statistics (PRD Section 13: strictly distinguish placed from placed with package)
        valid_packages = cls._extract_valid_packages(records)
        placed_with_package_count = len(valid_packages)

        if valid_packages:
            avg_pkg = round(statistics.mean(valid_packages), 2)
            med_pkg = round(statistics.median(valid_packages), 2)
            highest_pkg = round(max(valid_packages), 2)
            lowest_pkg = round(min(valid_packages), 2)
        else:
            avg_pkg = None
            med_pkg = None
            highest_pkg = None
            lowest_pkg = None

        return OverviewKPIs(
            total_students=total_students,
            eligible_students=eligible_students,
            eligibility_determinable=eligibility_determinable,
            eligibility_note=eligibility_note,
            placed_students=placed_students,
            unplaced_students=unplaced_students,
            placement_percentage=placement_percentage,
            placed_with_package_count=placed_with_package_count,
            average_package=avg_pkg,
            median_package=med_pkg,
            highest_package=highest_pkg,
            lowest_package=lowest_pkg,
        )

    @classmethod
    def compute_department_metrics(cls, records: list[dict[str, Any]]) -> list[DepartmentMetric]:
        """Calculates factual comparative statistics per department / programme."""
        dept_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in records:
            dept_name = (r.get("department") or "Unspecified").strip()
            dept_groups[dept_name].append(r)

        department_metrics = []
        for dept_name, dept_records in sorted(dept_groups.items(), key=lambda x: len(x[1]), reverse=True):
            total = len(dept_records)
            placed = sum(1 for r in dept_records if r.get("placement_status") == "PLACED")
            unplaced = total - placed
            pct = round((placed / total) * 100.0, 2) if total > 0 else 0.0

            valid_packages = cls._extract_valid_packages(dept_records)
            placed_with_pkg = len(valid_packages)

            avg_pkg = round(statistics.mean(valid_packages), 2) if valid_packages else None
            med_pkg = round(statistics.median(valid_packages), 2) if valid_packages else None
            max_pkg = round(max(valid_packages), 2) if valid_packages else None
            min_pkg = round(min(valid_packages), 2) if valid_packages else None

            # Top 3 recruiters in this department
            recruiter_counts = Counter(
                r.get("company_name")
                for r in dept_records
                if r.get("placement_status") == "PLACED" and r.get("company_name")
            )
            top_recruiters = [
                TopRecruiterItem(company_name=c, hires_count=cnt) for c, cnt in recruiter_counts.most_common(3)
            ]

            department_metrics.append(
                DepartmentMetric(
                    department=dept_name,
                    total_students=total,
                    placed_students=placed,
                    unplaced_students=unplaced,
                    placement_percentage=pct,
                    placed_with_package_count=placed_with_pkg,
                    average_package=avg_pkg,
                    median_package=med_pkg,
                    highest_package=max_pkg,
                    lowest_package=min_pkg,
                    top_recruiters=top_recruiters,
                )
            )

        return department_metrics

    @classmethod
    def compute_recruiter_metrics(cls, records: list[dict[str, Any]]) -> list[RecruiterMetric]:
        """Calculates factual statistics and placement contribution per hiring recruiter."""
        total_placed = sum(1 for r in records if r.get("placement_status") == "PLACED")
        recruiter_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)

        for r in records:
            if r.get("placement_status") == "PLACED" and r.get("company_name"):
                recruiter_groups[r["company_name"].strip()].append(r)

        recruiter_metrics = []
        for company_name, hires in sorted(recruiter_groups.items(), key=lambda x: len(x[1]), reverse=True):
            hires_count = len(hires)
            contrib_pct = round((hires_count / total_placed * 100.0), 2) if total_placed > 0 else 0.0

            valid_packages = cls._extract_valid_packages(hires)
            avg_pkg = round(statistics.mean(valid_packages), 2) if valid_packages else None
            max_pkg = round(max(valid_packages), 2) if valid_packages else None

            departments = sorted({h.get("department") for h in hires if h.get("department")})

            recruiter_metrics.append(
                RecruiterMetric(
                    company_name=company_name,
                    hires_count=hires_count,
                    placement_contribution_pct=contrib_pct,
                    average_package=avg_pkg,
                    highest_package=max_pkg,
                    departments_hired_from=departments,
                )
            )

        return recruiter_metrics

    @classmethod
    def compute_top_students(cls, records: list[dict[str, Any]], limit: int = 10) -> list[TopStudentItem]:
        """Returns placed students with valid packages, ranked highest first."""
        ranked: list[tuple[float, dict[str, Any]]] = []
        for record in records:
            if record.get("placement_status") != "PLACED":
                continue
            package_values = cls._extract_valid_packages([record])
            if package_values:
                ranked.append((package_values[0], record))

        ranked.sort(
            key=lambda item: (
                -item[0],
                str(item[1].get("student_name") or item[1].get("student_identifier") or "").lower(),
            )
        )
        return [
            TopStudentItem(
                student_name=record.get("student_name"),
                student_identifier=record.get("student_identifier"),
                department=record.get("department"),
                company_name=record.get("company_name"),
                package_value=package,
            )
            for package, record in ranked[:limit]
        ]

    @classmethod
    def compute_trend_analysis(cls, records: list[dict[str, Any]]) -> TrendAnalysisResult:
        """
        Calculates multi-period progression when period information is present.
        PRD Section 16 & 51: Do not force trend analysis if insufficient period data.
        """
        period_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)

        for r in records:
            period = r.get("placement_period")
            if period and str(period).strip():
                period_groups[str(period).strip()].append(r)

        # Require at least 2 distinct periods for trend analysis
        if len(period_groups) < 2:
            return TrendAnalysisResult(
                is_available=False,
                reason="Metric unavailable: Multi-year period data was not provided in this dataset.",
                periods=[],
            )

        period_items = []
        for period_key in sorted(period_groups.keys()):
            p_records = period_groups[period_key]
            total = len(p_records)
            placed = sum(1 for r in p_records if r.get("placement_status") == "PLACED")
            pct = round((placed / total * 100.0), 2) if total > 0 else 0.0

            valid_packages = cls._extract_valid_packages(p_records)
            avg_pkg = round(statistics.mean(valid_packages), 2) if valid_packages else None
            max_pkg = round(max(valid_packages), 2) if valid_packages else None

            period_items.append(
                PeriodTrendItem(
                    period=period_key,
                    total_students=total,
                    placed_students=placed,
                    placement_percentage=pct,
                    average_package=avg_pkg,
                    highest_package=max_pkg,
                )
            )

        return TrendAnalysisResult(
            is_available=True,
            reason=None,
            periods=period_items,
        )

    @classmethod
    def compute_missing_data_summary(cls, records: list[dict[str, Any]]) -> list[MissingDataField]:
        """Provides missing data metrics matching PRD Section 18."""
        fields = [
            ("Department", "department"),
            ("Package / CTC", "package_value"),
            ("Company", "company_name"),
            ("Placement Status", "placement_status"),
            ("Student Identifier", "student_identifier"),
        ]
        total = len(records)
        summary = []
        for label, key in fields:
            missing = sum(1 for r in records if r.get(key) is None or str(r.get(key)).strip() == "")
            present = total - missing
            cov_pct = round((present / total * 100.0), 1) if total > 0 else 0.0
            summary.append(
                MissingDataField(
                    field=label,
                    missing_count=missing,
                    present_count=present,
                    coverage_percentage=cov_pct,
                )
            )
        return summary

    @classmethod
    def compute_anomalies(cls, records: list[dict[str, Any]]) -> list[AnomalyItem]:
        """Extracts explainable anomalies per PRD Section 17."""
        anomalies: list[AnomalyItem] = []

        # 1. Missing company for placed students
        for r in records:
            if r.get("placement_status") == "PLACED" and not r.get("company_name"):
                ref = r.get("student_identifier") or r.get("student_name") or "Unknown"
                anomalies.append(
                    AnomalyItem(
                        id=str(uuid.uuid4())[:8],
                        category="Missing Recruiter",
                        description="Student is marked as PLACED but has no company or recruiter assigned.",
                        student_reference=ref,
                        affected_value="Company Name = None",
                    )
                )

        # 2. Unplaced student with an offer
        for r in records:
            if r.get("placement_status") == "UNPLACED" and (r.get("company_name") or r.get("package_value")):
                ref = r.get("student_identifier") or r.get("student_name") or "Unknown"
                anomalies.append(
                    AnomalyItem(
                        id=str(uuid.uuid4())[:8],
                        category="Conflicting Status",
                        description="Student is marked UNPLACED but has a recruiter offer or package listed.",
                        student_reference=ref,
                        affected_value=f"Company: {r.get('company_name')}, Package: {r.get('package_value')}",
                    )
                )

        # 3. Extreme CTC Outliers (> 3 standard deviations or > 1.5 Crores)
        valid_packages = cls._extract_valid_packages(records)
        if len(valid_packages) >= 5:
            mean_pkg = statistics.mean(valid_packages)
            std_pkg = statistics.stdev(valid_packages)
            threshold = mean_pkg + (3 * std_pkg)

            for r in records:
                pkg = r.get("package_value")
                if pkg and isinstance(pkg, (int, float)) and (pkg > threshold or pkg > 15000000.0):
                    ref = r.get("student_identifier") or r.get("student_name") or "Unknown"
                    anomalies.append(
                        AnomalyItem(
                            id=str(uuid.uuid4())[:8],
                            category="Statistical Package Outlier",
                            description=f"Package of ₹{pkg:,.0f} significantly exceeds institutional average (₹{mean_pkg:,.0f}).",
                            student_reference=ref,
                            affected_value=f"₹{pkg:,.0f}",
                        )
                    )

        return anomalies

    @classmethod
    def analyze_dataset(
        cls, analysis_id: uuid.UUID, title: str, status: str, records: list[dict[str, Any]]
    ) -> AnalysisResultsResponse:
        """Executes full deterministic analytical computation pipeline."""
        kpis = cls.compute_overview_kpis(records)
        departments = cls.compute_department_metrics(records)
        recruiters = cls.compute_recruiter_metrics(records)
        trends = cls.compute_trend_analysis(records)
        missing_data = cls.compute_missing_data_summary(records)
        anomalies = cls.compute_anomalies(records)

        return AnalysisResultsResponse(
            analysis_id=analysis_id,
            title=title,
            status=status,
            kpis=kpis,
            departments=departments,
            recruiters=recruiters,
            trend_analysis=trends,
            missing_data_summary=missing_data,
            anomalies=anomalies,
        )
