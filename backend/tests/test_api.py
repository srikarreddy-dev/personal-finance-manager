from concurrent.futures import ThreadPoolExecutor

from fastapi import HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.routes.auth import login as login_route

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
        db_session.connection().exec_driver_sql(
            "UPDATE goal_entries SET note='tampered' WHERE id=%(id)s",
            {"id": entry.json()["id"]},
        )
        db_session.commit()
    except Exception as exc:
        assert "goal_entries is append-only" in str(exc)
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
    assert result["expense_by_category"] == [{"category": "Food", "amount": "120.25"}]


def test_login_throttling(client):
    register(client, "limited@example.com")
    for _ in range(5):
        assert client.post("/auth/token", data={
            "username": "limited@example.com", "password": "wrong"
        }).status_code == 401
    assert client.post("/auth/token", data={
        "username": "limited@example.com", "password": PASSWORD
    }).status_code == 429



def test_transaction_update_and_delete(client):
    register(client, "transaction-crud@example.com")
    headers = login(client, "transaction-crud@example.com")
    created = client.post("/transactions", headers=headers, json={
        "amount": "40.00", "kind": "expense", "category": "Food",
        "description": "Lunch", "occurred_at": "2026-12-04"
    })
    assert created.status_code == 201
    identifier = created.json()["id"]
    updated = client.put("/transactions/" + identifier, headers=headers, json={
        "amount": "75.50", "kind": "expense", "category": "Groceries",
        "description": "Weekly shop", "occurred_at": "2026-12-05"
    })
    assert updated.status_code == 200
    assert updated.json()["amount"] == "75.50"
    assert updated.json()["category"] == "Groceries"
    assert client.get("/transactions?year=2026&month=12&kind=income", headers=headers).json() == []
    assert client.delete("/transactions/" + identifier, headers=headers).status_code == 204
    assert client.get("/transactions/" + identifier, headers=headers).status_code == 404


def test_budget_update_and_delete(client):
    register(client, "budget-crud@example.com")
    headers = login(client, "budget-crud@example.com")
    created = client.post("/budgets", headers=headers, json={
        "category": "Food", "monthly_limit": "500.00", "year": 2026, "month": 12
    })
    assert created.status_code == 201
    identifier = created.json()["id"]
    updated = client.put("/budgets/" + identifier, headers=headers, json={
        "category": "Groceries", "monthly_limit": "650.25", "year": 2027, "month": 1
    })
    assert updated.status_code == 200
    assert updated.json()["category"] == "Groceries"
    assert updated.json()["monthly_limit"] == "650.25"
    assert client.delete("/budgets/" + identifier, headers=headers).status_code == 204
    assert client.get("/budgets", headers=headers).json() == []


def test_goal_completion_tracks_contributions_and_withdrawals(client):
    register(client, "goal-status@example.com")
    headers = login(client, "goal-status@example.com")
    goal = client.post("/goals", headers=headers, json={
        "name": "Rainy day fund", "target_amount": "100.00"
    }).json()
    goal_id = goal["id"]
    contribution = client.post("/goals/" + goal_id + "/entries", headers=headers, json={
        "amount": "100.00", "entry_type": "contribution", "note": "First milestone"
    })
    assert contribution.status_code == 201
    completed = client.get("/goals/" + goal_id, headers=headers).json()
    assert completed["saved_amount"] == "100.00"
    assert completed["status"] == "completed"
    withdrawal = client.post("/goals/" + goal_id + "/entries", headers=headers, json={
        "amount": "25.00", "entry_type": "withdrawal", "note": "Unexpected expense"
    })
    assert withdrawal.status_code == 201
    active = client.get("/goals/" + goal_id, headers=headers).json()
    assert active["saved_amount"] == "75.00"
    assert active["status"] == "active"
    entries = client.get("/goals/" + goal_id + "/entries", headers=headers).json()
    assert len(entries) == 2
    assert {entry["entry_type"] for entry in entries} == {"contribution", "withdrawal"}


def test_duplicate_registration_returns_conflict(client):
    assert register(client, "duplicate@example.com").status_code == 201
    assert register(client, "duplicate@example.com").status_code == 409


def test_parallel_login_attempts_respect_limit(client, db_session):
    address = "parallel-throttle@example.com"
    assert register(client, address).status_code == 201
    engine = db_session.get_bind()

    def attempt(_):
        # Independent connections simulate separate API workers.
        with Session(engine) as session:
            form = OAuth2PasswordRequestForm(username=address.upper(), password="wrong")
            try:
                login_route(form=form, db=session)
            except HTTPException as exc:
                return exc.status_code
            raise AssertionError("Invalid credentials were accepted.")

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(attempt, range(6)))
    assert sorted(results) == [401, 401, 401, 401, 401, 429]
    response = client.post("/auth/token", data={"username": address, "password": PASSWORD})
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "900"


def test_unknown_account_has_same_error_and_throttle(client):
    for _ in range(5):
        result = client.post("/auth/token", data={
            "username": "missing-user@example.com", "password": "incorrect",
        })
        assert result.status_code == 401
        assert result.json() == {"detail": "Incorrect email or password."}
    assert client.post("/auth/token", data={
        "username": "missing-user@example.com", "password": "incorrect",
    }).status_code == 429


def test_valid_login_clears_previous_failures(client):
    address = "clear-failures@example.com"
    assert register(client, address).status_code == 201
    for _ in range(4):
        assert client.post("/auth/token", data={
            "username": address, "password": "wrong",
        }).status_code == 401
    assert login(client, address)
    for _ in range(5):
        assert client.post("/auth/token", data={
            "username": address, "password": "wrong",
        }).status_code == 401
    assert client.post("/auth/token", data={
        "username": address, "password": PASSWORD,
    }).status_code == 429
