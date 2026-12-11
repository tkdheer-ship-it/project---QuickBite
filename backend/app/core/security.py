from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings


class SecurityConfigurationError(RuntimeError):
    pass


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("Password must be at most 72 UTF-8 bytes")
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash.encode("ascii"),
        )
    except (ValueError, UnicodeEncodeError):
        return False


def create_access_token(user_id: str) -> str:
    secret = settings.jwt_secret_key
    if not secret or len(secret.encode("utf-8")) < 32:
        raise SecurityConfigurationError(
            "JWT_SECRET_KEY must be configured with at least 32 bytes"
        )
    if settings.access_token_expire_minutes < 1:
        raise SecurityConfigurationError(
            "ACCESS_TOKEN_EXPIRE_MINUTES must be a positive integer"
        )

    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": user_id,
            "iat": now,
            "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
            "type": "access",
        },
        secret,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict:
    secret = settings.jwt_secret_key
    if not secret or len(secret.encode("utf-8")) < 32:
        raise SecurityConfigurationError(
            "JWT_SECRET_KEY must be configured with at least 32 bytes"
        )
    claims = jwt.decode(
        token,
        secret,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["exp", "iat", "sub"]},
    )
    if claims.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type")
    return claims

