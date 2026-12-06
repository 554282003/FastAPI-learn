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
def get_tasks(task: TaskCreate):
    Task = task.model_dump()
    return Task