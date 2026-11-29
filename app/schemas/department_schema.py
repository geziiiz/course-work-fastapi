from pydantic import BaseModel, Field

class DepartmentBase(BaseModel):
    name: str = Field(unique=True, max_length=100)
