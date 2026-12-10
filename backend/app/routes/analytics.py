from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Budget, Transaction, User

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
def monthly_summary(
    year: int = Query(default_factory=lambda: date.today().year, ge=2000, le=2200),
    month: int = Query(default_factory=lambda: date.today().month, ge=1, le=12),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    filters = (
        Transaction.owner_id == user.id,
        extract("year", Transaction.occurred_at) == year,
        extract("month", Transaction.occurred_at) == month,
    )
    income = db.scalar(select(func.coalesce(func.sum(Transaction.amount), 0)).where(
        *filters, Transaction.kind == "income"
    ))
    expenses = db.scalar(select(func.coalesce(func.sum(Transaction.amount), 0)).where(
        *filters, Transaction.kind == "expense"
    ))
    categories = db.execute(
        select(Transaction.category, func.sum(Transaction.amount))
        .where(*filters, Transaction.kind == "expense")
        .group_by(Transaction.category)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()
    income_value, expense_value = Decimal(income or 0), Decimal(expenses or 0)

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


@router.get("/budget-variance")
def budget_variance(
    year: int = Query(ge=2000, le=2200),
    month: int = Query(ge=1, le=12),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    spending = (
        select(Transaction.category, func.sum(Transaction.amount).label("spent"))
        .where(
            Transaction.owner_id == user.id,
            Transaction.kind == "expense",
            extract("year", Transaction.occurred_at) == year,
            extract("month", Transaction.occurred_at) == month,
        )
        .group_by(Transaction.category)
        .subquery()
    )
    rows = db.execute(
        select(Budget.category, Budget.monthly_limit, func.coalesce(spending.c.spent, 0))
        .outerjoin(spending, Budget.category == spending.c.category)
        .where(Budget.owner_id == user.id, Budget.year == year, Budget.month == month)
        .order_by(Budget.category)
    ).all()
    return {
        "year": year,
        "month": month,
        "categories": [
            {
                "category": category,
                "limit": format(Decimal(limit), ".2f"),
                "spent": format(Decimal(spent), ".2f"),
                "remaining": format(Decimal(limit) - Decimal(spent), ".2f"),
                "over_budget": Decimal(spent) > Decimal(limit),
            }
            for category, limit, spent in rows
        ],
    }
