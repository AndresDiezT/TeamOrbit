"""
Table CRUD Operations Module

This module provides database operations for table/column management, including:
- Table creation and updates
- Position/order management
- Task organization
- Statistics and activity tracking
- Security and audit logging
"""
from sqlalchemy import asc, func
from sqlalchemy.orm import Session, noload, joinedload
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any

from app.db.models.table_model import BoardTable as TableModel
from app.db.models.task_model import Task as TaskModel
from app.schemas import table_schema
from app.utils.logger import get_logger

# Configure logger with appropriate context
logger = get_logger(__name__)

def get_tables(
    db: Session,
    board_id: int,
    skip: int = 0,
    limit: int = 50,
    include_tasks: bool = True
) -> tuple:
    """
    Retrieve a paginated list of users with optional filters.

    Args:
        db: Database session
        board_id: ID of the board to get tables from
        skip: Number of records to skip
        limit: Maximum number of records to return
        include_tasks: Whether to include tasks in response

    Returns:
        Tuple containing:
            - List of matching Table objects
            - Response message
            - HTTP status code
    """
    query = db.query(TableModel).filter(TableModel.board_id == board_id)
    
    # Always order by position
    query = query.order_by(asc(TableModel.order))
    
    if include_tasks:
        query = query.options(joinedload(TableModel.tasks))
    else:
        query = query.options(noload(TableModel.tasks))
    
    tables = query.offset(skip).limit(limit).all()
    
    logger.info(
        f"Retrieved {len(tables)} tables from board_id={board_id}, "
        f"include_tasks={include_tasks}"
    )
    
    return tables, "Tablas obtenidas correctamente", 200

def get_table(
    db: Session,
    table_id: int,
    include_tasks: bool = True
) -> tuple:
    """
    Retrieve a specific table by ID.

    Args:
        db: Database session
        table_id: The ID of the table to retrieve
        include_tasks: Whether to include tasks in response

    Returns:
        Tuple containing:
            - Table object if found, otherwise None
            - Response message
            - HTTP status code
    """
    query = db.query(TableModel).filter(TableModel.id == table_id)
    
    if not include_tasks:
        query = query.options(noload(TableModel.tasks))
    
    table = query.first()
    
    if table is None:
        logger.warning(f"Table not found: id={table_id}")
        return None, "No se encontro la tabla", 404
    
    logger.info(f"Retrieved table: id={table_id}, name='{table.name}'")    
    
    return table, "Tabla obtenida correctamente", 200

def create_table(
    db: Session,
    table_data: table_schema.TableCreate,
    current_user_id: int
) -> tuple:
    """
    Create a new table in a board.

    Args:
        db: Database session
        table_data: Table creation data
        current_user_id: ID of user creating the table

    Returns:
        Tuple containing:
            - Created Table object
            - Response message
            - HTTP status code
    """
    # Get max order in the board (if no rows, scalar() returns None)
    max_order = db.query(func.max(TableModel.order)).filter(
        TableModel.board_id == table_data.board_id
    ).scalar()
    
    if max_order is None:
        max_order = -1
    
    table = TableModel(
        name=table_data.name,
        order=max_order + 1,
        board_id=table_data.board_id,
    )
    
    db.add(table)
    db.commit()
    db.refresh(table)
    
    logger.info(
        f"Created table: id={table.id}, name='{table.name}', "
        f"board_id={table_data.board_id}, by user_id={current_user_id}"
    )
    
    return table, "Tabla creada correctamente", 201

def update_table(
    db: Session,
    table_id: int,
    table_data: table_schema.TableUpdate,
    current_user_id: int
) -> tuple:
    """
    Update table with change tracking.

    Args:
        db: Database session
        table_id: ID of table to update
        table_data: Updated table data
        current_user_id: ID of user performing the update

    Returns:
        Tuple containing:
            - Updated Task object if successful
            - Response message
            - HTTP status code
    """
    table, msg, status = get_table(db, table_id)
    
    if table is None:
        return None, msg, status
    
    # Track changes for logging
    changes = []
    
    if table_data.name is not None:
        old_name = table.name
        table.name = table_data.name
        changes.append(f"name: '{old_name}' -> '{table_data.name}'")
    
    db.commit()
    db.refresh(table)
    
    logger.info(
        f"Updated table id={table_id} by user_id={current_user_id}. "
        f"Changes: {', '.join(changes)}"
    )
    
    return table, "Tabla actualizada correctamente", 200

