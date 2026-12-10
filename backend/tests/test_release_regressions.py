import pytest

from app.config import Settings


def create_user(client, label):
    email = f"{label}@example.com"
    password = "Synthetic-ci-password-123!"
    registered = client.post("/auth/register", json={"email": email, "password": password})
    assert registered.status_code == 201
    response = client.post("/auth/token", data={"username": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_export_is_owner_only_and_preserves_decimal_strings(client):
    owner = create_user(client, "export-owner")
    other = create_user(client, "export-other")
    for headers, amount in ((owner, "125.75"), (other, "9999.99")):
        result = client.post("/transactions", headers=headers, json={
            "amount": amount, "kind": "income", "category": "Salary", "occurred_at": "2026-12-01",
        })
        assert result.status_code == 201
    assert client.post("/budgets", headers=owner, json={
        "category": "Food", "monthly_limit": "250.00", "year": 2026, "month": 12,
    }).status_code == 201
    goal = client.post("/goals", headers=owner, json={
        "name": "Export test", "target_amount": "100.00",
    }).json()
    assert client.post("/goals/" + goal["id"] + "/entries", headers=owner, json={
        "amount": "12.34", "entry_type": "contribution",
    }).status_code == 201
    assert client.get("/account/export").status_code == 401
    response = client.get("/account/export", headers=owner)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    data = response.json()
    assert len(data["transactions"]) == 1
    assert data["transactions"][0]["amount"] == "125.75"
    assert data["budgets"][0]["monthly_limit"] == "250.00"
    assert data["goals"][0]["saved_amount"] == "12.34"
    assert data["goal_entries"][0]["amount"] == "12.34"
    assert "password" not in response.text
    assert "9999.99" not in response.text
    assert "export-other" not in response.text
    second = client.get("/account/export", headers=other).json()
    assert second["goals"] == []
    assert second["goal_entries"] == []
    assert second["budgets"] == []


def test_reporting_boundaries_pagination_and_blank_input(client):
    headers = create_user(client, "reporting-regression")
    for when in ("2026-11-30", "2026-12-01", "2026-12-31", "2027-01-01"):
        result = client.post("/transactions", headers=headers, json={
            "amount": "10.05", "kind": "expense", "category": "Food", "occurred_at": when,
        })
        assert result.status_code == 201
    summary = client.get("/analytics/summary?year=2026&month=12", headers=headers).json()
    assert summary["expenses"] == "20.10"
    assert summary["net_cash_flow"] == "-20.10"
    first = client.get("/transactions?year=2026&month=12&limit=1", headers=headers).json()
    second = client.get(
        "/transactions?year=2026&month=12&limit=1&offset=1", headers=headers,
    ).json()
    assert first[0]["occurred_at"] == "2026-12-31"
    assert second[0]["occurred_at"] == "2026-12-01"
    assert client.post("/transactions", headers=headers, json={
        "amount": "1.00", "kind": "expense", "category": "   ",
    }).status_code == 422
    assert client.post("/goals", headers=headers, json={
        "name": "  ", "target_amount": "1.00",
    }).status_code == 422
    assert client.post("/budgets", headers=headers, json={
        "category": "   ", "monthly_limit": "1.00", "year": 2026, "month": 12,
    }).status_code == 422
    empty = client.post("/goals", headers=headers, json={
        "name": "Zero balance", "target_amount": "100.00",
    }).json()
    assert empty["saved_amount"] == "0.00"


def test_exact_production_origins_and_database_url():
    settings = Settings(
        environment="production",
        database_url="postgresql://user:placeholder@stage.example.invalid/neondb",
        expected_database_host="stage.example.invalid",
        expected_database_name="neondb",
        jwt_secret_key="test-only-secret-value-with-at-least-32-characters",
        allowed_hosts="stage-api.example.invalid",
        cors_origins="https://stage-ui.example.invalid",
    )
    for origin in ("*", "http://outside.example.invalid", "https://example.invalid/path"):
        settings.cors_origins = origin
        with pytest.raises(RuntimeError, match="exact HTTPS"):
            settings.validate_runtime()
    settings.cors_origins = "https://stage-ui.example.invalid"
    settings.database_url += "?host=other.example.invalid"
    with pytest.raises(RuntimeError, match="does not match"):
        settings.validate_runtime()
