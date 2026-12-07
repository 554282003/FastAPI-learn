from fastapi.security import OAuth2PasswordBearer
from  pwdlib import PasswordHash
from datetime import timedelta , datetime
import jwt
from typing import Annotated
from fastapi import Depends , HTTPException , status
from database import get_db
from sqlalchemy.orm import Session
from sqlalchemy import select
import models



password_hash = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def hashed_password(password: str) -> str:
    return password_hash.hash(password)

def verify_password(plainpassword: str , hashed_password: str)-> str:
    return password_hash.verify(plainpassword , hashed_password)

def create_token(data: dict , expired_time: timedelta | None = None) -> str:
    to_encode = data.copy()
    if expired_time:
        expire = datetime + expired_time
    else:
        expire = datetime + timedelta(minutes=30)
    to_encode.update({"exp":expire})
    encoded_data = jwt.encode(to_encode , "ABCDEF" , "HS256")
    return encoded_data

def verify_token(token: str) -> dict | None:
    try:
        decoded_token = jwt.decode(token,"ABCDEF" ,"HS256", options={"require" : {"exp" , "sub"}})
        return decoded_token.get("sub")
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def get_current_user(token: Annotated[str,Depends(oauth2_scheme)] , db: Annotated[Session ,Depends(get_db)]):
    user_id = verify_token(token)
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED , detail="Invalid or Expired token" , headers={"WW-Authenticate":"Bearer"})

    try:
        user_id_int = int(user_id)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = db.execute(select(models.user).where(models.user.id == user_id_int))
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[models.user, Depends(get_current_user)]