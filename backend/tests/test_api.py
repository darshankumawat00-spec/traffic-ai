from app.core.config import Settings
from app.core.security import create_access_token


def test_default_cors_origins_include_local_vite_hosts():
    settings = Settings(_env_file=None)
    assert settings.cors_origins == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


def test_demo_login_and_dashboard_are_api_backed(client):
    login = client.post("/api/auth/login",json={"email":"admin@traffic.ai","password":"TrafficDemo!2026"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    dashboard = client.get("/api/dashboard/overview",headers={"Authorization":f"Bearer {token}"})
    assert dashboard.status_code == 200
    assert dashboard.json()["demo"] is True
    assert dashboard.json()["intersections"] == 4


def test_expired_token_is_rejected(client):
    token = create_access_token("admin@traffic.ai","administrator",expires_seconds=-2)
    assert client.get("/api/auth/me",headers={"Authorization":f"Bearer {token}"}).status_code == 401


def test_unauthorized_intersection_create_is_rejected(client):
    response = client.post("/api/intersections",json={"name":"Test Place","city":"Bengaluru","latitude":12.9,"longitude":77.6,"roads":4})
    assert response.status_code == 401


def test_camera_offline_test_does_not_create_fake_stream(client,token):
    response=client.post("/api/cameras/1/test",headers={"Authorization":f"Bearer {token}"})
    assert response.status_code==200
    assert response.json()["status"]=="offline"


def test_invalid_video_format_is_rejected(client,token):
    response=client.post("/api/detection/upload",headers={"Authorization":f"Bearer {token}"},files={"file":("not-a-video.txt",b"sample text"*40,"text/plain")})
    assert response.status_code==415


def test_uploaded_video_reports_missing_model_without_fake_success(client,token):
    header = b"\x00\x00\x00\x18ftypisom" + bytes(220)
    uploaded=client.post("/api/detection/upload",headers={"Authorization":f"Bearer {token}"},files={"file":("sample.mp4",header,"video/mp4")})
    assert uploaded.status_code==202
    jobs=client.get("/api/detection/results",headers={"Authorization":f"Bearer {token}"}).json()
    assert jobs[0]["status"]=="unavailable"
    assert "weights are missing" in jobs[0]["error"]


def test_empty_analytics_history_is_a_valid_empty_result(client,token):
    response=client.get("/api/traffic/history",headers={"Authorization":f"Bearer {token}"})
    assert response.status_code==200
    assert response.json()["items"]==[]
