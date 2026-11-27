"""Module 1 tests: app boots, health check reaches MySQL, errors are uniform."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["docs"] == "/docs"


def test_health_reports_database_ok():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok", "MySQL not reachable - check backend/.env"


def test_unknown_route_uses_error_format():
    r = client.get("/api/v1/does-not-exist")
    assert r.status_code == 404
    assert r.json() == {"detail": "Not Found", "code": "NOT_FOUND"}


def test_cors_allows_frontend_origin():
    r = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_request_id_header_present():
    r = client.get("/api/v1/health")
    assert "x-request-id" in r.headers
