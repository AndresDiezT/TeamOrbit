"""
Board CRUD Operations Module

This module provides database operations for board management, including:
- Board creation and updates
- Collaborator management
- Board search and filtering
- Statistics and activity tracking
- Security and audit logging
"""
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload
from datetime import datetime
from typing import Optional, Dict, Any

from app.db.models.board_model import Board as BoardModel
from app.db.models.board_collaborator_model import BoardCollaborator as CollaboratorModel
from app.schemas import board_schema
from app.utils.logger import get_logger

# Configure logger with appropriate context
logger = get_logger(__name__)

def get_boards(
    db: Session,
    skip: int = 0,
    limit: int = 10,
    user_id: Optional[int] = None,
    search: Optional[str] = None,
    include_shared: bool = True
) -> tuple:
    """
    Retrieve a paginated list of users with optional filters.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return
        user_id: Filter by owner ID
        search: Search in name and description
        include_shared: Include boards shared with the user

    Returns:
        Tuple containing:
            - List of matching Board objects
            - Response message
            - HTTP status code
    """
    query = db.query(BoardModel)
    
    if user_id:
        if include_shared:
            # Include boards where user is owner or collaborator
            query = query.options(
                joinedload(BoardModel.collaborators).joinedload(CollaboratorModel.user)
            )
        else:
            # Only include boards owned by user
            query = query.filter(BoardModel.owner_id == user_id)
    
    if search:
        search_filter = or_(
            BoardModel.name.ilike(f"%{search}%"),
            BoardModel.description.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)
    
    total = query.count()
    boards = query.offset(skip).limit(limit).all()
    
    logger.info(
        f"Retrieved {len(boards)} boards (total={total}) with filters: "
        f"user_id={user_id}, include_shared={include_shared}, search='{search}'"
    )
    
    return boards, "Tableros obtenidos correctamente", 200

def get_board(
    db: Session,
    board_id: int,
    user_id: Optional[int] = None
) -> tuple:
    """
    Retrieve a specific board by ID with access control.

    Args:
        db: Database session
        board_id: The ID of the board to retrieve
        user_id: Optional user ID to verify access

    Returns:
        Tuple containing:
            - Board object if found, otherwise None
            - Response message
            - HTTP status code
    """
    board = (
        db.query(BoardModel)
        .options(
            joinedload(BoardModel.owner),
            joinedload(BoardModel.tables),
            joinedload(BoardModel.collaborators).joinedload(CollaboratorModel.user)
        )
        .filter(BoardModel.id == board_id)
        .first()
    )
    
    if board is None:
        logger.warning(f"Board not found: id={board_id}")
        return None, "No se encontro este tablero", 404
    
    if user_id and board.owner_id != user_id:
        # Check if user is a collaborator
        collaborator = db.query(CollaboratorModel).filter(
            CollaboratorModel.board_id == board_id,
            CollaboratorModel.user_id == user_id
        ).first()
        
        if not collaborator:
            logger.warning(f"Access denied to board {board_id} for user {user_id}")
            return None, "No eres un colaborador de este tablero", 401
    
    logger.info(f"Retrieved board: id={board_id}, name='{board.name}'")
    
    return board, "Tablero obtenido correctamente", 200

def create_board(
    db: Session,
    board_data: board_schema.BoardCreate,
    owner_id: int
) -> tuple:
    """
    Create a new board.

    Args:
        db: Database session
        board_data: Board creation data
        owner_id: ID of the user creating the board

    Returns:
        Tuple containing:
            - Created Board object
            - Response message
            - HTTP status code
    """
    board = BoardModel(
        name=board_data.name,
        description=board_data.description,
        owner_id=owner_id
    )
    
    db.add(board)
    db.commit()
    db.refresh(board)
    
    logger.info(
        f"Created board: id={board.id}, name='{board.name}', "
        f"owner_id={owner_id}"
    )
    
    return board, "Tablero creado correctamente", 201

def update_board(
    db: Session,
    board_id: int,
    board_data: board_schema.BoardUpdate,
    current_user_id: int
) -> tuple:
    """
    Update board with access control.

    Args:
        db: Database session
        board_id: ID of board to update
        board_data: Updated board data
        current_user_id: ID of user performing the update

    Returns:
        Tuple containing:
            - Updated Board object if successful
            - Response message
            - HTTP status code
    """
    board, msg, status = get_board(db, board_id)
    
    if board is None:
        return None, msg, status
    
    # Check if user is owner
    if board.owner_id != current_user_id:
        logger.warning(
            f"Non-owner user {current_user_id} attempted to update "
            f"board {board_id}"
        )
        return None, "Solo el dueño del tablero puede actualizarlo", 403
    
    # Track changes for logging
    changes = []
    
    if board_data.name is not None:
        old_name = board.name
        board.name = board_data.name
        changes.append(f"name: '{old_name}' -> '{board_data.name}'")
    
    if board_data.description is not None:
        board.description = board_data.description
        changes.append("description updated")
    
    db.commit()
    db.refresh(board)
    
    logger.info(
        f"Updated board id={board_id} by user_id={current_user_id}. "
        f"Changes: {', '.join(changes)}"
    )
    
    return board, "Tablero actualizado correctamente", 200

