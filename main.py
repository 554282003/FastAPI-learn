from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, HTTPException , Depends
from starlette import status
from sqlalchemy.orm import Session
from schemas.task import TaskResponse, TaskCreate
from schemas.user import UserCreate, UserResponse , Token
from database import Base, get_db , engine
from models.task import Task
from models.user import User
from sqlalchemy import select , or_
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta

from auth import hash_password,verify_access_token,verify_password,CurrentUser,create_access_token


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(lifespan=lifespan)

@app.get("/health")
def get_health():
    return {
        "status": "healthy",
        "message": "Task Manager API is running"
    }


@app.post("/register" , response_model=UserResponse)
def create_user(user: UserCreate , db: Annotated[Session,Depends(get_db)]):
    result = db.execute(select(User).where(or_(User.username == user.username , User.email == user.email)))
    exist_user = result.scalars().first()
    if exist_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST , detail="User already exist")
    new_user = User(username=user.username , email=user.email , password = hash_password(user.password))
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.post("/get-access-token" , response_model=Token)
def get_login_access_token(formData: Annotated[OAuth2PasswordRequestForm,Depends()],db: Annotated[Session,Depends(get_db)]):
    result = db.execute(select(User).where(User.email == formData.username))
    user = result.scalars().first()
    if not user or not verify_password(formData.password , user.password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST , detail="Incorrect email or password")
    access_token = create_access_token(data={"sub":str(user.id)},expired_time=timedelta(minutes=10))
    return Token(access_token=access_token , token_type="bearer")

@app.get("/me", response_model=UserResponse)
def get_current_user(currentuser: CurrentUser):
   return currentuser

@app.delete("/delete")
def delete_user(user_id: int, currentuser: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    if user_id != currentuser.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not Authorized to delete this profile",
        )
    result = db.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )    

    db.delete(user)
    db.commit()


@app.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate, currenuser: CurrentUser, db: Session = Depends(get_db)):
    task_data = Task(
        title = task.title,
        description = task.description,
        completed = task.completed,
        user_id=currenuser.id)
    db.add(task_data)
    db.commit()
    db.refresh(task_data)
    return task_data


@app.get("/tasks", response_model=list[TaskResponse])
def get_tasks(db:Session = Depends(get_db)):
    result = db.execute(select(Task))
    tasks = result.scalars().all()
    return tasks


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task_by_id(task_id: int , db: Session = Depends(get_db)):
    task_exist = db.get(Task, task_id)
    if task_exist:
        return task_exist
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Task not found"
    )

@app.put("/tasks/{task_id}", response_model=TaskResponse,status_code=status.HTTP_200_OK)
def update_task(task_id: int , currenuser: CurrentUser, task : TaskCreate , db: Session = Depends(get_db)):
    task_exist = db.get(Task, task_id)
    if not task_exist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    result = db.execute(select(Task).where((Task.user_id == currenuser.id)))
    exist_user = result.scalars().first()
    if not exist_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED , detail="Unauthorized")
    
    task_exist.title = task.title
    task_exist.description = task.description
    task_exist.completed = task.completed
    db.commit()
    db.refresh(task_exist)
    return task_exist
        
@app.delete("/tasks/{task_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int , currenuser: CurrentUser,db: Session = Depends(get_db)):
    task_exist = db.get(Task, task_id)
    if not task_exist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    result = db.execute(select(Task).where((Task.user_id == currenuser.id)))
    exist_user = result.scalars().first()
    if not exist_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED , detail="Unauthorized")
        
    db.delete(task_exist)
    db.commit()
    return