def delete_table(
    db: Session,
    table_id: int,
    current_user_id: int,
    move_tasks_to: Optional[int] = None
) -> tuple:
    """
    Delete a table with optional task relocation.

    Args:
        db: Database session
        table_id: ID of table to delete
        current_user_id: ID of user performing the deletion
        move_tasks_to: Optional ID of table to move tasks to

    Returns:
        Tuple containing:
            - Deleted Table object if successful
            - Response message
            - HTTP status code
    """
    table, msg, status = get_table(db, table_id)
    
    if not table:
        return None, msg, status

    # If moving tasks, validate target table
    if move_tasks_to:
        target_table = get_table(db, move_tasks_to)
        if not target_table:
            return None, "La tabla destino para mover la tarea no se encontro", 404
        
        # Move tasks to target table
        for task in table.tasks:
            task.table_id = move_tasks_to
            task.updated_at = datetime.utcnow()
    
    # Record table details for logging
    table_info = {
        "id": table.id,
        "name": table.name,
        "board_id": table.board_id,
        "task_count": len(table.tasks)
    }
    
    # Delete table
    db.delete(table)
    db.commit()
    
    logger.info(
        f"Table deleted: id={table_id}, by user_id={current_user_id}. "
        f"Table details: {table_info}. "
        f"Tasks moved to: {move_tasks_to if move_tasks_to else 'deleted'}"
    )
    
    return table, "Tabla eliminada correctamente", 200

def reorder_table(
    db: Session,
    table_id: int,
    new_order: int,
    board_id: int,
    current_user_id: int
) -> tuple:
    """
    Change the position of a table in a board.

    Args:
        db: Database session
        table_id: ID of table to move
        new_order: New position for the table
        board_id: ID of the board containing the table
        current_user_id: ID of user performing the reorder

    Returns:
        Tuple containing:
            - Updated Table object if successful
            - Response message
            - HTTP status code
    """
    table, msg, status = get_table(db, table_id)
    
    if not table:
        return None, msg, status
    
    if table.board_id != board_id:
        logger.warning(f"Table-board mismatch: table_id={table_id} does not belong to board_id={board_id}")
        return None, "La tabla no pertenece al tablero especificado", 400
    
    old_order = table.order
    
    # Update orders of other tables
    if new_order > old_order:
        # Moving forward - decrease order of tables in between
        db.query(TableModel).filter(
            TableModel.board_id == board_id,
            TableModel.order <= new_order,
            TableModel.order > old_order
        ).update(
            {TableModel.order: TableModel.order - 1}
        )
    else:
        # Moving backward - increase order of tables in between
        db.query(TableModel).filter(
            TableModel.board_id == board_id,
            TableModel.order >= new_order,
            TableModel.order < old_order
        ).update(
            {TableModel.order: TableModel.order + 1}
        )
    
    # Update table's order
    table.order = new_order

    db.commit()
    db.refresh(table)
    
    logger.info(
        f"Reordered table id={table_id} from position {old_order} to "
        f"{new_order} by user_id={current_user_id}"
    )
    
    return table, "Tabla reordenada correctamente", 200

def get_table_statistics(db: Session, table_id: int) -> Dict[str, Any]:
    """
    Get comprehensive statistics for a table.

    Args:
        db: Database session
        table_id: ID of the table

    Returns:
        Tuple containing:
            - Dictionary containing various table statistics
            - Response message
            - HTTP status code
    """
    table, msg, status = get_table(db, table_id)
    
    if not table:
        return None, msg, status
    
    total_tasks = len(table.tasks)
    completed_tasks = len([t for t in table.tasks if t.is_completed])
    
    # Calculate average completion time
    completion_times = []
    for task in table.tasks:
        if task.is_completed and task.created_at and task.updated_at:
            completion_time = (task.updated_at - task.created_at).total_seconds()
            completion_times.append(completion_time)
    
    avg_completion_time = (
        sum(completion_times) / len(completion_times)
        if completion_times else None
    )
    
    # Count tasks created this week
    now = datetime.now()
    week_start = now - timedelta(days=now.weekday())
    tasks_this_week = len([
        t for t in table.tasks
        if t.created_at and t.created_at >= week_start
    ])
    
    logger.info(f"Calculated statistics for table: id={table_id}")
    
    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_rate": (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
        "average_completion_time": avg_completion_time,
        "tasks_this_week": tasks_this_week,
        "last_activity": table.updated_at
    }