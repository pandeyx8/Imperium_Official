from pathlib import Path

import openpyxl
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


def create_clean_dataset():
    """Dataset 1 — Clean standard placement data."""
    data = [
        {
            "Roll No": "CS2001",
            "Student Name": "Aarav Sharma",
            "Department": "CSE",
            "Company Name": "Google",
            "Package": 1800000,
            "Placement Status": "Placed",
        },
        {
            "Roll No": "CS2002",
            "Student Name": "Ananya Verma",
            "Department": "CSE",
            "Company Name": "Microsoft",
            "Package": 1600000,
            "Placement Status": "Placed",
        },
        {
            "Roll No": "EC2001",
            "Student Name": "Rohan Patel",
            "Department": "ECE",
            "Company Name": "Qualcomm",
            "Package": 1400000,
            "Placement Status": "Placed",
        },
        {
            "Roll No": "EC2002",
            "Student Name": "Pooja Reddy",
            "Department": "ECE",
            "Company Name": "TCS",
            "Package": 450000,
            "Placement Status": "Placed",
        },
        {
            "Roll No": "ME2001",
            "Student Name": "Vikas Singh",
            "Department": "MECH",
            "Company Name": "Tata Motors",
            "Package": 650000,
            "Placement Status": "Placed",
        },
        {
            "Roll No": "CS2003",
            "Student Name": "Deepak Kumar",
            "Department": "CSE",
            "Company Name": None,
            "Package": None,
            "Placement Status": "Not Placed",
        },
    ]
    df = pd.DataFrame(data)
    filepath = DATA_DIR / "dataset1_clean.xlsx"
    df.to_excel(filepath, index=False)
    print(f"Created {filepath}")


def create_messy_dataset():
    """
    Dataset 2 — Messy real-world spreadsheet with:
    - Metadata banner in rows 1-2
    - Blank row in row 3
    - Header on row 4
    - Non-standard column headers: 'Candidate Name', 'Enrollment Number', 'Specialization', 'Recruiter', 'Annual Package (LPA)', 'Placed (Y/N)'
    - Packages formatted as '8 LPA', '₹8,00,000', '12.5', '800000'
    - Multi-sheet workbook with 'Summary' sheet and 'Final Placements' sheet
    """
    wb = openpyxl.Workbook()

    # Sheet 1: Summary (non-placement sheet)
    ws_summary = wb.active
    ws_summary.title = "Overview & Guidelines"
    ws_summary.append(["Placement Season Guidelines"])
    ws_summary.append(["Total Registrations", 150])
    ws_summary.append(["Target Placement %", "85%"])

    # Sheet 2: Actual Placements
    ws_placements = wb.create_sheet(title="Final Placements")

    # Row 1-2: College metadata banner
    ws_placements.append(["METROPOLITAN INSTITUTE OF TECHNOLOGY"])
    ws_placements.append(["TRAINING & PLACEMENT CELL - BATCH 2024 RECORD"])
    # Row 3: Blank
    ws_placements.append([])
    # Row 4: Actual Headers
    ws_placements.append(
        [
            "Enrollment Number",
            "Candidate Name",
            "Specialization",
            "Recruiter",
            "Annual Package (LPA)",
            "Placed (Y/N)",
        ]
    )
    # Data rows
    rows = [
        [
            "MIT-2024-001",
            "Rahul Deshmukh",
            "Computer Science",
            "Amazon",
            "24 LPA",
            "Yes",
        ],
        [
            "MIT-2024-002",
            "Sneha Iyer",
            "Electronics & Comm",
            "Texas Instruments",
            "₹14 LPA",
            "Placed",
        ],
        ["MIT-2024-003", "Karthik Nair", "Mechanical", "L&T", "6,50,000", "Selected"],
        [
            "MIT-2024-004",
            "Tanvi Joshi",
            "Information Technology",
            "Infosys",
            "800000",
            "Y",
        ],
        [
            "MIT-2024-005",
            "Arjun Mehta",
            "Computer Science",
            "Google India",
            "18.5",
            "Placed",
        ],
        ["MIT-2024-006", "Priya Nair", "Civil Engineering", None, None, "No"],
    ]
    for r in rows:
        ws_placements.append(r)

    filepath = DATA_DIR / "dataset2_messy.xlsx"
    wb.save(filepath)
    print(f"Created {filepath}")


def create_missing_dataset():
    """Dataset 3 — CSV with missing department, company, and package values."""
    csv_content = """Registration No,Student Name,Dept,Company,CTC,Status
REG001,Amit Roy,CSE,Amazon,1200000,Placed
REG002,Sunita Sen,,TCS,400000,Placed
REG003,Rajesh Paul,ECE,,,Placed
REG004,Manoj Das,MECH,Tata Motors,550000,Placed
REG005,Kavita Saha,,Wipro,450000,Placed
REG006,Suresh Ghosh,CSE,,,Unplaced
"""
    filepath = DATA_DIR / "dataset3_missing.csv"
    filepath.write_text(csv_content, encoding="utf-8")
    print(f"Created {filepath}")


def create_invalid_dataset():
    """Dataset 4 — Invalid file extension & empty file."""
    filepath = DATA_DIR / "dataset4_invalid.txt"
    filepath.write_text("This is an unsupported plain text file, not a spreadsheet.", encoding="utf-8")
    print(f"Created {filepath}")

    empty_path = DATA_DIR / "dataset5_empty.xlsx"
    empty_path.write_bytes(b"")
    print(f"Created {empty_path}")


if __name__ == "__main__":
    create_clean_dataset()
    create_messy_dataset()
    create_missing_dataset()
    create_invalid_dataset()
