import pytest
from sqlalchemy import select

from app.core.database import async_session_maker
from app.models.analysis import (
    Analysis,
    AnalysisFile,
    AnalysisStatus,
    Dataset,
    DatasetColumn,
    DatasetRecord,
    IssueSeverity,
    ValidationIssue,
)


@pytest.mark.asyncio
async def test_database_crud_and_relationships():
    async with async_session_maker() as db:
        # 1. Create Analysis
        analysis = Analysis(
            title="Test University Analysis",
            status=AnalysisStatus.UPLOADED,
        )
        db.add(analysis)
        await db.commit()
        await db.refresh(analysis)

        assert analysis.id is not None
        assert analysis.status == AnalysisStatus.UPLOADED

        # 2. Add AnalysisFile
        analysis_file = AnalysisFile(
            analysis_id=analysis.id,
            original_filename="placement_2024.xlsx",
            file_path="uploads/test_hash.xlsx",
            file_size=20480,
            mime_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            file_hash="dummyhash123",
        )
        db.add(analysis_file)

        # 3. Add Dataset
        dataset = Dataset(
            analysis_id=analysis.id,
            sheet_name="Final Placements",
            is_primary=True,
            row_count=100,
            column_count=8,
            header_row_index=2,
        )
        db.add(dataset)
        await db.flush()

        # 4. Add DatasetColumn
        col = DatasetColumn(
            dataset_id=dataset.id,
            source_name="Annual Package (LPA)",
            normalized_name="annual package",
            canonical_field="package_value",
            confidence_score=0.95,
            is_ambiguous=False,
            sample_values=["8 LPA", "12 LPA"],
        )
        db.add(col)

        # 5. Add DatasetRecord
        record = DatasetRecord(
            dataset_id=dataset.id,
            row_index=0,
            raw_data={"Annual Package (LPA)": "8 LPA", "Name": "Rahul"},
            normalized_data={"package_value": 800000.0, "student_name": "Rahul"},
            is_valid=True,
        )
        db.add(record)

        # 6. Add ValidationIssue
        issue = ValidationIssue(
            analysis_id=analysis.id,
            severity=IssueSeverity.WARNING,
            issue_type="missing_value",
            field_name="department",
            affected_records=5,
            message="5 records are missing department information",
        )
        db.add(issue)
        await db.commit()

        # Query back and verify
        query = select(Analysis).where(Analysis.id == analysis.id)
        fetched = (await db.execute(query)).scalar_one()
        assert fetched.title == "Test University Analysis"

        # Cleanup test analysis
        await db.delete(analysis)
        await db.commit()
