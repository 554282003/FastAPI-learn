from pydantic import BaseModel, Field

class BaseTask(BaseModel):
    pass

class TaskResponse(BaseTask):
    title: str
    description: str
    completed: bool 


class TaskCreate(TaskResponse): # both are same so for now using this
    pass 
