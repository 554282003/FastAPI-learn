from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException , Depends
from starlette import status
from sqlalchemy.orm import Session
from schemas.task import TaskResponse, TaskCreate
from schemas.user import UserCreate, UserLogin , UserResponse , Token
from database import Base, get_db , engine
from models.task import Task
from models.user import User
from sqlalchemy import select
from fastapi.security import  OAuth2PasswordRequestForm
from auth import hashed_password
from typing import Annotated
from auth import verify_password , create_token , CurrentUser

app = FastAPI() 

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


@app.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    task_data = Task(
        title = task.title,
        description = task.description,
        completed = task.completed)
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
def update_task(task_id: int , task : TaskCreate , db: Session = Depends(get_db)):
    task_exist = db.get(Task, task_id)
    if not task_exist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    task_exist.title = task.title
    task_exist.description = task.description
    task_exist.completed = task.completed
    db.commit()
    db.refresh(task_exist)
    return task_exist
        
@app.delete("/tasks/{task_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int , db: Session = Depends(get_db)):
    task_exist = db.get(Task, task_id)
    if not task_exist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    db.delete(task_exist)
    db.commit()
    return

@app.post("/create-user", response_model=UserCreate)
def create_user(user: UserCreate , db: Session = Depends(get_db)):
    result = db.execute(
        select(User).where(
            (User.email == user.email) | (User.username == user.username)
        )
    )
    existing_user = result.scalars().first()
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST , detail="USer already exist")
    new_user = User(username= user.username,email=user.email,password = hashed_password(user.password))
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.post("/token",response_model=Token)
def get_access_token(formData: Annotated[OAuth2PasswordRequestForm , Depends()] , db: Annotated[Session,Depends(get_db)]):
    result = db.execute(select(User).where(User.username == formData.username))
    user = result.scalers().first()
    if not user or not verify_password(formData.password,user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED , detail="Incorrect email or password")
    access_token = create_token(data={"sub":str(user.id)})
    return Token(access_token=access_token , token_type="bearer")

@app.get("/me")
def get_current_user(currentuser: CurrentUser):
   return currentuser
