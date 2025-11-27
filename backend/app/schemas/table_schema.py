"""
Table Schema Module

This module defines the Pydantic models for table-related operations in the API.
It includes schemas for creating, reading, updating, and deleting tables,
as well as relationship representations with boards and tasks.

Tables (or columns) are fundamental organizational units within boards,
representing different stages or categories in a workflow (e.g., "To Do",
"In Progress", "Done").
"""
from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel, Field, ConfigDict, validator
from app.schemas.task_schema import TaskRead

class TableBase(BaseModel):
    """Base schema for table operations with common fields.
    
    This class serves as the foundation for other table-related schemas,
    containing the essential fields that are common across different operations.
    """
    name: str = Field(
        ...,
        description="Name of the table/column",
        max_length=100,
        min_length=1,
        example="To Do",
        title="Table Name"
    )
    order: int = Field(
        default=0,
        description="Position of the table in the board (for ordering)",
        ge=0,
        example=1,
        title="Table Order"
    )
    board_id: int = Field(
        ...,
        description="ID of the board this table belongs to",
        gt=0,
        example=1,
        title="Board ID"
    )

    @validator('name')
    def validate_name(cls, v):
        """Validate that the table name meets requirements."""
        if not v.strip():
            raise ValueError("El nombre no puede estar vacio o con espacios en blanco")
        return v.strip()

class TableCreate(TableBase):
    """Schema for creating a new table.
    
    Inherits all fields from TableBase and includes additional validation.
    Used when creating new table instances in the system.
    """
    class Config:
        json_schema_extra = {
            "example": {
                "name": "To Do",
                "order": 0,
                "board_id": 1,
            }
        }

class TableUpdate(BaseModel):
    """Schema for updating an existing table.
    
    All fields are optional to allow partial updates.
    Includes validation to ensure updates maintain data integrity.
    """
    name: Optional[str] = Field(
        None,
        description="New name for the table",
        max_length=100,
        min_length=1,
        example="En progreso",
        title="Updated Table Name"
    )
    order: Optional[int] = Field(
        None,
        description="New position of the table in the board",
        ge=0,
        example=2,
        title="Updated Order"
    )

    @validator('name')
    def validate_name(cls, v):
        """Validate the updated name if provided."""
        if v is not None:
            if not v.strip():
                raise ValueError("El nombre no puede estar vacio o con espacios en blanco")
            return v.strip()
        return v

class TableRead(TableBase):
    """Schema for reading table data.
    
    Includes all base fields plus additional read-only fields and relationships.
    Used for retrieving complete table information including associated data.
    """
    id: int = Field(
        ...,
        description="Unique identifier for the table",
        gt=0,
        example=1,
        title="Table ID"
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp when the table was created",
        title="Creation Timestamp"
    )
    updated_at: datetime = Field(
        ...,
        description="Timestamp when the table was last updated",
        title="Last Update Timestamp"
    )
    tasks: List[TaskRead] = Field(
        default=[],
        description="List of tasks in this table",
        title="Table Tasks"
    )
    statistics: Dict = Field(
        default_factory=lambda: {
            "total_tasks": 0,
            "completed_tasks": 0,
            "average_completion_time": None,
            "tasks_this_week": 0
        },
        description="Statistical information about the table",
        title="Table Statistics"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "name": "To Do",
                "order": 0,
                "board_id": 1,
                "created_at": "2025-11-04T10:00:00",
                "updated_at": "2025-11-04T10:00:00",
                "tasks": [],
                "statistics": {
                    "total_tasks": 0,
                    "completed_tasks": 0,
                    "average_completion_time": None,
                    "tasks_this_week": 0
                }
            }
        }
    )

class TableDelete(BaseModel):
    """Schema for table deletion requests.
    
    Includes validation and documentation for the deletion process.
    """
    id: int = Field(
        ...,
        description="ID of the table to delete",
        gt=0,
        example=1,
        title="Table ID to Delete"
    )
    confirm: bool = Field(
        ...,
        description="Confirmation flag to prevent accidental deletions",
        example=True,
        title="Deletion Confirmation"
    )
    move_tasks: Optional[int] = Field(
        None,
        description="ID of the table to move existing tasks to (if any)",
        gt=0,
        example=2,
        title="Move Tasks To"
    )

class TableReorder(BaseModel):
    """Schema for reordering tables within a board.
    
    Used when tables need to be reordered within their parent board.
    """
    table_id: int = Field(
        ...,
        description="ID of the table to reorder",
        gt=0,
        example=1,
        title="Table ID"
    )
    new_order: int = Field(
        ...,
        description="New position for the table",
        ge=0,
        example=2,
        title="New Position"
    )
    board_id: int = Field(
        ...,
        description="ID of the board containing the table",
        gt=0,
        example=1,
        title="Board ID"
    )

    @validator('new_order')
    def validate_new_order(cls, v):
        """Validate that the new order is non-negative."""
        if v < 0:
            raise ValueError("el nuevo orden no debe ser un numero negativo")
        return v

# Update forward references for nested models
TableRead.model_rebuild()