"""
Database models initialization module.
This module imports and exports all database models to provide a single point of access.
The import order is important to handle SQLAlchemy model dependencies correctly.
"""

# Import models in dependency order
from app.db.models.user_model import User  # Base user model
from app.db.models.board_model import Board  # Board depends on User
from app.db.models.table_model import BoardTable  # Table depends on Board
from app.db.models.task_model import Task  # Task depends on Table and User
from app.db.models.board_collaborator_model import BoardCollaborator  # Depends on User and Board

# Export all models
__all__ = [
    "User",
    "Board", 
    "BoardTable",
    "Task",
    "BoardCollaborator"
]