"""
Task CRUD Operations Module

This module provides database operations for task management, including:
- Creating, reading, updating, and deleting tasks
- Searching and filtering by various parameters
- Task assignment and reassignment
- Moving tasks between tables
- Generating task statistics
"""
from sqlalchemy import or_, desc, asc
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Optional, Dict, Any

from app.db.models.task_model import Task as TaskModel
from app.schemas import task_schema
from app.utils.logger import get_logger

# Configure logger with appropriate context
logger = get_logger(__name__)

def get_tasks(
    db: Session,
    skip: int = 0,
    limit: int = 10,
    board_id: Optional[int] = None,
    table_id: Optional[int] = None,
    assigned_id: Optional[int] = None,
    priority: Optional[task_schema.PriorityEnum] = None,
    is_completed: Optional[bool] = None,
    search: Optional[str] = None,
    sort_by: str = "created_at",
    sort_desc: bool = True
) -> tuple:
    """
    Retrieve a paginated list of tasks with comprehensive filtering and sorting options.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return
        board_id: Filter by board ID
        table_id: Filter by table ID
        assigned_id: Filter by assigned user ID
        priority: Filter by priority level
        is_completed: Filter by completion status
        search: Search in title and description
        sort_by: Field to sort by (created_at, due_date, priority)
        sort_desc: Sort in descending order if True

    Returns:
        Tuple containing:
            - List of matching Task objects
            - Response message
            - HTTP status code
    """
    query = db.query(TaskModel)
    
    # Apply filters
    if board_id:
        query = query.filter(TaskModel.board_id == board_id)
    if table_id:
        query = query.filter(TaskModel.table_id == table_id)
    if assigned_id:
        query = query.filter(TaskModel.assigned_id == assigned_id)
    if priority:
        query = query.filter(TaskModel.priority == priority)
    if is_completed is not None:
        query = query.filter(TaskModel.is_completed == is_completed)
    if search:
        search_filter = or_(
            TaskModel.title.ilike(f"%{search}%"),
            TaskModel.description.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)
    
    # Apply sorting
    if sort_by in ["created_at", "due_date", "priority"]:
        sort_column = getattr(TaskModel, sort_by)
        query = query.order_by(desc(sort_column) if sort_desc else asc(sort_column))
    
    total = query.count()
    tasks = query.offset(skip).limit(limit).all()
    
    logger.info(
        f"Retrieved {len(tasks)} tasks (total={total}) with filters: "
        f"board_id={board_id}, table_id={table_id}, is_completed={is_completed}, "
        f"priority={priority}, search='{search}'"
    )
    
    return tasks, "Tareas obtenidas correctamente", 200

def get_task(db: Session, task_id: int) -> tuple:
    """
    Retrieve a specific task by ID with full details.

    Args:
        db: Database session
        task_id: The ID of the task to retrieve

    Returns:
        Tuple containing:
            - Task object if found, otherwise None
            - Response message
            - HTTP status code
    """
    task = db.query(TaskModel).filter(TaskModel.id == task_id).first()
    
    if task is None:
        logger.warning(f"Task not found: id={task_id}")
        return None, "No se encontró esta tarea", 404
    
    logger.info(f"Retrieved task: id={task_id}, title='{task.title}'")
    
    return task, "Tarea obtenida correctamente", 200

def get_tasks_by_title(
    db: Session,
    title: str,
    exact_match: bool = False
) -> List[TaskModel]:
    """
    Search for tasks by title, supporting both exact and partial matches.

    Args:
        db: Database session
        title: Title to search for
        exact_match: If True, only return exact matches

    Returns:
        Tuple containing:
            - Task object if found, otherwise None
            - Response message
            - HTTP status code
    """
    if exact_match:
        tasks = db.query(TaskModel).filter(TaskModel.title == title).all()
        logger.info(f"Searching for tasks with exact title: '{title}'")
    else:
        tasks = db.query(TaskModel).filter(TaskModel.title.ilike(f"%{title}%")).all()
        logger.info(f"Searching for tasks with title containing: '{title}'")
    
    logger.info(f"Found {len(tasks)} matching tasks")
    
    return tasks, f"{len(tasks)} tareas encontradas", 200

def get_tasks_by_table(
    db: Session,
    table_id: int,
    skip: int = 0,
    limit: int = 50,
    include_completed: bool = True
) -> tuple:
    """
    Get all tasks in a specific table/column.

    Args:
        db: Database session
        table_id: ID of the table to get tasks from
        skip: Number of records to skip
        limit: Maximum number of records to return
        include_completed: Whether to include completed tasks

    Returns:
        Tuple containing:
            - List of Task objects in the specified table
            - Response message
            - HTTP status code
    """
    query = db.query(TaskModel).filter(TaskModel.table_id == table_id)
    
    if not include_completed:
        query = query.filter(TaskModel.is_completed == False)
    
    tasks = query.offset(skip).limit(limit).all()
    
    logger.info(f"Retrieved {len(tasks)} tasks from table_id={table_id}")
    
    return tasks, "Tareas obtenidas correctamente", 200

