"""
Board Endpoints Module

This module handles all board-related HTTP endpoints including:
- Board CRUD operations
- Collaborator management
- Statistics and activity tracking
"""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from typing import List, Optional

from app.db.session import SessionLocal
from app.db.crud import board_crud
from app.schemas import board_schema
from app.core.deps import get_current_user

from app.utils.helper import build_response
from app.utils.logger import get_logger

# Configure logger with appropriate context
logger = get_logger(__name__)

# Router configuration
router = APIRouter(
    prefix="/boards",
    tags=["Boards"],
    responses={404: {"description": "Tablero no encontrado"}},
)

# Database session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/", response_model=List[board_schema.BoardRead])
async def list_boards(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
    user_id: Optional[int] = None,
    search: str = None,
    include_shared: bool = False,
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    List all boards accessible to the current user.
    
    Args:
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        include_tables: Whether to include table data
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        List of board objects
    """
    request.state.context = "Listing accessible boards"
    try:
        result, msg, status = board_crud.get_boards(db, skip, limit, user_id, search, include_shared)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)
        
        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error en list_boards | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.get("/{board_id}", response_model=board_schema.BoardRead)
async def get_board(
    board_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Get details of a specific board.
    
    Args:
        board_id: ID of the board to retrieve
        include_tables: Whether to include table data
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Board object if found and accessible
    """
    request.state.context = f"Retrieving board ID={board_id}"
    try:
        result, msg, status = board_crud.get_board(db=db, board_id=board_id, user_id=user_id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)
        
        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in get_board | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)


@router.post("/", response_model=board_schema.BoardRead, status_code=201)
async def create_board(
    board_data: board_schema.BoardCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Create a new board.
    
    Args:
        board: Board creation data
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Newly created board object
    """
    request.state.context = f"Creating board '{board_data.name}'"
    try:
        result, msg, status = board_crud.create_board(db, board_data, owner_id=current_user.id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)
        
        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in create_board | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.put("/{board_id}", response_model=board_schema.BoardRead)
async def update_board(
    board_id: int,
    board_data: board_schema.BoardUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Update an existing board.
    
    Args:
        board_id: ID of the board to update
        board: Updated board data
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Updated board object
    """
    request.state.context = f"Updating board ID={board_id}"
    try:
        result, msg, status = board_crud.update_board(db, board_id, board_data, current_user_id=current_user.id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)
        
        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in update_board | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.delete("/{board_id}", response_model=board_schema.BoardRead)
async def delete_board(
    board_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Delete a board.
    
    Args:
        board_id: ID of the board to delete
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Deleted board object
    """
    request.state.context = f"Deleting board ID={board_id}"
    try:
        result, msg, status = board_crud.delete_board(db, board_id, current_user_id=current_user.id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)
        
        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in delete_board | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.post("/{board_id}/collaborators", response_model=board_schema.BoardRead)
async def add_collaborator(
    board_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Add a collaborator to a board.
    
    Args:
        board_id: ID of the board
        collaborator_data: Collaborator details to add
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Updated board object
    """
    request.state.context = f"Adding collaborator to board ID={board_id}"
    try:
        result, msg, status = board_crud.add_collaborator(db, board_id, user_id, current_user.id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in add_collaborator | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)
    
@router.delete("/{board_id}/collaborators/{user_id}", response_model=board_schema.BoardRead)
async def remove_collaborator(
    board_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Remove a collaborator from a board.
    
    Args:
        board_id: ID of the board
        user_id: ID of the collaborator to remove
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Updated board object
    """
    request.state.context = f"Removing collaborator from board ID={board_id}"
    try:
        result, msg, status = board_crud.remove_collaborator(db, board_id, user_id, current_user_id=current_user.id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)
        
        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in remove_collaborator | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.get("/{board_id}/statistics", response_model=dict)
async def get_board_statistics(
    board_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Get statistics for a board.
    
    Args:
        board_id: ID of the board
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Dictionary containing board statistics
    """
    request.state.context = f"Getting statistics for board ID={board_id}"
    try:
        result, msg, status = board_crud.get_board_statistics(db, board_id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)
        
        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in get_board_statistics | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)