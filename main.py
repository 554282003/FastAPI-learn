from fastapi import FastAPI
from schemas.task import TaskResponse , TaskCreate

app = FastAPI()

@app.get("/health")
def get_health():
    return {
    "status": "healthy",
    "message": "Task Manager API is running"
}

@app.post("/tasks", response_model=TaskResponse)
def create_tasks(task: TaskCreate):
    task_data = task.model_dump()
    return task_data