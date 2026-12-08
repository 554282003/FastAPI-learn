from pwdlib import PasswordHash
from models.user import User
from database import get_db
from sqlalchemy.orm import Session
from sqlalchemy import select 
from fastapi import Depends , HTTPException , status
from datetime import datetime , timedelta , timezone
import jwt
from typing import Annotated
from fastapi.security import OAuth2PasswordBearer
import os
from dotenv import load_dotenv

load_dotenv()

Secretkey = os.environ["SECRET_KEY"]
Algorithm = os.environ["ALGORITHM"]

password_hash = PasswordHash.recommended()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/get-access-token")

def hash_password(password: str) -> str:
    return password_hash.hash(password)

def verify_password(plainpassword: str , hashpassword: str) -> bool:
    return password_hash.verify(plainpassword,hashpassword)

def create_access_token(data: dict , expired_time: timedelta | None = None ) -> str:
    to_encode = data.copy()
    if expired_time:
        expiry = datetime.now(timezone.utc) + expired_time
    else:
        expiry = datetime.now(timezone.utc) + timedelta(minutes=10)
    to_encode.update({"exp":expiry})
    encode_token = jwt.encode(
        to_encode,Secretkey,Algorithm,
    )
    return encode_token

def verify_access_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token,Secretkey,[Algorithm],options={"require":{"exp","sub"}})
        return payload.get("sub") 
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def get_current_user(token: Annotated[str,Depends(oauth2_scheme)] , db: Annotated[Session,Depends(get_db)]):
    user_id = verify_access_token(token)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED , detail="Invalid or expired token",headers={"WWW-Authenticate": "Bearer"})
    try:
        user_id_int = int(user_id)
    except (TypeError,ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Invalid or expired token",headers={"WWW-Authenticate": "Bearer"})
    
    result = db.execute(select(User).where(User.id == user_id_int))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="User not found",headers={"WWW-Authenticate": "Bearer"})

    return user

CurrentUser = Annotated[User,Depends(get_current_user)]