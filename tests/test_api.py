import io
import pytest
import pandas as pd
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_upload_and_dashboard_flow():
    # Create sample CSV in memory
    df = pd.DataFrame({
        "Product": ["Widget A", "Widget B", "Widget C", None],
        "Revenue": [100.0, 200.0, None, 400.0],
        "Region": ["North", "South", "East", "West"]
    })
    csv_bytes = df.to_csv(index=False).encode("utf-8")

    # 1. POST /upload
    files = {"file": ("test_data.csv", io.BytesIO(csv_bytes), "text/csv")}
    upload_res = client.post("/upload", files=files)
    assert upload_res.status_code == 200
    res_json = upload_res.json()
    assert "sheet_id" in res_json
    sheet_id = res_json["sheet_id"]

    # 2. GET /status/{sheet_id}
    status_res = client.get(f"/status/{sheet_id}")
    assert status_res.status_code == 200
    assert status_res.json()["sheet_id"] == sheet_id

    # 3. GET /dashboard/{sheet_id}
    dash_res = client.get(f"/dashboard/{sheet_id}")
    assert dash_res.status_code == 200
    dash_json = dash_res.json()
    assert "sheet" in dash_json
    assert "cleaning_report" in dash_json

    # 4. POST /chat/{sheet_id}
    chat_res = client.post(f"/chat/{sheet_id}", json={"question": "What is the average revenue?"})
    assert chat_res.status_code == 200
    chat_json = chat_res.json()
    assert "generated_code" in chat_json
    assert "result" in chat_json
    assert "answer" in chat_json

    # 5. POST /undo/{log_id}
    undo_res = client.post(f"/undo/dummy_log_123", json={"sheet_id": sheet_id})
    assert undo_res.status_code == 200
    assert undo_res.json()["sheet_id"] == sheet_id
