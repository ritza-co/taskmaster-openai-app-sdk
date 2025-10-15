"""Pydantic models for Taskmaster API entities."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TaskStatus(str, Enum):
    """Task status enum matching the OpenAPI spec."""

    BACKLOG = "backlog"
    TRIAGE = "triage"
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELED = "canceled"


class RelationshipType(str, Enum):
    """Task relationship type enum matching the OpenAPI spec."""

    BLOCKS = "blocks"
    RELATES_TO = "relates_to"
    DUPLICATES = "duplicates"


class Task(BaseModel):
    """Task model matching the Taskmaster API schema."""

    id: str = Field(..., description="Unique identifier for the task")
    title: str = Field(..., max_length=255, description="Title of the task")
    description: str = Field(..., max_length=500, description="Detailed description of the task")
    created_by: str = Field(..., description="ID of the user who created this task")
    project_id: Optional[str] = Field(None, description="ID of the project this task belongs to")
    status: Optional[TaskStatus] = Field(default=TaskStatus.TODO, description="Current status of the task")
    created_at: datetime = Field(..., description="When the task was created")
    updated_at: datetime = Field(..., description="When the task was last updated")

    model_config = ConfigDict(use_enum_values=True)


class TaskCreate(BaseModel):
    """Model for creating a new task."""

    title: str = Field(..., min_length=1, max_length=255, description="Title of the task")
    description: str = Field(..., min_length=1, max_length=500, description="Detailed description of the task")
    project_id: str = Field(..., description="ID of the project this task belongs to")
    status: Optional[TaskStatus] = Field(None, description="Initial status of the task")

    model_config = ConfigDict(use_enum_values=True)


class TaskUpdate(BaseModel):
    """Model for updating an existing task."""

    title: Optional[str] = Field(None, max_length=255, description="Updated title of the task")
    description: Optional[str] = Field(None, max_length=500, description="Updated description of the task")
    status: Optional[TaskStatus] = Field(None, description="Updated status of the task")
    project_id: Optional[str] = Field(None, description="Updated project ID for the task")

    model_config = ConfigDict(use_enum_values=True)


class TaskRelationship(BaseModel):
    """Task relationship model matching the Taskmaster API schema."""

    id: str = Field(..., description="Unique identifier for the task relationship")
    task_id: str = Field(..., description="ID of the task that has the relationship")
    relates_to_task_id: str = Field(..., description="ID of the task that this task relates to")
    relationship_type: RelationshipType = Field(..., description="Type of relationship")
    created_by: str = Field(..., description="ID of the user who created this relationship")
    created_at: datetime = Field(..., description="When the relationship was created")
    updated_at: datetime = Field(..., description="When the relationship was last updated")

    model_config = ConfigDict(use_enum_values=True)


class TaskRelationshipCreate(BaseModel):
    """Model for creating a new task relationship."""

    target_task_id: str = Field(..., description="ID of the task that is affected by this relationship", alias="target_task_id")
    type: RelationshipType = Field(..., description="Type of relationship", alias="type")

    model_config = ConfigDict(use_enum_values=True, populate_by_name=True)


class TaskRelationshipUpdate(BaseModel):
    """Model for updating a task relationship."""

    relationship_type: RelationshipType = Field(..., description="Updated relationship type")

    model_config = ConfigDict(use_enum_values=True)


class Project(BaseModel):
    """Project model matching the Taskmaster API schema."""

    id: str = Field(..., description="Unique identifier for the project")
    name: str = Field(..., max_length=255, description="Name of the project")
    description: str = Field(..., max_length=500, description="Detailed description of the project")
    created_by: str = Field(..., description="ID of the user who created this project")
    created_at: datetime = Field(..., description="When the project was created")
    updated_at: datetime = Field(..., description="When the project was last updated")


class ProjectCreate(BaseModel):
    """Model for creating a new project."""

    name: str = Field(..., min_length=1, max_length=255, description="Name of the project")
    description: str = Field(..., min_length=1, max_length=500, description="Detailed description of the project")
