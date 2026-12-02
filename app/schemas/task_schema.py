from pydantic import BaseModel, Field
from typing import Optional
from datetime import date

class TaskBase(BaseModel):
    title: str = Field(max_length=255)
    description: str | None = Field(max_length=1000)
    status_id: Optional[int] = Field(default=None, ge=1, le=4)
    priority_id: Optional[int] = Field(default=None, ge=1, le=4)
    deadline: Optional[date] = None
    assignee_id: Optional[int] = Field(default=None, ge=1)
class TaskAssign(BaseModel):
    id: int
    assignee_id: int