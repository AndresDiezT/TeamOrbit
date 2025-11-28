"""
Table Endpoints Module

This module handles all table-related HTTP endpoints including:
- Table CRUD operations
- Table reordering
- Statistics tracking
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from typing import List, Optional

from app.db.session import SessionLocal
from app.db.crud import table_crud
from app.schemas import table_schema
from app.core.deps import get_current_user

from app.utils.helper import build_response
from app.utils.logger import get_logger

# Configure logger with appropriate context
logger = get_logger(__name__)

# Router configuration
router = APIRouter(
    prefix="/tables",
    tags=["Tables"],
    responses={404: {"description": "Tabla no encontrada"}},
)

# Database session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/board/{board_id}", response_model=List[table_schema.TableRead])
async def list_board_tables(
    board_id: int,
    skip: int = 0,
    limit: int = 50,
    include_tasks: bool = True,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    List all tables in a board.
    
    Args:
        board_id: ID of the board to list tables from
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        include_tasks: Whether to include task data
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        List of table objects
    """
    request.state.context = f"Listing tables for board ID={board_id}"
    try:
        result, msg, status = table_crud.get_tables(db, board_id, skip, limit, include_tasks)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error en list_board_tables | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.get("/{table_id}", response_model=table_schema.TableRead)
async def get_table(
    table_id: int,
    include_tasks: bool = True,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Get details of a specific table.
    
    Args:
        table_id: ID of the table to retrieve
        include_tasks: Whether to include task data
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Table object if found and accessible
    """
    request.state.context = f"Retrieving table ID={table_id}"
    try:
        result, msg, status = table_crud.get_table(db, table_id, include_tasks)

        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in get_table | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.post("/", response_model=table_schema.TableRead, status_code=201)
async def create_table(
    table_data: table_schema.TableCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Create a new table.
    
    Args:
        table: Table creation data
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Newly created table object
    """
    request.state.context = f"Creating table '{table_data.name}'"
    try:
        result, msg, status = table_crud.create_table(db, table_data, current_user.id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in create_table | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.post("/{table_id}/reorder", response_model=table_schema.TableReorder)
async def reorder_table(
    table_id: int,
    new_order: int,
    board_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Change the order/position of a table in a board.
    
    Args:
        table_id: ID of the table to reorder
        board_id: ID of the board containing the table
        new_order: New position for the table
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Reordered table object
    """
    request.state.context = f"Reordering table ID={table_id}"
    try:
        result, msg, status = table_crud.reorder_table(db, table_id, new_order, board_id, current_user.id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in reorder_table | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.put("/{table_id}", response_model=table_schema.TableRead)
async def update_table(
    table_id: int,
    table_data: table_schema.TableUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Update an existing table.
    
    Args:
        table_id: ID of the table to update
        table: Updated table data
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Updated table object
    """
    request.state.context = f"Updating table ID={table_id}"
    try:
        result, msg, status = table_crud.update_table(db, table_id, table_data, current_user.id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in update_table | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.delete("/{table_id}", response_model=table_schema.TableRead)
async def delete_table(
    table_id: int,
    move_tasks_to: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Delete a table.
    
    Args:
        table_id: ID of the table to delete
        move_tasks_to: Optional ID of table to move tasks to
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Deleted table object
    """
    request.state.context = f"Deleting table ID={table_id}"
    try:
        result, msg, status = table_crud.delete_table(db, table_id, current_user.id, move_tasks_to)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in delete_table | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.get("/{table_id}/statistics", response_model=dict)
async def get_table_statistics(
    table_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Get statistics for a table.
    
    Args:
        table_id: ID of the table
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Dictionary containing table statistics
    """
    request.state.context = f"Getting statistics for table ID={table_id}"
    try:
        stats = table_crud.get_table_statistics(db, table_id)
        
        return build_response(data=stats)
    except Exception as e:
        logger.error(f"Error in get_table_statistics | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)