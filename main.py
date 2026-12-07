from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from schemas.task import TaskResponse, TaskCreate
from schemas.user import UserCreate, UserResponse, Token
from database import Base, get_db, engine
from models.task import Task
from models.user import User
from auth import CurrentUser, hashed_password, verify_password, create_token, secret_key

DBSession = Annotated[Session, Depends(get_db)]

@asynccontextmanager
async def lifespan(app: FastAPI):
    secret_key()
    inspector = inspect(engine)
    if inspector.has_table("tasks") and "user_id" not in {
        column["name"] for column in inspector.get_columns("tasks")
    }:
        raise RuntimeError("Legacy task database: back up task.db and use a fresh database (see README).")
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(lifespan=lifespan)

@app.get("/health")
def get_health():
    return {"status": "healthy", "message": "Task Manager API is running"}

@app.post("/create-user", response_model=UserResponse, status_code=201)
def create_user(user: UserCreate, db: DBSession):
    existing = db.scalar(select(User).where(
        (User.username == user.username) | (User.email == user.email)
    ))
    if existing:
        raise HTTPException(status_code=409, detail="Username or email already registered")
    record = User(username=user.username, email=user.email,
                  password=hashed_password(user.password))
    db.add(record)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username or email already registered")
    db.refresh(record)
    return record

@app.post("/token", response_model=Token)
def get_access_token(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: DBSession):
    user = db.scalar(select(User).where(User.username == form_data.username))
    if user is None or not verify_password(form_data.password, user.password):
        raise HTTPException(status_code=401, detail="Incorrect username or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return Token(access_token=create_token({"sub": str(user.id)}), token_type="bearer")

@app.get("/me", response_model=UserResponse)
def read_current_user(current_user: CurrentUser):
    return current_user

def owned_task(task_id: int, db: Session, user: User) -> Task:
    task = db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user.id))
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@app.post("/tasks", response_model=TaskResponse, status_code=201)
def create_task(task: TaskCreate, db: DBSession, current_user: CurrentUser):
    record = Task(**task.model_dump(), user_id=current_user.id)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record

@app.get("/tasks", response_model=list[TaskResponse])
def get_tasks(db: DBSession, current_user: CurrentUser):
    return db.scalars(select(Task).where(Task.user_id == current_user.id)).all()

@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task_by_id(task_id: int, db: DBSession, current_user: CurrentUser):
    return owned_task(task_id, db, current_user)

@app.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task: TaskCreate, db: DBSession, current_user: CurrentUser):
    record = owned_task(task_id, db, current_user)
    record.title = task.title
    record.description = task.description
    record.completed = task.completed
    db.commit()
    db.refresh(record)
    return record

@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, db: DBSession, current_user: CurrentUser):
    db.delete(owned_task(task_id, db, current_user))
    db.commit()
