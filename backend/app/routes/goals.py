from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Goal, GoalEntry, User
from app.schemas import GoalCreate, GoalEntryCreate, GoalEntryOut, GoalOut

router = APIRouter(prefix="/goals", tags=["savings goals"])


def saved_amount(db: Session, goal_id: UUID) -> Decimal:
    value = db.scalar(
        select(
            func.coalesce(
                func.sum(
                    case(
                        (GoalEntry.entry_type == "contribution", GoalEntry.amount),
                        else_=-GoalEntry.amount,
                    )
                ),
                0,
            )
        ).where(GoalEntry.goal_id == goal_id)
    )
    return Decimal(value or 0).quantize(Decimal("0.01"))


def goal_payload(db: Session, goal: Goal) -> dict:
    current_saved = saved_amount(db, goal.id)
    return {
        "id": goal.id,
        "name": goal.name,
        "target_amount": goal.target_amount,
        "saved_amount": current_saved,
        "target_date": goal.target_date,
        "status": "completed" if current_saved >= goal.target_amount else "active",
        "created_at": goal.created_at,
    }


def owned_goal(db: Session, goal_id: UUID, owner_id: UUID, lock: bool = False) -> Goal:
    query = select(Goal).where(Goal.id == goal_id, Goal.owner_id == owner_id)
    if lock:
        query = query.with_for_update()
    goal = db.scalar(query)
    if goal is None:
        raise HTTPException(status_code=404, detail="Savings goal not found.")
    return goal


@router.get("", response_model=list[GoalOut])
def list_goals(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    goals = db.scalars(
        select(Goal).where(Goal.owner_id == user.id)
        .order_by(Goal.created_at.desc(), Goal.id.desc())
    ).all()
    return [goal_payload(db, goal) for goal in goals]


@router.post("", response_model=GoalOut, status_code=status.HTTP_201_CREATED)
def create_goal(
    payload: GoalCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    goal = Goal(owner_id=user.id, **payload.model_dump())
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal_payload(db, goal)


@router.get("/{goal_id}", response_model=GoalOut)
def get_goal(goal_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return goal_payload(db, owned_goal(db, goal_id, user.id))


@router.put("/{goal_id}", response_model=GoalOut)
def update_goal(
    goal_id: UUID,
    payload: GoalCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    goal = owned_goal(db, goal_id, user.id, lock=True)
    goal.name = payload.name
    goal.target_amount = payload.target_amount
    goal.target_date = payload.target_date
    db.commit()
    db.refresh(goal)
    return goal_payload(db, goal)


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(
    goal_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    goal = owned_goal(db, goal_id, user.id, lock=True)
    entries = db.scalar(
        select(func.count()).select_from(GoalEntry).where(GoalEntry.goal_id == goal.id)
    )
    if entries:
        raise HTTPException(status_code=409, detail="Goals with ledger entries cannot be deleted.")
    db.delete(goal)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{goal_id}/entries", response_model=list[GoalEntryOut])
def list_goal_entries(
    goal_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    owned_goal(db, goal_id, user.id)
    return db.scalars(
        select(GoalEntry).where(GoalEntry.goal_id == goal_id)
        .order_by(GoalEntry.occurred_at.desc(), GoalEntry.created_at.desc(), GoalEntry.id.desc())
    ).all()


@router.post(
    "/{goal_id}/entries", response_model=GoalEntryOut, status_code=status.HTTP_201_CREATED
)
def create_goal_entry(
    goal_id: UUID,
    payload: GoalEntryCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    goal = owned_goal(db, goal_id, user.id, lock=True)
    current = saved_amount(db, goal.id)
    if payload.entry_type == "withdrawal" and payload.amount > current:
        raise HTTPException(status_code=422, detail="Withdrawal exceeds the saved goal balance.")
    entry = GoalEntry(goal_id=goal.id, **payload.model_dump())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
