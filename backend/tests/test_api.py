from sqlalchemy import text


PASSWORD = "CorrectHorseBatteryStaple!2026"


def register(client, email):
    return client.post("/auth/register", json={"email": email, "password": PASSWORD})


def login(client, email):
    response = client.post("/auth/token", data={"username": email, "password": PASSWORD})
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_owner_isolation_and_decimal_money(client):
    assert register(client, "alpha@example.com").status_code == 201
    assert register(client, "beta@example.com").status_code == 201
    alpha, beta = login(client, "alpha@example.com"), login(client, "beta@example.com")
    created = client.post("/transactions", headers=alpha, json={
        "amount": "1250.75", "kind": "expense", "category": "Housing",
        "description": "Rent", "occurred_at": "2026-12-01"
    })
    assert created.status_code == 201
    assert created.json()["amount"] == "1250.75"
    assert len(client.get("/transactions", headers=alpha).json()) == 1
    assert client.get("/transactions", headers=beta).json() == []


def test_foreign_transaction_is_hidden(client):
    register(client, "owner@example.com")
    register(client, "other@example.com")
    owner, other = login(client, "owner@example.com"), login(client, "other@example.com")
    created = client.post("/transactions", headers=owner, json={
        "amount": "10.00", "kind": "income", "category": "Salary"
    })
    identifier = created.json()["id"]
    assert client.get("/transactions/" + identifier, headers=other).status_code == 404
    assert client.delete("/transactions/" + identifier, headers=other).status_code == 404


def test_budget_unique_per_owner_period(client):
    register(client, "budget@example.com")
    register(client, "other-budget@example.com")
    owner, other = login(client, "budget@example.com"), login(client, "other-budget@example.com")
    payload = {"category": "Food", "monthly_limit": "5000.00", "year": 2026, "month": 12}
    assert client.post("/budgets", headers=owner, json=payload).status_code == 201
    assert client.post("/budgets", headers=owner, json=payload).status_code == 409
    assert client.get("/budgets", headers=other).json() == []


def test_savings_ledger_is_append_only_and_cannot_overdraw(client, db_session):
    register(client, "goals@example.com")
    headers = login(client, "goals@example.com")
    goal = client.post("/goals", headers=headers, json={
        "name": "Emergency fund", "target_amount": "10000.00"
    }).json()
    goal_id = goal["id"]
    entry = client.post("/goals/" + goal_id + "/entries", headers=headers, json={
        "amount": "2500.00", "entry_type": "contribution"
    })
    assert entry.status_code == 201
    assert client.post("/goals/" + goal_id + "/entries", headers=headers, json={
        "amount": "3000.00", "entry_type": "withdrawal"
    }).status_code == 422
    try:
        db_session.execute(
            text("UPDATE goal_entries SET note='tampered' WHERE id=:id"),
            {"id": entry.json()["id"]},
        )
        db_session.commit()
    except Exception as exc:
        assert "append-only ledger" in str(exc)
        db_session.rollback()
    else:
        raise AssertionError("Database trigger must reject ledger mutation.")
    assert client.get("/goals/" + goal_id, headers=headers).json()["saved_amount"] == "2500.00"
    assert client.delete("/goals/" + goal_id, headers=headers).status_code == 409


def test_analytics_are_owner_scoped(client):
    register(client, "analytics@example.com")
    register(client, "unrelated@example.com")
    user, other = login(client, "analytics@example.com"), login(client, "unrelated@example.com")
    client.post("/transactions", headers=user, json={
        "amount": "800.00", "kind": "income", "category": "Salary", "occurred_at": "2026-12-02"
    })
    client.post("/transactions", headers=user, json={
        "amount": "120.25", "kind": "expense", "category": "Food", "occurred_at": "2026-12-03"
    })
    client.post("/transactions", headers=other, json={
        "amount": "9999.00", "kind": "income", "category": "Other", "occurred_at": "2026-12-03"
    })
    result = client.get("/analytics/summary?year=2026&month=12", headers=user).json()
    assert result["income"] == "800.00"
    assert result["expenses"] == "120.25"
    assert result["net_cash_flow"] == "679.75"


def test_login_throttling(client):
    register(client, "limited@example.com")
    for _ in range(5):
        assert client.post("/auth/token", data={
            "username": "limited@example.com", "password": "wrong"
        }).status_code == 401
    assert client.post("/auth/token", data={
        "username": "limited@example.com", "password": PASSWORD
    }).status_code == 429
