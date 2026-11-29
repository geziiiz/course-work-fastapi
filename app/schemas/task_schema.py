from pydantic import BaseModel, Field
from datetime import date

class TaskBase(BaseModel):
    title: str = Field(max_length=255)
    description: str | None = Field(max_length=1000)
    status_id: int
    priority_id: int
    deadline: date | None
    assignee_id: int | None
class TaskAssign(BaseModel):
    id: int
    assignee_id: int