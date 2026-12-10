"""Owner-only portable export. Never includes credentials or other users' data."""
from datetime import UTC, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Budget, Goal, GoalEntry, Transaction, User
from app.schemas import BudgetOut, GoalEntryOut, GoalOut, TransactionOut, UserOut

router = APIRouter(prefix="/account", tags=["account"])
MAX_EXPORT_ROWS = 10000


def bounded_rows(db, query):
    rows = db.scalars(query.limit(MAX_EXPORT_ROWS + 1)).all()
    if len(rows) > MAX_EXPORT_ROWS:
        raise HTTPException(
            status_code=413,
            detail="This account exceeds the self-service export limit. Contact support.",
        )
    return rows


@router.get("/export")
def export_account(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    transactions = bounded_rows(
        db, select(Transaction).where(Transaction.owner_id == user.id)
        .order_by(Transaction.occurred_at, Transaction.id),
    )
    budgets = bounded_rows(
        db, select(Budget).where(Budget.owner_id == user.id)
        .order_by(Budget.year, Budget.month, Budget.id),
    )
    goals = bounded_rows(
        db, select(Goal).where(Goal.owner_id == user.id).order_by(Goal.id),
    )
    # Limit entries to the already selected, owner-scoped goal IDs. This export
    # is a portable user report, not a database backup or atomic snapshot.
    goal_ids = [goal.id for goal in goals]
    entries = bounded_rows(
        db, select(GoalEntry).join(Goal, Goal.id == GoalEntry.goal_id)
        .where(Goal.owner_id == user.id, GoalEntry.goal_id.in_(goal_ids))
        .order_by(GoalEntry.occurred_at, GoalEntry.created_at, GoalEntry.id),
    ) if goal_ids else []
    amounts = {goal.id: Decimal("0.00") for goal in goals}
    for entry in entries:
        amounts[entry.goal_id] += (
            entry.amount if entry.entry_type == "contribution" else -entry.amount
        )
    return {
        "format_version": 1,
        "exported_at": datetime.now(UTC).isoformat(),
        "currency": "INR",
        "snapshot": False,
        "account": UserOut.model_validate(user).model_dump(mode="json"),
        "transactions": [
            TransactionOut.model_validate(row).model_dump(mode="json") for row in transactions
        ],
        "budgets": [BudgetOut.model_validate(row).model_dump(mode="json") for row in budgets],
        "goals": [
            GoalOut(
                id=goal.id, name=goal.name, target_amount=goal.target_amount,
                saved_amount=amounts[goal.id].quantize(Decimal("0.01")),
                target_date=goal.target_date, created_at=goal.created_at,
                status="completed" if amounts[goal.id] >= goal.target_amount else "active",
            ).model_dump(mode="json")
            for goal in goals
        ],
        "goal_entries": [
            GoalEntryOut.model_validate(row).model_dump(mode="json") for row in entries
        ],
    }
