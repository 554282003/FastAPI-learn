from fastapi import FastAPI, HTTPException , Depends
from starlette import status
from sqlalchemy.orm import Session
from schemas.task import TaskResponse, TaskCreate
from database import Base, get_db , engine
from models.task import Task
from sqlalchemy import select
app = FastAPI()

Base.metadata.create_all(bind=engine)

def get_id():
    start = 1
    while True:
        yield start
        start += 1


id_generator = get_id()


@app.get("/health")
def get_health():
    return {
        "status": "healthy",
        "message": "Task Manager API is running"
    }


@app.post("/tasks", response_model=TaskResponse)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    task_data = Task(
        title = task.title,
        description = task.description,
        completed = task.completed)
    db.add(task_data)
    db.commit()
    return task_data


@app.get("/tasks", response_model=list[TaskResponse])
def get_tasks(db:Session = Depends(get_db)):
    result = db.execute(select(Task))
    tasks = result.scalars().all()
    return tasks


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task_by_id(task_id: int , db: Session = Depends(get_db)):
    result = db.execute(select(Task).where(Task.id == task_id))
    task_exist = result.scalars().first()
    if task_exist:
        return task_exist
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Task not found"
    )

@app.put("/tasks/{task_id}", response_model=TaskResponse,status_code=status.HTTP_200_OK)
def update_task(task_id: int , task : TaskCreate , db: Session = Depends(get_db)):
    result = db.execute(select(Task).where(Task.id == task_id))
    task_exist = result.scalars().first()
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
    result = db.execute(select(Task).where(Task.id == task_id))
    task_exist = result.scalars().first()
    if not task_exist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    db.delete(task_exist)
    db.commit()
    return