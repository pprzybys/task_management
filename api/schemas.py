from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class TaskBase(BaseModel):
    title: str = Field(..., json_schema_extra={"example": "Implement Task API"})
    description: Optional[str] = Field(
        None, json_schema_extra={"example": "Set up FastAPI endpoints for CRUD"}
    )
    deadline: datetime = Field(
        ...,
        json_schema_extra={"example": datetime.now(timezone.utc) + timedelta(days=7)},
    )
    completed: bool = False
    project_id: Optional[UUID] = Field(
        None, json_schema_extra={"example": "a1b2c3d4-e5f6-7890-1234-567890abcdef"}
    )


class TaskCreate(TaskBase):
    """Schema for creating a new Task."""

    pass


class TaskUpdate(BaseModel):
    """Schema for updating an existing Task."""

    title: Optional[str] = None
    description: Optional[str] = None
    deadline: Optional[datetime] = None
    completed: Optional[bool] = None


class TaskOut(TaskBase):
    id: UUID
    completed: bool
    project_id: Optional[UUID]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectBase(BaseModel):
    title: str = Field(
        ..., json_schema_extra={"example": "Hexagonal Architecture Project"}
    )
    deadline: datetime = Field(
        ...,
        json_schema_extra={"example": datetime.now(timezone.utc) + timedelta(days=30)},
    )


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(ProjectBase):
    title: Optional[str] = None
    deadline: Optional[datetime] = None
    completed: Optional[bool] = None


class ProjectOut(ProjectBase):
    id: UUID
    completed: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
