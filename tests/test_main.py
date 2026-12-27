
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db


# Separate in-memory database for testing
TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


@pytest.fixture(autouse=True)
def setup_test_database():
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    yield

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to ReleaseGuard",
        "status": "running"
    }


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert "timestamp" in data


def test_create_deployment():
    response = client.post(
        "/deployments",
        json={
            "application_name": "ReleaseGuard",
            "version": "1.0.0"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["application_name"] == "ReleaseGuard"
    assert data["version"] == "1.0.0"
    assert data["status"] == "PENDING"
    assert "id" in data


def test_get_all_deployments():
    client.post(
        "/deployments",
        json={
            "application_name": "ReleaseGuard",
            "version": "1.0.0"
        }
    )

    response = client.get("/deployments")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_deployment_by_id():
    create_response = client.post(
        "/deployments",
        json={
            "application_name": "ReleaseGuard",
            "version": "1.0.0"
        }
    )

    deployment_id = create_response.json()["id"]

    response = client.get(f"/deployments/{deployment_id}")

    assert response.status_code == 200
    assert response.json()["id"] == deployment_id


def test_deployment_not_found():
    response = client.get("/deployments/9999")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Deployment record not found"
    }


def test_create_deployment_invalid_data():
    response = client.post(
        "/deployments",
        json={
            "application_name": "",
            "version": "1.0.0"
        }
    )

    assert response.status_code == 422
