from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Status = Literal["todo", "in_progress", "in_review", "done"]
Priority = Literal["low", "medium", "high"]


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=2000)
    priority: Priority = "medium"


class TaskUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=2000)
    priority: Optional[Priority] = None


class StatusChange(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    status: Status
    review_note: Optional[str] = Field(default=None, max_length=500)


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str]
    status: str
    priority: str
    review_note: Optional[str]
    created_at: datetime
    updated_at: datetime


class TaskPage(BaseModel):
    items: List[TaskOut]
    total: int
    page: int
    page_size: int


class Stats(BaseModel):
    todo: int
    in_progress: int
    in_review: int
    done: int
    total: int
