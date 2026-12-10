from datetime import UTC, datetime, timedelta
from hmac import new as hmac_new
from secrets import token_urlsafe

import jwt
from pwdlib import PasswordHash

from app.config import get_settings

password_hasher = PasswordHash.recommended()
# Unknown accounts receive the same expensive password verification as known accounts.
DUMMY_PASSWORD_HASH = password_hasher.hash(token_urlsafe(32))
JWT_ALGORITHM = "HS256"
JWT_ISSUER = "zero-to-freedom"


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def credential_binding(password_hash: str) -> str:
    secret = get_settings().jwt_secret_key.encode("utf-8")
    message = b"credential-binding-v1:" + password_hash.encode()
    return hmac_new(secret, message, "sha256").hexdigest()


def create_access_token(subject: str, password_hash: str) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "iss": JWT_ISSUER,
        "credential": credential_binding(password_hash),
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[JWT_ALGORITHM],
        issuer=JWT_ISSUER,
        options={"require": ["sub", "exp", "iat", "iss", "credential"]},
    )
