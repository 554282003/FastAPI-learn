from pydantic import BaseModel


class TaskCreate(BaseModel):
    title: str
    description: str
    completed: bool = False


class TaskResponse(TaskCreate):
    id: int
    user_id: int