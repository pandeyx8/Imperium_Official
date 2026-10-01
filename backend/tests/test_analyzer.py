from app.services.analyzer import PlacementAnalyzer


def test_section_43_deterministic_calculation_ground_truth():
    """
    Mandatory PRD Section 43 Ground Truth Test:
    Eligible = 100
    Placed = 80
    Placement % = 80%
    Packages: 4, 6, 8, 10 LPA (400000, 600000, 800000, 1000000)
    Average = 7 LPA (700000.0)
    Median = 7 LPA (700000.0)
    Highest = 10 LPA (1000000.0)
    Lowest = 4 LPA (400000.0)
    """
    records = []

    # 80 placed students
    for i in range(80):
        # 20 students at 4LPA, 20 at 6LPA, 20 at 8LPA, 20 at 10LPA
        pkg = [400000.0, 600000.0, 800000.0, 1000000.0][i % 4]
        records.append(
            {
                "student_identifier": f"S{i + 1:03d}",
                "student_name": f"Student {i + 1}",
                "placement_status": "PLACED",
                "package_value": pkg,
                "department": "CSE" if i < 40 else "ECE",
                "company_name": "Tech Corp",
            }
        )

    # 20 unplaced students
    for i in range(80, 100):
        records.append(
            {
                "student_identifier": f"S{i + 1:03d}",
                "student_name": f"Student {i + 1}",
                "placement_status": "UNPLACED",
                "package_value": None,
                "department": "CSE" if i < 90 else "ECE",
                "company_name": None,
            }
        )

    kpis = PlacementAnalyzer.compute_overview_kpis(records)

    assert kpis.total_students == 100
    assert kpis.eligible_students == 100
    assert kpis.placed_students == 80
    assert kpis.unplaced_students == 20
    assert kpis.placement_percentage == 80.0
    assert kpis.placed_with_package_count == 80
    assert kpis.average_package == 700000.0
    assert kpis.median_package == 700000.0
    assert kpis.highest_package == 1000000.0
    assert kpis.lowest_package == 400000.0


def test_department_metrics_calculation():
    records = [
        {"department": "CSE", "placement_status": "PLACED", "package_value": 1200000.0, "company_name": "Google"},
        {"department": "CSE", "placement_status": "PLACED", "package_value": 800000.0, "company_name": "Microsoft"},
        {"department": "CSE", "placement_status": "UNPLACED", "package_value": None, "company_name": None},
        {"department": "ECE", "placement_status": "PLACED", "package_value": 600000.0, "company_name": "Qualcomm"},
    ]

    dept_metrics = PlacementAnalyzer.compute_department_metrics(records)
    dept_dict = {d.department: d for d in dept_metrics}

    assert "CSE" in dept_dict
    assert dept_dict["CSE"].total_students == 3
    assert dept_dict["CSE"].placed_students == 2
    assert dept_dict["CSE"].placement_percentage == 66.67
    assert dept_dict["CSE"].average_package == 1000000.0
    assert dept_dict["CSE"].highest_package == 1200000.0
    assert dept_dict["CSE"].lowest_package == 800000.0
    assert len(dept_dict["CSE"].top_recruiters) == 2

    assert "ECE" in dept_dict
    assert dept_dict["ECE"].total_students == 1
    assert dept_dict["ECE"].placed_students == 1
    assert dept_dict["ECE"].placement_percentage == 100.0


def test_recruiter_metrics_calculation():
    records = [
        {"company_name": "Google", "placement_status": "PLACED", "package_value": 2000000.0, "department": "CSE"},
        {"company_name": "Google", "placement_status": "PLACED", "package_value": 1800000.0, "department": "ECE"},
        {"company_name": "TCS", "placement_status": "PLACED", "package_value": 450000.0, "department": "CSE"},
        {"company_name": None, "placement_status": "UNPLACED", "package_value": None, "department": "MECH"},
    ]

    recruiters = PlacementAnalyzer.compute_recruiter_metrics(records)
    rec_dict = {r.company_name: r for r in recruiters}

    assert "Google" in rec_dict
    assert rec_dict["Google"].hires_count == 2
    # 2 out of 3 total placed = 66.67%
    assert rec_dict["Google"].placement_contribution_pct == 66.67
    assert rec_dict["Google"].average_package == 1900000.0
    assert rec_dict["Google"].highest_package == 2000000.0
    assert sorted(rec_dict["Google"].departments_hired_from) == ["CSE", "ECE"]


def test_multi_period_trend_analysis():
    # Dataset with 3 periods
    records_with_periods = [
        {"placement_period": "2022", "placement_status": "PLACED", "package_value": 600000.0},
        {"placement_period": "2022", "placement_status": "UNPLACED", "package_value": None},
        {"placement_period": "2023", "placement_status": "PLACED", "package_value": 800000.0},
        {"placement_period": "2024", "placement_status": "PLACED", "package_value": 1000000.0},
    ]

    trend = PlacementAnalyzer.compute_trend_analysis(records_with_periods)
    assert trend.is_available is True
    assert len(trend.periods) == 3
    assert trend.periods[0].period == "2022"
    assert trend.periods[0].placement_percentage == 50.0

    # Dataset without periods (PRD Section 16 & 51 rule: report unavailable)
    records_single = [
        {"placement_status": "PLACED", "package_value": 600000.0},
        {"placement_status": "UNPLACED", "package_value": None},
    ]
    trend_single = PlacementAnalyzer.compute_trend_analysis(records_single)
    assert trend_single.is_available is False
    assert "Metric unavailable" in trend_single.reason
