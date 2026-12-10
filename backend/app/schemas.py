from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    created_at: datetime


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TransactionCreate(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    kind: Literal["income", "expense"]
    category: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    occurred_at: date = Field(default_factory=date.today)

    @field_validator("category")
    @classmethod
    def category_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Category cannot be blank.")
        return value

    @field_validator("occurred_at")
    @classmethod
    def date_in_reporting_range(cls, value: date) -> date:
        if not 2000 <= value.year <= 2200:
            raise ValueError("Transaction date must be within the supported reporting years.")
        return value


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    amount: Decimal
    kind: str
    category: str
    description: str | None
    occurred_at: date
    created_at: datetime


class BudgetCreate(BaseModel):
    category: str = Field(min_length=1, max_length=80)
    monthly_limit: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    year: int = Field(ge=2000, le=2200)
    month: int = Field(ge=1, le=12)

    @field_validator("category")
    @classmethod
    def category_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Category cannot be blank.")
        return value


class BudgetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category: str
    monthly_limit: Decimal
    year: int
    month: int
    created_at: datetime


class GoalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    target_amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    target_date: date | None = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Goal name cannot be blank.")
        return value


class GoalOut(BaseModel):
    id: UUID
    name: str
    target_amount: Decimal
    saved_amount: Decimal
    target_date: date | None
    status: Literal["active", "completed"]
    created_at: datetime


class GoalEntryCreate(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    entry_type: Literal["contribution", "withdrawal"]
    note: str | None = Field(default=None, max_length=300)
    occurred_at: date = Field(default_factory=date.today)


class GoalEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    goal_id: UUID
    amount: Decimal
    entry_type: str
    note: str | None
    occurred_at: date
    created_at: datetime
