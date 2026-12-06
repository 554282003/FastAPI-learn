from pydantic import BaseModel, Field

class BaseTask(BaseModel):
    pass

class TaskCreate(BaseModel):
    title: str
    description: str
    completed: bool = False


class TaskResponse(TaskCreate):
    id: int