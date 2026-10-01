import sys

import httpx

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

with open("tests/data/dataset2_messy.xlsx", "rb") as f:
    files = {"file": ("dataset2_messy.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    data = {"title": "Live Test Messy Multi-Sheet Dataset"}
    r = httpx.post("http://127.0.0.1:8000/api/v1/uploads", files=files, data=data)
    print("Messy Upload Status:", r.status_code)
    upload_data = r.json()
    analysis_id = upload_data["analysis_id"]
    print("Analysis ID:", analysis_id)

    # Query mapping
    mapping_r = httpx.get(f"http://127.0.0.1:8000/api/v1/analyses/{analysis_id}/mapping")
    print("Mapping Status:", mapping_r.status_code)
    mapping_json = mapping_r.json()
    print("Primary Sheet Detected:", mapping_json["sheet_name"])
    print("Header Row Index Detected:", mapping_json["header_row_index"])
    print("Detected Columns:")
    for c in mapping_json["columns"]:
        print(
            f"  - {c['source_name']} -> {c['canonical_field']} (confidence: {c['confidence_score']}, samples: {c['sample_values'][:2]})"
        )