def delete_board(
    db: Session,
    board_id: int,
    current_user_id: int
) -> tuple:
    """
    Delete a board with proper cleanup and access control.

    Args:
        db: Database session
        board_id: ID of board to delete
        current_user_id: ID of user performing the deletion

    Returns:
        Tuple containing:
            - Deleted Board object if successful
            - Response message
            - HTTP status code
    """
    board, msg, status = get_board(db, board_id)
    
    if board is None:
        return None, msg, status
    
    # Check if user is owner
    if board.owner_id != current_user_id:
        logger.warning(
            f"Non-owner user {current_user_id} attempted to delete "
            f"board {board_id}"
        )
        return None, "Solo el dueño del tablero puede eliminarlo", 403
    
    # Record board details for logging
    board_info = {
        "id": board.id,
        "name": board.name,
        "owner_id": board.owner_id,
        "created_at": board.created_at
    }
    
    # Delete board and all related data
    db.delete(board)
    db.commit()
    
    logger.info(
        f"Board deleted: id={board_id}, by user_id={current_user_id}. "
        f"Board details: {board_info}"
    )
    
    return board, "Tablero eliminado correctamente", 200

def add_collaborator(
    db: Session,
    board_id: int,
    user_id: int,
    current_user_id: int
) -> tuple:
    """
    Add a collaborator to a board.

    Args:
        db: Database session
        board_id: ID of the board
        user_id: ID of user to add as collaborator
        current_user_id: ID of user performing the action

    Returns:
        Tuple containing:
            - Added Collaborator if successfully
            - Response message
            - HTTP status code
    """
    board, msg, status = get_board(db, board_id)
    
    if board is None:
        return None, msg, status
    
    # Check if user is owner
    if board.owner_id != current_user_id:
        logger.warning(
            f"Non-owner user {current_user_id} attempted to add collaborator "
            f"to board {board_id}"
        )
        return None, "Solo el dueño del tablero puede añadir colaboradores", 403
    
    # Check if user is already a collaborator
    existing = db.query(CollaboratorModel).filter(
        CollaboratorModel.board_id == board_id,
        CollaboratorModel.user_id == user_id
    ).first()
    
    if existing:
        return None, "Este usuario ya es un colaborador", 400
    
    collaborator = CollaboratorModel(
        board_id=board_id,
        user_id=user_id,
        added_at=datetime.utcnow()
    )
    
    db.add(collaborator)
    db.commit()
    db.refresh(collaborator)
    
    logger.info(
        f"Added collaborator: board_id={board_id}, user_id={user_id}, "
        f"by user_id={current_user_id}"
    )
    
    return collaborator, "Colaborador agregado correctamente", 200

def remove_collaborator(
    db: Session,
    board_id: int,
    user_id: int,
    current_user_id: int
) -> tuple:
    """
    Remove a collaborator from a board.

    Args:
        db: Database session
        board_id: ID of the board
        user_id: ID of user to remove
        current_user_id: ID of user performing the action

    Returns:
        Tuple containing:
            - Removed BoardCollaborator object if successful
            - Response message
            - HTTP status code
    """
    board, msg, status = get_board(db, board_id)
    
    if board is None:
        return None, msg, status
    
    # Check if user is owner
    if board.owner_id != current_user_id:
        logger.warning(
            f"Non-owner user {current_user_id} attempted to remove collaborator "
            f"from board {board_id}"
        )
        return None, "Solo el dueño del tablero pueden eliminar colaboradores", 403
    
    collaborator = db.query(CollaboratorModel).filter(
        CollaboratorModel.board_id == board_id,
        CollaboratorModel.user_id == user_id
    ).first()
    
    if not collaborator:
        return None, "No hay colaboradores aún", 400
    
    db.delete(collaborator)
    db.commit()
    
    logger.info(
        f"Removed collaborator: board_id={board_id}, user_id={user_id}, "
        f"by user_id={current_user_id}"
    )
    
    return collaborator, "Colaborador eliminado correctamente", 200

def get_board_statistics(db: Session, board_id: int) -> Dict[str, Any]:
    """
    Get comprehensive statistics for a board.

    Args:
        db: Database session
        board_id: ID of the board

    Returns:
        Tuple containing:
            - Dictionary containing various board statistics
            - Response message
            - HTTP status code
    """
    board, msg, status = get_board(db, board_id)
    
    if board is None:
        return None, msg, status
    
    # Get basic counts
    total_tables = len(board.tables)
    total_tasks = sum(len(table.tasks) for table in board.tables)
    completed_tasks = sum(
        len([task for task in table.tasks if task.is_completed])
        for table in board.tables
    )
    
    # Calculate completion rate
    completion_rate = (
        (completed_tasks / total_tasks * 100)
        if total_tasks > 0 else 0
    )
    
    # Get task distribution by status
    status_distribution = {}
    for table in board.tables:
        for task in table.tasks:
            status_distribution[task.status] = (
                status_distribution.get(task.status, 0) + 1
            )

    logger.info(f"Calculated statistics for board: id={board_id}")
    
    return {
        "total_tables": total_tables,
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_rate": completion_rate,
        "status_distribution": status_distribution,
        "last_activity": board.updated_at,
        "collaborator_count": len(board.collaborators)
    }