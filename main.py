from fastapi import FastAPI, HTTPException
from starlette import status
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

@app.put("/tasks/{task_id}", response_model=TaskResponse,status_code=status.HTTP_201_CREATED)
def update_task(task_id: int , task : TaskCreate):
    for existing_task in todo_tasks:
        if existing_task["id"] == task_id:
            updated_task_data = task.model_dump()
            existing_task.update(updated_task_data)
            return existing_task
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Task not found"
    )
@app.delete("/tasks/{task_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int):
    for existing_task in todo_tasks:
        if existing_task["id"] == task_id:
            todo_tasks.remove(existing_task)
            return

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Task not found"
    )