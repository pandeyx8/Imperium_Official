import sys

import httpx

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "http://127.0.0.1:8000/api/v1"

# 1. Upload Messy Dataset
with open("tests/data/dataset2_messy.xlsx", "rb") as f:
    files = {"file": ("dataset2_messy.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    data = {"title": "Phases 5-6 Live Verification"}
    r = httpx.post(f"{BASE_URL}/uploads", files=files, data=data)
    assert r.status_code == 201, f"Upload failed: {r.text}"
    analysis_id = r.json()["analysis_id"]
    print("✓ Upload successful. Analysis ID:", analysis_id)

# 2. Trigger Column Mapping
r_map = httpx.get(f"{BASE_URL}/analyses/{analysis_id}/mapping")
assert r_map.status_code == 200, f"Mapping failed: {r_map.text}"
print("✓ Mapping successful. Primary Sheet:", r_map.json()["sheet_name"])

# 3. Test Validation API
r_val = httpx.get(f"{BASE_URL}/analyses/{analysis_id}/validation")
assert r_val.status_code == 200, f"Validation failed: {r_val.text}"
val_json = r_val.json()
print("✓ Validation API Response:")
print("  - Total Issues:", val_json["total_issues"])
print("  - Warnings:", val_json["warning_count"])
print("  - Field Coverage:")
for cov in val_json["field_coverage"]:
    print(f"    * {cov['field']}: {cov['coverage_percentage']}% ({cov['present_count']}/{cov['total_records']} present)")

# 4. Test Results Full Payload
r_res = httpx.get(f"{BASE_URL}/analyses/{analysis_id}/results")
assert r_res.status_code == 200, f"Results failed: {r_res.text}"
res_json = r_res.json()
print("\n✓ Deterministic Analysis Results:")
kpis = res_json["kpis"]
print(f"  - Total Students: {kpis['total_students']}")
print(f"  - Placed Students: {kpis['placed_students']} ({kpis['placement_percentage']}%)")
print(f"  - Average Package: ₹{kpis['average_package']:,.2f}")
print(f"  - Median Package: ₹{kpis['median_package']:,.2f}")
print(f"  - Highest Package: ₹{kpis['highest_package']:,.2f}")
print(f"  - Lowest Package: ₹{kpis['lowest_package']:,.2f}")

print("\n✓ Department Breakdown:")
for d in res_json["departments"]:
    avg_str = f"₹{d['average_package']:,.2f}" if d['average_package'] else "N/A"
    print(f"  - {d['department']}: {d['placed_students']}/{d['total_students']} placed ({d['placement_percentage']}%), Avg CTC: {avg_str}")

print("\n✓ Top Recruiters:")
for rec in res_json["recruiters"]:
    avg_str = f"₹{rec['average_package']:,.2f}" if rec['average_package'] else "N/A"
    print(f"  - {rec['company_name']}: {rec['hires_count']} hires ({rec['placement_contribution_pct']}% of placements), Avg CTC: {avg_str}")

print("\n✓ Trend Analysis Status:")
trends = res_json["trend_analysis"]
print(f"  - Available: {trends['is_available']}")
if not trends['is_available']:
    print(f"  - Reason: {trends['reason']}")

print("\n✓ Anomalies Detected:", len(res_json["anomalies"]))
for a in res_json["anomalies"]:
    print(f"  - [{a['category']}] {a['description']} (Ref: {a['student_reference']})")
