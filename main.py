from fastapi import FastAPI, HTTPException, status
from schemas.task import TaskResponse, TaskCreate

app = FastAPI()

todo_tasks = []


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
def create_task(task: TaskCreate):
    task_data = {
        "id": next(id_generator),
        "title": task.title,
        "description": task.description,
        "completed": task.completed
    }
    todo_tasks.append(task_data)
    return task_data


@app.get("/tasks", response_model=list[TaskResponse])
def get_tasks():
    return todo_tasks


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task_by_id(task_id: int):
    for task in todo_tasks:
        if task["id"] == task_id:
            return task

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Task not found"
    )
