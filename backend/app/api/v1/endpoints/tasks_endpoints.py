"""
Task Endpoints Module

This module handles all task-related HTTP endpoints including:
- Task CRUD operations
- Task moving between tables
- Task status updates
- Statistics tracking
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from typing import List, Optional

from app.db.session import SessionLocal
from app.db.crud import task_crud, table_crud
from app.schemas import task_schema
from app.core.deps import get_current_user

from app.utils.helper import build_response
from app.utils.logger import get_logger

# Configure logger with appropriate context
logger = get_logger(__name__)

# Router configuration
router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
    responses={404: {"description": "Tarea no encontrada"}},
)

# Database session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/", response_model=List[task_schema.TaskRead])
async def list_tasks(
    skip: int = 0,
    limit: int = 100,
    table_id: Optional[int] = None,
    board_id: Optional[int] = None,
    assigned_id: Optional[int] = None,
    priority: Optional[task_schema.PriorityEnum] = None,
    is_completed: Optional[bool] = None,
    search: Optional[str] = None,
    sort_by: str = "created_at",
    sort_desc: bool = True,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    List tasks with optional filtering.
    
    Args:
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        table_id: Optional table ID to filter tasks
        board_id: Optional board ID to filter tasks
        assigned_id: Optional user ID assigned to the task
        priority: Optional priority level to filter tasks
        is_completed: Optional completion status filter
        search: Optional search text for title/description
        sort_by: Field to sort results by (default: created_at)
        sort_desc: Whether to sort descending (default: True)
        db: Database session
        current_user: Authenticated user
        request: FastAPI request object
    
    Returns:
        List of task objects
    """
    request.state.context = f"Listing tasks (table={table_id}, board={board_id})"
    try:
        result, msg, status = task_crud.get_tasks(db, skip, limit, board_id, table_id, assigned_id, priority, is_completed, search, sort_by, sort_desc)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in list_tasks | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.get("/{task_id}", response_model=task_schema.TaskRead)
async def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Get details of a specific task.
    
    Args:
        task_id: ID of the task to retrieve
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Task object if found
    """
    request.state.context = f"Retrieving task with ID={task_id}"
    try:
        result, msg, status = task_crud.get_task(db, task_id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in get_task | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.post("/", response_model=task_schema.TaskRead, status_code=201)
async def create_task(
    task_data: task_schema.TaskCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Create a new task.
    
    Args:
        task: Task creation data
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Newly created task object
    """
    request.state.context = f"Creating task with title='{task_data.title}'"
    try:
        result, msg, status = task_crud.create_task(db, task_data, creator_id=current_user.id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in create_task | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.put("/{task_id}", response_model=task_schema.TaskRead)
async def update_task(
    task_id: int,
    task_data: task_schema.TaskUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Update a task.
    
    Args:
        task_id: ID of the task to update
        task: Updated task data
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Updated task object
    """
    request.state.context = f"Updating task with ID={task_id}"
    try:
        result, msg, status = task_crud.update_task(db, task_id, task_data, current_user_id=current_user.id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in update_task | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.delete("/{task_id}", response_model=task_schema.TaskRead)
async def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Delete a task.
    
    Args:
        task_id: ID of the task to delete
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Deleted task object
    """
    request.state.context = f"Deleting task with ID={task_id}"
    try:
        result, msg, status = task_crud.delete_task(db, task_id, current_user_id=current_user.id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in delete_task | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)