import os
import tempfile
from pathlib import Path

tempfile.tempdir = str(Path(__file__).resolve().parents[1] / ".test-tmp")
Path(tempfile.tempdir).mkdir(parents=True, exist_ok=True)
_tmp = tempfile.TemporaryDirectory(prefix="traffic-ai-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name.replace(os.sep, '/')}/test.db"
os.environ["SECRET_KEY"] = "tests-use-a-distinct-local-key-only-987654321"
os.environ["DEMO_MODE"] = "true"
os.environ["UPLOAD_DIR"] = f"{_tmp.name}/uploads"

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database import Base, engine
from app.seed import seed_database


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()


@pytest.fixture(autouse=True)
def reset_db(client):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_database()


@pytest.fixture
def token(client):
    response = client.post("/api/auth/login", json={"email":"admin@traffic.ai","password":"TrafficDemo!2026"})
    assert response.status_code == 200
    return response.json()["access_token"]
