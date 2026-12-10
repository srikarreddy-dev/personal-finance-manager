import csv
from io import StringIO

from test_release_regressions import create_user


def test_password_change_revokes_old_sessions(client):
    email = "change-password@example.com"
    old = "Synthetic-ci-password-123!"
    new = "Synthetic-ci-new-password-456!"
    headers = create_user(client, "change-password")
    second = client.post("/auth/token", data={"username": email, "password": old})
    second_headers = {"Authorization": "Bearer " + second.json()["access_token"]}
    assert client.post("/auth/password", json={
        "current_password": old, "new_password": new,
    }).status_code == 401
    assert client.post("/auth/password", headers=headers, json={
        "current_password": "wrong", "new_password": new,
    }).status_code == 400
    assert client.post("/auth/password", headers=headers, json={
        "current_password": old, "new_password": old,
    }).status_code == 400
    assert client.post("/auth/password", headers=headers, json={
        "current_password": old, "new_password": new,
    }).status_code == 204
    for previous in (headers, second_headers):
        assert client.get("/auth/me", headers=previous).status_code == 401
    assert client.post("/auth/token", data={"username": email, "password": old}).status_code == 401
    assert client.post("/auth/token", data={"username": email, "password": new}).status_code == 200


def test_request_body_limit(client):
    response = client.post("/auth/register", content=b"x" * 65537,
                           headers={"Content-Type": "application/json"})
    assert response.status_code == 413
    assert response.headers["cache-control"] == "no-store"


def test_report_and_csv_are_owner_scoped_and_safe(client):
    owner = create_user(client, "report-owner")
    other = create_user(client, "report-other")
    for headers, kind, category, amount, day in (
        (owner, "income", "Salary", "1000.00", "2026-12-01"),
        (owner, "expense", "Food", "125.75", "2026-12-10"),
        (owner, "expense", "=2+2", "10.25", "2026-12-15"),
        (owner, "expense", "Food", "999.00", "2027-01-01"),
        (other, "income", "Other", "9999.99", "2026-12-01"),
    ):
        response = client.post("/transactions", headers=headers, json={
            "amount": amount, "kind": kind, "category": category,
            "occurred_at": day, "description": "@example",
        })
        assert response.status_code == 201
    assert client.post("/budgets", headers=owner, json={
        "category": "Food", "monthly_limit": "100.00", "year": 2026, "month": 12,
    }).status_code == 201
    report = client.get("/analytics/report?year=2026&month=12", headers=owner).json()
    assert report["income"] == "1000.00"
    assert report["expenses"] == "136.00"
    assert report["net_cash_flow"] == "864.00"
    assert report["budget_total"] == "100.00"
    assert report["unbudgeted_expenses"] == "10.25"
    assert report["budget_breakdown"] == [
        {"category": "Food", "limit": "100.00", "spent": "125.75", "remaining": "-25.75"}
    ]
    path = "/account/transactions.csv?year=2026&month=12"
    assert client.get(path).status_code == 401
    response = client.get(path, headers=owner)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    rows = list(csv.DictReader(StringIO(response.text)))
    assert len(rows) == 3
    assert rows[2]["category"] == "'=2+2"
    assert rows[2]["description"] == "'@example"
    assert rows[1]["amount_inr"] == "125.75"
    assert "9999.99" not in response.text
    assert "999.00" not in response.text
    assert len(list(csv.DictReader(StringIO(client.get(path, headers=other).text)))) == 1
