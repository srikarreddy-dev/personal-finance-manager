import hashlib
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import LoginFailure, User
from app.schemas import PasswordChange, TokenOut, UserCreate, UserOut
from app.security import DUMMY_PASSWORD_HASH, create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    user = User(
        email=str(payload.email).strip().lower(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        ) from None
    db.refresh(user)
    return user


def acquire_attempt_slot(db: Session, email: str) -> str:
    digest = hashlib.sha256(email.encode("utf-8")).digest()
    key_hash = digest.hex()
    # Serialize attempts for the same normalized account across API workers.
    # Transaction-scoped locks release on commit or rollback, including exceptions.
    lock_key = int.from_bytes(digest[:8], "big", signed=True)
    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock_key})
    cutoff = datetime.now(UTC) - timedelta(minutes=15)
    db.execute(delete(LoginFailure).where(LoginFailure.attempted_at < cutoff))
    failures = db.scalar(
        select(func.count()).select_from(LoginFailure).where(
            LoginFailure.key_hash == key_hash, LoginFailure.attempted_at >= cutoff
        )
    )
    if failures is not None and failures >= 5:
        db.commit()
        raise HTTPException(
            status_code=429,
            detail="Too many failed sign-in attempts. Try again later.",
            headers={"Retry-After": "900"},
        )

    return key_hash


@router.post("/token", response_model=TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    email = form.username.strip().lower()
    if not email or len(email) > 320 or len(form.password) > 128:
        raise HTTPException(status_code=401, detail="Incorrect email or password.",
                            headers={"WWW-Authenticate": "Bearer"})
    key_hash = acquire_attempt_slot(db, email)
    user = db.scalar(select(User).where(User.email == email))
    verified = verify_password(form.password, user.password_hash if user else DUMMY_PASSWORD_HASH)
    if user is None or not verified:
        db.add(LoginFailure(key_hash=key_hash))
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    db.execute(delete(LoginFailure).where(LoginFailure.key_hash == key_hash))
    db.commit()
    settings = get_settings()
    return TokenOut(
        access_token=create_access_token(str(user.id), user.password_hash),
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/password", status_code=204)
def change_password(
    payload: PasswordChange,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    key_hash = acquire_attempt_slot(db, user.email)
    # Refresh after the account lock so concurrent changes cannot reuse a stale hash.
    db.refresh(user)
    if not verify_password(payload.current_password, user.password_hash):
        db.add(LoginFailure(key_hash=key_hash))
        db.commit()
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if payload.new_password == payload.current_password:
        raise HTTPException(status_code=400, detail="Choose a different new password.")
    user.password_hash = hash_password(payload.new_password)
    db.execute(delete(LoginFailure).where(LoginFailure.key_hash == key_hash))
    db.commit()
    return Response(status_code=204)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
