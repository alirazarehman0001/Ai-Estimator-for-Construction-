from calendar import timegm
from datetime import datetime, timedelta

from jose import JWTError, jwt

from app.settings import settings

ALGORITHM = "HS256"
REFRESH_TOKEN_TYPE = "refresh"


def _utc_exp_timestamp(*, minutes: int = 0, hours: int = 0, days: int = 0) -> int:
    expire_at = datetime.utcnow() + timedelta(minutes=minutes, hours=hours, days=days)
    return timegm(expire_at.utctimetuple())


def create_access_token(subject: str, *, role: str | None = None) -> str:
    expire = _utc_exp_timestamp(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: dict[str, str | int] = {"sub": subject, "exp": expire}
    if role:
        payload["role"] = role
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(subject: str) -> str:
    expire = _utc_exp_timestamp(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {"sub": subject, "type": REFRESH_TOKEN_TYPE, "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def create_token_pair(user_id: str, *, role: str | None = None) -> tuple[str, str]:
    subject = str(user_id)
    return create_access_token(subject, role=role), create_refresh_token(subject)


def decode_refresh_token(token: str) -> str:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != REFRESH_TOKEN_TYPE:
            raise ValueError("Invalid token type")
        user_id = payload.get("sub")
        if not user_id:
            raise ValueError("Missing subject")
        return str(user_id)
    except JWTError as exc:
        raise ValueError("Invalid or expired token") from exc


def decode_access_token(token: str) -> str:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise ValueError("Missing subject")
        return str(user_id)
    except JWTError as exc:
        raise ValueError("Invalid token") from exc