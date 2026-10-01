import sys

import httpx

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

with open("tests/data/dataset3_missing.csv", "rb") as f:
    files = {"file": ("dataset3_missing.csv", f, "text/csv")}
    r = httpx.post("http://127.0.0.1:8000/api/v1/uploads", files=files, data={"title": "Missing Data Test"})
    aid = r.json()["analysis_id"]
    httpx.get(f"http://127.0.0.1:8000/api/v1/analyses/{aid}/mapping")
    v = httpx.get(f"http://127.0.0.1:8000/api/v1/analyses/{aid}/validation").json()
    print("Missing Dataset Validation Issues:", len(v["issues"]))
    for iss in v["issues"]:
        print(f"  [{iss['severity']}] {iss['message']}")
    print("\nCoverage:")
    for c in v["field_coverage"]:
        print(f"  {c['field']}: {c['coverage_percentage']}%")