def create_task(
    db: Session,
    task_data: task_schema.TaskCreate,
    creator_id: int
) -> tuple:
    """
    Create a new task with full validation and metadata.

    Args:
        db: Database session
        task_data: Task creation data
        creator_id: ID of the user creating the task

    Returns:
        Tuple containing:
            - Created Task object
            - Response message
            - HTTP status code
    """
    task = TaskModel(
        title=task_data.title,
        description=task_data.description,
        priority=task_data.priority,
        is_completed=task_data.is_completed,
        due_date=task_data.due_date,
        table_id=task_data.table_id,
        assigned_id=task_data.assigned_id,
        # creator_id=creator_id,
    )

    db.add(task)
    db.commit()
    db.refresh(task)
    
    logger.info(
        f"Created task: id={task.id}, title='{task.title}', "
        f"table_id={task.table_id}, creator_id={creator_id}"
    )
    
    return task, "Tarea creada correctamente", 201

def update_task(
    db: Session,
    task_id: int,
    task_data: task_schema.TaskUpdate,
    current_user_id: int
) -> tuple:
    """
    Update task with change tracking and validation.

    Args:
        db: Database session
        task_id: ID of task to update
        task_data: Updated task data
        current_user_id: ID of user performing the update

    Returns:
        Tuple containing:
            - Updated Task object if successful
            - Response message
            - HTTP status code
    """
    task, msg, status = get_task(db, task_id)
    
    if task is None:
        return None, msg, status
    
    # Track changes for logging
    changes = []
    
    # Update fields if provided
    if task_data.title is not None:
        old_title = task.title
        task.title = task_data.title
        changes.append(f"title: '{old_title}' -> '{task_data.title}'")
    
    if task_data.description is not None:
        task.description = task_data.description
        changes.append("description updated")
    
    if task_data.priority is not None:
        old_priority = task.priority
        task.priority = task_data.priority
        changes.append(f"priority: {old_priority} -> {task_data.priority}")
    
    if task_data.is_completed is not None:
        old_status = task.is_completed
        task.is_completed = task_data.is_completed
        changes.append(f"completion: {old_status} -> {task_data.is_completed}")
    
    if task_data.due_date is not None:
        old_date = task.due_date
        task.due_date = task_data.due_date
        changes.append(f"due_date: {old_date} -> {task_data.due_date}")
    
    if task_data.assigned_id is not None:
        old_assignee = task.assigned_id
        task.assigned_id = task_data.assigned_id
        changes.append(f"assigned_id: {old_assignee} -> {task_data.assigned_id}")
    
    db.commit()
    db.refresh(task)
    
    logger.info(
        f"Updated task id={task_id} by user_id={current_user_id}. "
        f"Changes: {', '.join(changes)}"
    )
    
    return task, "Tarea actualizada correctamente", 200

def delete_task(
    db: Session,
    task_id: int,
    current_user_id: int
) -> tuple:
    """
    Delete a task with proper cleanup and logging.

    Args:
        db: Database session
        task_id: ID of task to delete
        current_user_id: ID of user performing the deletion

    Returns:
        Tuple containing:
            - Deleted Task object if successful
            - Response message
            - HTTP status code
    """
    task, msg, status = get_task(db, task_id)
    
    if task is None:
        return None, msg, status

    # Record task details for logging
    task_info = {
        "id": task.id,
        "title": task.title,
        "table_id": task.table_id,
        "assigned_id": task.assigned_id
    }
    
    db.delete(task)
    db.commit()
    
    logger.info(
        f"Task deleted: id={task_id}, by user_id={current_user_id}. "
        f"Task details: {task_info}"
    )
    return task, "Tarea eliminada correctamente", 200

def move_task(
    db: Session,
    task_id: int,
    target_table_id: int,
    current_user_id: int,
    new_position: Optional[int] = None
) -> tuple:
    """
    Move a task to a different table/column.

    Args:
        db: Database session
        task_id: ID of task to move
        target_table_id: ID of destination table
        current_user_id: ID of user performing the move
        new_position: Optional position in target table

    Returns:
        Tuple containing:
            - Updated Task object if successful
            - Response message
            - HTTP status code
    """
    task, msg, status = get_task(db, task_id)
    
    if task is None:
        return None, msg, status
    
    old_table_id = task.table_id
    task.table_id = target_table_id
    
    db.commit()
    db.refresh(task)
    
    logger.info(
        f"Moved task id={task_id} from table_id={old_table_id} "
        f"to table_id={target_table_id} by user_id={current_user_id}"
    )
    
    return task, "Tarea movida correctamente", 200

def get_task_statistics(
    db: Session,
    board_id: Optional[int] = None,
    user_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Get statistics about tasks for a board or user.

    Args:
        db: Database session
        board_id: Optional board ID to filter by
        user_id: Optional user ID to filter by

    Returns:
        Tuple containing:
            - Dictionary containing various task statistics
            - Response message
            - HTTP status code
    """
    query = db.query(TaskModel)
    
    if board_id:
        query = query.filter(TaskModel.board_id == board_id)
    if user_id:
        query = query.filter(TaskModel.assigned_id == user_id)
    
    total_tasks = query.count()
    completed_tasks = query.filter(TaskModel.is_completed == True).count()
    overdue_tasks = query.filter(
        TaskModel.due_date < datetime.now(),
        TaskModel.is_completed == False
    ).count()
    
    # Get tasks by priority
    priority_counts = {
        priority.value: query.filter(TaskModel.priority == priority).count()
        for priority in task_schema.PriorityEnum
    }
    
    logger.info(
        f"Calculated task statistics for "
        f"{'board_id=' + str(board_id) if board_id else ''}"
        f"{'user_id=' + str(user_id) if user_id else ''}"
    )
    
    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_rate": (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
        "overdue_tasks": overdue_tasks,
        "priority_distribution": priority_counts,
    }