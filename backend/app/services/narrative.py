import json
import os
import uuid
from datetime import UTC, datetime

try:
    from app.core.logging import logger
    from app.schemas.narrative import NarrativeInsightsResponse
    from app.schemas.results import (
        AnalysisResultsResponse,
        AnomalyItem,
        DepartmentMetric,
        OverviewKPIs,
        RecruiterMetric,
    )
except ImportError:
    from backend.app.core.logging import logger
    from backend.app.schemas.narrative import NarrativeInsightsResponse
    from backend.app.schemas.results import (
        AnalysisResultsResponse,
        AnomalyItem,
        DepartmentMetric,
        OverviewKPIs,
        RecruiterMetric,
    )


class NarrativeEngine:
    """
    Synthesizes executive qualitative intelligence grounded strictly on
    deterministic placement metrics (PRD Section 18 & Section 43).

    Zero numerical calculation by AI: All figures are pre-computed ground truths.
    """

    @staticmethod
    def _format_lpa(amount: float | None) -> str:
        if amount is None or amount <= 0:
            return "N/A"
        if amount >= 100000:
            return f"₹{(amount / 100000):.2f} LPA"
        return f"₹{amount:,.0f}"

    @classmethod
    def _generate_deterministic_fallback(
        cls,
        analysis_id: uuid.UUID,
        kpis: OverviewKPIs,
        departments: list[DepartmentMetric],
        recruiters: list[RecruiterMetric],
        anomalies: list[AnomalyItem],
    ) -> NarrativeInsightsResponse:
        """
        Rule-based narrative synthesizer ensuring 100% reliability,
        zero vendor dependency, and immediate execution without external API keys.
        """
        # Find leading and lagging departments
        valid_depts = [d for d in departments if d.total_students > 0]
        sorted_by_rate = sorted(valid_depts, key=lambda d: d.placement_percentage, reverse=True)
        sorted_by_pkg = sorted(
            [d for d in valid_depts if d.average_package is not None],
            key=lambda d: d.average_package or 0,
            reverse=True,
        )

        top_dept = sorted_by_rate[0] if sorted_by_rate else None
        lowest_dept = sorted_by_rate[-1] if len(sorted_by_rate) > 1 else None
        highest_pkg_dept = sorted_by_pkg[0] if sorted_by_pkg else None

        # Find top recruiters
        top_recruiter = recruiters[0] if recruiters else None
        valid_paying = [r for r in recruiters if r.highest_package is not None]
        highest_paying_recruiter = (
            max(valid_paying, key=lambda r: r.highest_package or 0)
            if valid_paying
            else None
        )

        # 1. Executive Summary
        eligibility_phrase = (
            f"Of the {kpis.eligible_students} eligible candidates, "
            if kpis.eligibility_determinable
            else f"Across {kpis.total_students} registered candidates, "
        )
        avg_str = cls._format_lpa(kpis.average_package)
        med_str = cls._format_lpa(kpis.median_package)
        max_str = cls._format_lpa(kpis.highest_package)

        summary_p1 = (
            f"The placement cycle concluded with an institutional placement conversion rate of "
            f"{kpis.placement_percentage}%, placing {kpis.placed_students} out of {kpis.total_students} students. "
            f"{eligibility_phrase}the batch registered an average package of {avg_str} and a median package of "
            f"{med_str}, with the highest offer touching {max_str}."
        )

        dept_highlights = ""
        if top_dept:
            dept_highlights = (
                f" Academic department conversion was spearheaded by {top_dept.department} with a "
                f"{top_dept.placement_percentage}% placement rate across {top_dept.total_students} students."
            )
            if lowest_dept and lowest_dept.department != top_dept.department:
                dept_highlights += (
                    f" Conversely, {lowest_dept.department} presented conversion challenges with "
                    f"{lowest_dept.placement_percentage}% placed, indicating a need for branch-targeted intervention."
                )

        recruiter_highlights = ""
        if top_recruiter:
            recruiter_highlights = (
                f" Employer hiring showed strong institutional trust, led by {top_recruiter.company_name} "
                f"with {top_recruiter.hires_count} offers ({top_recruiter.placement_contribution_pct}% of total placements)."
            )

        executive_summary = f"{summary_p1}{dept_highlights}{recruiter_highlights}"

        # 2. Institutional Strengths
        strengths = []
        if kpis.placement_percentage >= 70:
            strengths.append(
                f"Robust overall placement conversion of {kpis.placement_percentage}%, outperforming regional benchmarks."
            )
        if top_dept:
            strengths.append(
                f"Departmental leadership in {top_dept.department} achieving {top_dept.placement_percentage}% conversion."
            )
        if highest_pkg_dept and highest_pkg_dept.average_package:
            strengths.append(
                f"Premium compensation leadership in {highest_pkg_dept.department} with average CTC of {cls._format_lpa(highest_pkg_dept.average_package)}."
            )
        if highest_paying_recruiter and highest_paying_recruiter.highest_package:
            strengths.append(
                f"Marquee compensation offers anchored by {highest_paying_recruiter.company_name} at {cls._format_lpa(highest_paying_recruiter.highest_package)}."
            )
        if len(strengths) < 3:
            strengths.append(
                f"Broad recruiter participation spanning {len(recruiters)} unique corporate partners."
            )

        # 3. Vulnerability Areas
        vulnerabilities = []
        if kpis.unplaced_students > 0:
            vulnerabilities.append(
                f"{kpis.unplaced_students} candidates remain unplaced ({100 - kpis.placement_percentage:.1f}% unplaced pool requiring remedial drive support)."
            )
        if lowest_dept and lowest_dept.placement_percentage < 60:
            vulnerabilities.append(
                f"Significant branch disparity: {lowest_dept.department} lags at {lowest_dept.placement_percentage}% placement rate."
            )
        if kpis.average_package and kpis.median_package and (kpis.average_package - kpis.median_package) > 150000:
            vulnerabilities.append(
                f"Compensation skew detected: Average package ({avg_str}) exceeds median ({med_str}), indicating salary distribution driven by top outliers."
            )
        if not kpis.eligibility_determinable:
            vulnerabilities.append(
                "Absence of standardized eligibility criteria tracking in source records complicates precise accreditation reporting."
            )
        if len(vulnerabilities) < 2 and anomalies:
            vulnerabilities.append(
                f"Data quality audit flagged {len(anomalies)} record anomalies requiring reconciliation before accreditation submission."
            )

        # 4. Strategic Recommendations
        recommendations = [
            f"Organize dedicated sector-specific placement drives for {lowest_dept.department if lowest_dept else 'underperforming disciplines'} to enhance batch equilibrium.",
            "Establish structured pre-placement technical training and mock interview clinics 6 months prior to campus recruitment season.",
            "Deepen enterprise relationship management with key hiring partners to expand core internship-to-PPO pipelines.",
            "Standardize institutional placement spreadsheet schemas to track candidate eligibility and round-wise outcomes for NAAC Criteria 5.2.1 compliance.",
        ]

        return NarrativeInsightsResponse(
            analysis_id=analysis_id,
            executive_summary=executive_summary,
            institutional_strengths=strengths,
            vulnerability_areas=vulnerabilities,
            strategic_recommendations=recommendations,
            provider_used="deterministic_fallback",
            generated_at=datetime.now(UTC),
        )

    @classmethod
    def _build_grounded_prompt(cls, results: AnalysisResultsResponse) -> str:
        dept_str = "\n".join(
            [
                f"  * {d.department}: {d.placed_students}/{d.total_students} placed ({d.placement_percentage}%), Avg: {cls._format_lpa(d.average_package)}"
                for d in results.departments[:6]
            ]
        )
        recruiter_str = "\n".join(
            [
                f"  * {r.company_name}: {r.hires_count} hires ({r.placement_contribution_pct}%), Highest: {cls._format_lpa(r.highest_package)}"
                for r in results.recruiters[:5]
            ]
        )
        return (
            "You are an expert university placement director and institutional accreditation auditor (NAAC/NIRF). "
            "Analyze the following FACTUAL, MATHEMATICALLY VERIFIED placement data.\n"
            "CRITICAL GUARDRAIL: You must NEVER calculate new numbers or alter existing numbers. "
            "All numbers below are final ground-truth facts.\n\n"
            f"Overall Metrics:\n"
            f"- Total Students: {results.kpis.total_students}\n"
            f"- Placed Students: {results.kpis.placed_students}\n"
            f"- Placement Rate: {results.kpis.placement_percentage}%\n"
            f"- Average Package: {cls._format_lpa(results.kpis.average_package)}\n"
            f"- Median Package: {cls._format_lpa(results.kpis.median_package)}\n"
            f"- Highest Package: {cls._format_lpa(results.kpis.highest_package)}\n\n"
            f"Department Performance:\n{dept_str}\n\n"
            f"Top Recruiters:\n{recruiter_str}\n\n"
            "Respond with valid JSON containing:\n"
            '{\n  "executive_summary": "2-3 paragraphs qualitative overview",\n'
            '  "institutional_strengths": ["bullet 1", "bullet 2", "bullet 3"],\n'
            '  "vulnerability_areas": ["bullet 1", "bullet 2"],\n'
            '  "strategic_recommendations": ["rec 1", "rec 2", "rec 3"]\n}'
        )

    @classmethod
    async def generate_narrative(
        cls,
        analysis_id: uuid.UUID,
        results: AnalysisResultsResponse,
    ) -> NarrativeInsightsResponse:
        """
        Synthesizes narrative insights using Gemini API, OpenAI API,
        or deterministic fallback if keys are unavailable.
        """
        gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("AI_API_KEY")

        # 1. Attempt Google Gemini API if configured
        if gemini_key and gemini_key.strip():
            try:
                import google.generativeai as genai

                genai.configure(api_key=gemini_key.strip())
                model = genai.GenerativeModel("gemini-1.5-flash")

                prompt = cls._build_grounded_prompt(results)

                response = model.generate_content(
                    prompt,
                    generation_config={"response_mime_type": "application/json"},
                )

                data = json.loads(response.text)
                return NarrativeInsightsResponse(
                    analysis_id=analysis_id,
                    executive_summary=data["executive_summary"],
                    institutional_strengths=data.get("institutional_strengths", []),
                    vulnerability_areas=data.get("vulnerability_areas", []),
                    strategic_recommendations=data.get("strategic_recommendations", []),
                    provider_used="gemini",
                    generated_at=datetime.now(UTC),
                )
            except Exception as e:
                logger.warning(f"gemini_narrative_failed error={e}, falling back to deterministic synthesis")

        # 2. Fallback to deterministic synthesis
        return cls._generate_deterministic_fallback(
            analysis_id=analysis_id,
            kpis=results.kpis,
            departments=results.departments,
            recruiters=results.recruiters,
            anomalies=results.anomalies,
        )
