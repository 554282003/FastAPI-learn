import os
from datetime import datetime, timedelta, timezone
from typing import Annotated, TypeAlias

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from database import get_db
from models.user import User

password_hash = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def secret_key() -> str:
    key = os.environ.get("JWT_SECRET_KEY", "")
    if len(key) < 32:
        raise RuntimeError("Set JWT_SECRET_KEY to a random secret of at least 32 characters")
    return key

def hashed_password(password: str) -> str:
    return password_hash.hash(password)

def verify_password(plainpassword: str, hashed_password: str) -> bool:
    return password_hash.verify(plainpassword, hashed_password)

def create_token(data: dict, expired_time: timedelta | None = None) -> str:
    payload = data.copy()
    payload["exp"] = datetime.now(timezone.utc) + (
        expired_time if expired_time is not None else timedelta(minutes=30)
    )
    return jwt.encode(payload, secret_key(), algorithm="HS256")

def verify_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, secret_key(), algorithms=["HS256"],
                             options={"require": ["exp", "sub"]})
        subject = payload["sub"]
        return subject if isinstance(subject, str) else None
    except jwt.InvalidTokenError:
        return None

def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    error = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                          detail="Invalid or expired token",
                          headers={"WWW-Authenticate": "Bearer"})
    try:
        user_id = int(verify_token(token) or "")
    except ValueError:
        raise error
    if not 0 < user_id <= 2**63 - 1:
        raise error
    user = db.get(User, user_id)
    if user is None:
        raise error
    return user

CurrentUser: TypeAlias = Annotated[User, Depends(get_current_user)]
