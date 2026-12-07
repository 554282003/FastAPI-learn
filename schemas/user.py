from pydantic import BaseModel , Field , EmailStr

class UserCreate(BaseModel):
    username: str = Field(min_length=1 , max_length=30)
    email: EmailStr
    password: str

class UserResponse(UserCreate):
    id: int

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str