from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Transaction, User

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
def monthly_summary(
    year: int = Query(default_factory=lambda: date.today().year, ge=2000, le=2200),
    month: int = Query(default_factory=lambda: date.today().month, ge=1, le=12),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    start = date(year, month, 1)
    end = date(year + (month == 12), month % 12 + 1, 1)
    # One SQL statement gives a coherent view of this month's totals.
    rows = db.execute(
        select(Transaction.kind, Transaction.category, func.sum(Transaction.amount))
        .where(
            Transaction.owner_id == user.id,
            Transaction.occurred_at >= start,
            Transaction.occurred_at < end,
        )
        .group_by(Transaction.kind, Transaction.category)
    ).all()
    income_value = sum(
        (Decimal(amount) for kind, _, amount in rows if kind == "income"), Decimal(0)
    )
    categories = sorted(
        [(name, Decimal(amount)) for kind, name, amount in rows if kind == "expense"],
        key=lambda item: (-item[1], item[0]),
    )
    expense_value = sum((amount for _, amount in categories), Decimal(0))

    def money(value: Decimal) -> str:
        return format(value.quantize(Decimal("0.01")), ".2f")

    return {
        "year": year,
        "month": month,
        "income": money(income_value),
        "expenses": money(expense_value),
        "net_cash_flow": money(income_value - expense_value),
        "expense_by_category": [
            {"category": name, "amount": money(Decimal(amount))}
            for name, amount in categories
        ],
    }
