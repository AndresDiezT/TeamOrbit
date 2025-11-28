"""
Board Schema Module

This module defines the Pydantic models for board-related operations in the API.
It includes schemas for creating, reading, updating, and deleting boards,
as well as relationship representations with users, tables, and collaborators.

The board is a central entity that represents a project or workspace where users
can organize their tasks in different tables (columns).
"""
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, validator
from typing import Optional, List, Dict
from app.schemas.table_schema import TableRead
from app.schemas.user_schema import UserRead

class BoardBase(BaseModel):
    """Base schema for board operations with common fields.
    
    This class serves as the foundation for other board-related schemas,
    containing the essential fields that are common across different operations.
    """
    name: str = Field(
        ...,
        description="Name of the board",
        min_length=3,
        max_length=100,
        example="GrupoCos",
        title="Board Name"
    )
    description: Optional[str] = Field(
        None,
        description="Detailed description of the board and its purpose",
        max_length=1024,
        example="Tablero de mi equipo de trabajo para gestionar proyectos y tareas",
        title="Board Description"
    )

    @validator('name')
    def validate_name(cls, v):
        """Validate that the board name meets requirements."""
        if not v.strip():
            raise ValueError("El nombre no puede estar vacio o con espacios en blanco")
        if len(v.strip()) < 3:
            raise ValueError("El nombre debe tener al menos 3 caracteres")
        return v.strip()

class BoardCreate(BoardBase):
    """Schema for creating a new board.
    
    Inherits all fields from BoardBase and includes additional validation.
    Used when creating new board instances in the system.
    """
    class Config:
        json_schema_extra = {
            "example": {
                "name": "Project Alpha",
                "description": "Main project management board for Team Alpha",
                "owner_id": 1
            }
        }
    
class BoardUpdate(BaseModel):
    """Schema for updating an existing board.
    
    All fields are optional to allow partial updates.
    Includes validation to ensure updates maintain data integrity.
    """
    name: Optional[str] = Field(
        None,
        description="New name for the board",
        min_length=3,
        max_length=100,
        example="GrupoCos - 2024",
        title="Updated Board Name"
    )
    description: Optional[str] = Field(
        None,
        description="Updated description of the board",
        max_length=1024,
        example="Tablero actualizado del equipo de trabajo",
        title="Updated Board Description"
    )

    @validator('name')
    def validate_name(cls, v):
        """Validate the updated name if provided."""
        if v is not None:
            if not v.strip():
                raise ValueError("El nombre no puede estar vacio o con espacios en blanco")
            if len(v.strip()) < 3:
                raise ValueError("El nombre debe tener al menos 3 caracteres")
            return v.strip()
        return v

class BoardCollaboratorRead(BaseModel):
    id: int
    role: str
    added_at: datetime
    user: UserRead
    
    model_config = ConfigDict(from_attributes=True)

class BoardRead(BoardBase):
    """Schema for reading board data.
    
    Includes all base fields plus additional read-only fields and relationships.
    Used for retrieving complete board information including associated data.
    """
    id: int = Field(
        ...,
        description="Unique identifier for the board",
        gt=0,
        example=1,
        title="Board ID"
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp when the board was created",
        title="Creation Timestamp"
    )
    updated_at: datetime = Field(
        ...,
        description="Timestamp when the board was last updated",
        title="Last Update Timestamp"
    )
    tables: List[TableRead] = Field(
        default=[],
        description="List of tables (columns) in this board",
        title="Board Tables"
    )
    owner: Optional[UserRead] = Field(
        None,
        description="Details of the board owner",
        title="Board Owner"
    )
    collaborators: List[BoardCollaboratorRead] = Field(
        default=[],
        description="List of users collaborating on this board",
        title="Board Collaborators"
    )
    statistics: Dict = Field(
        default_factory=lambda: {
            "total_tasks": 0,
            "completed_tasks": 0,
            "total_tables": 0
        },
        description="Statistical information about the board",
        title="Board Statistics"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "name": "Project Alpha",
                "description": "Main project board",
                "owner_id": 1,
                "created_at": "2025-11-04T10:00:00",
                "updated_at": "2025-11-04T10:00:00",
                "tables": [],
                "statistics": {
                    "total_tasks": 0,
                    "completed_tasks": 0,
                    "total_tables": 0
                }
            }
        }
    )

class BoardDelete(BaseModel):
    """Schema for board deletion requests.
    
    Includes validation and documentation for the deletion process.
    """
    id: int = Field(
        ...,
        description="ID of the board to delete",
        gt=0,
        example=1,
        title="Board ID to Delete"
    )
    confirm: bool = Field(
        ...,
        description="Confirmation flag to prevent accidental deletions",
        example=True,
        title="Deletion Confirmation"
    )

class BoardCollaborator(BaseModel):
    """Schema for managing board collaborators.
    
    Used for adding or removing users as collaborators on a board.
    """
    board_id: int = Field(
        ...,
        description="ID of the board",
        gt=0,
        example=1,
        title="Board ID"
    )
    user_id: int = Field(
        ...,
        description="ID of the user to add/remove as collaborator",
        gt=0,
        example=2,
        title="User ID"
    )

# Update forward references for nested models
BoardRead.model_rebuild()