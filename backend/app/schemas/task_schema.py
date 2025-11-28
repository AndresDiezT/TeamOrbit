"""
Task Schema Module

This module defines the Pydantic models for task-related operations in the API.
It includes schemas for creating, reading, updating, and deleting tasks,
as well as relationship representations with tables and users.

Tasks are the fundamental unit of work in the system, representing individual
items that need to be completed within a table/column of a board.
"""
from datetime import datetime
from typing import Optional, Dict
from pydantic import BaseModel, ConfigDict, Field, validator
from enum import Enum

class PriorityEnum(str, Enum):
    """Enumeration for task priority levels"""
    LOW = "Bajo"
    MEDIUM = "Medio"
    HIGH = "Alto"

class TaskBase(BaseModel):
    """Base schema for task operations with common fields.
    
    This class serves as the foundation for other task-related schemas,
    containing the essential fields that are common across different operations.
    """
    title: str = Field(
        ...,
        description="Title of the task",
        max_length=255,
        min_length=3,
        example="Implementar autenticación del usuario",
        title="Task Title"
    )
    description: Optional[str] = Field(
        None,
        description="Detailed description of the task and its requirements",
        max_length=1024,
        example="Implementar un sistema de autenticación basado en JWT con tokens de actualización",
        title="Task Description"
    )
    priority: PriorityEnum = Field(
        default=PriorityEnum.MEDIUM,
        description="Priority level of the task",
        title="Task Priority"
    )
    is_completed: bool = Field(
        default=False,
        description="Indicates whether the task is completed",
        title="Completion Status"
    )
    due_date: Optional[datetime] = Field(
        None,
        description="Deadline for task completion",
        title="Due Date"
    )
    table_id: int = Field(
        ...,
        description="ID of the table this task belongs to",
        gt=0,
        example=1,
        title="Table ID"
    )
    assigned_id: Optional[int] = Field(
        None,
        description="ID of the user assigned to this task",
        gt=0,
        example=1,
        title="Assigned User ID"
    )

    @validator('title')
    def validate_title(cls, v):
        """Validate that the task title meets requirements."""
        if not v.strip():
            raise ValueError("El titulo no puede estar vacio o con espacios en blanco")
        if len(v.strip()) < 3:
            raise ValueError("El titulo debe tener al menos 3 caracteres")
        return v.strip()

    @validator('due_date')
    def validate_due_date(cls, v):
        """Validate that the due date is not in the past."""
        if v and v < datetime.now():
            raise ValueError("La fecha de vencimiento no puede ser anterior a la fecha actual")
        return v

class TaskCreate(TaskBase):
    """Schema for creating a new task.
    
    Inherits all fields from TaskBase and includes additional validation.
    Used when creating new task instances in the system.
    """
    class Config:
        json_schema_extra = {
            "example": {
                "title": "Implement user authentication",
                "description": "Add JWT-based authentication",
                "priority": "ALTA",
                "due_date": "2025-12-01T00:00:00",
                "table_id": 1,
                "assigned_id": 1
            }
        }

class TaskUpdate(BaseModel):
    """Schema for updating an existing task.
    
    All fields are optional to allow partial updates.
    Includes validation to ensure updates maintain data integrity.
    """
    title: Optional[str] = Field(
        None,
        description="New title for the task",
        max_length=255,
        min_length=3,
        example="Actualizado: Implementar autenticación de usuario",
        title="Updated Task Title"
    )
    description: Optional[str] = Field(
        None,
        description="Updated description of the task",
        max_length=1024,
        example="Requisitos actualizados para el sistema de autenticación",
        title="Updated Task Description"
    )
    priority: Optional[PriorityEnum] = Field(
        None,
        description="Updated priority level",
        title="Updated Priority"
    )
    is_completed: Optional[bool] = Field(
        None,
        description="Updated completion status",
        title="Updated Completion Status"
    )
    due_date: Optional[datetime] = Field(
        None,
        description="Updated deadline",
        title="Updated Due Date"
    )
    assigned_id: Optional[int] = Field(
        None,
        description="ID of the new assigned user",
        gt=0,
        title="Updated Assigned User"
    )

    @validator('title')
    def validate_title(cls, v):
        """Validate the updated title if provided."""
        if v is not None:
            if not v.strip():
                raise ValueError("El titulo no puede estar vacio o con espacios en blanco")
            if len(v.strip()) < 3:
                raise ValueError("El titulo debe tener al menos 3 caracteres")
            return v.strip()
        return v

    @validator('due_date')
    def validate_due_date(cls, v):
        """Validate the updated due date if provided."""
        if v and v < datetime.now():
            raise ValueError("La fecha de vencimiento no puede ser anterior a la fecha actual")
        return v

class TaskRead(TaskBase):
    """Schema for reading task data.
    
    Includes all base fields plus additional read-only fields and relationships.
    Used for retrieving complete task information including associated data.
    """
    id: int = Field(
        ...,
        description="Unique identifier for the task",
        gt=0,
        example=1,
        title="Task ID"
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp when the task was created",
        title="Creation Timestamp"
    )
    updated_at: datetime = Field(
        ...,
        description="Timestamp when the task was last updated",
        title="Last Update Timestamp"
    )
    metadata: Dict = Field(
        default_factory=lambda: {
            "comments_count": 0,
            "attachments_count": 0,
            "last_activity": None
        },
        description="Additional metadata about the task",
        title="Task Metadata"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "title": "Implement user authentication",
                "description": "Add JWT-based authentication",
                "priority": "ALTA",
                "is_completed": False,
                "created_at": "2025-11-04T10:00:00",
                "updated_at": "2025-11-04T10:00:00",
                "metadata": {
                    "comments_count": 0,
                    "attachments_count": 0,
                    "last_activity": None
                }
            }
        }
    )

class TaskDelete(BaseModel):
    """Schema for task deletion requests.
    
    Includes validation and documentation for the deletion process.
    """
    id: int = Field(
        ...,
        description="ID of the task to delete",
        gt=0,
        example=1,
        title="Task ID to Delete"
    )
    confirm: bool = Field(
        ...,
        description="Confirmation flag to prevent accidental deletions",
        example=True,
        title="Deletion Confirmation"
    )

class TaskMove(BaseModel):
    """Schema for moving tasks between tables.
    
    Used when a task needs to be moved to a different table/column.
    """
    task_id: int = Field(
        ...,
        description="ID of the task to move",
        gt=0,
        example=1,
        title="Task ID"
    )
    target_table_id: int = Field(
        ...,
        description="ID of the destination table",
        gt=0,
        example=2,
        title="Target Table ID"
    )
    new_position: Optional[int] = Field(
        None,
        description="Optional position in the target table",
        ge=0,
        example=0,
        title="New Position"
    )

# Update forward references for nested models
TaskRead.model_rebuild()