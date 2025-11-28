"""
User CRUD Operations Module

This module provides database operations for user management, including:
- Retrieval, creation, update, and deletion of users
- Authentication and role management
- Account activation and deactivation
- User activity statistics calculation
"""
from sqlalchemy import or_
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Optional, Dict, Any

from app.db.models.user_model import User as UserModel
from app.schemas import user_schema
from app.utils.logger import get_logger
from app.core.security import get_password_hash, verify_password

# Configure logger with appropriate context
logger = get_logger(__name__)

def get_users(
    db: Session,
    skip: int = 0,
    limit: int = 10,
    role: Optional[user_schema.UserRole] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None
) -> tuple:
    """
    Retrieve a paginated list of users with optional filters.

    Args:
        db: Database session
        skip: Number of records to skip
        limit: Maximum number of records to return
        role: Filter by user role
        is_active: Filter by active status
        search: Search in email and full_name fields

    Returns:
        Tuple containing:
            - List of matching User objects
            - Response message
            - HTTP status code
    """
    query = db.query(UserModel)
    
    # Apply filters if provided
    if role:
        query = query.filter(UserModel.role == role)
    if is_active is not None:
        query = query.filter(UserModel.is_active == is_active)
    if search:
        search_filter = or_(
            UserModel.email.ilike(f"%{search}%"),
            UserModel.full_name.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)
    
    total = query.count()
    users = query.offset(skip).limit(limit).all()
    
    logger.info(
        f"Retrieved {len(users)} users (total={total}) with filters: "
        f"role={role}, is_active={is_active}, search='{search}'"
    )
    
    return users, "Usuarios obtenidos correctamente", 200

def get_user(
    db: Session,
    user_id: int,
    include_statistics: bool = False
) -> tuple:
    """
    Retrieve a specific user by ID with full details.

    Args:
        db: Database session
        user_id: The ID of the user to retrieve
        include_statistics: Whether to calculate and include statistics

    Returns:
        Tuple containing:
            - User object if found, otherwise None
            - Response message
            - HTTP status code
    """
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    
    if user is None:
        logger.warning(f"User not found: id={user_id}")
        return None, "No se encontro este usuario", 404
    
    if include_statistics:
        # Calculate statistics only when needed
        # These will be picked up by the UserRead schema's statistics field
        user.calculated_statistics = calculate_user_statistics(db, user_id)
    
    logger.info(f"Retrieved user: id={user_id}, email='{user.email}'")    
    
    return user, "Usuario obtenido correctamente", 200

def get_user_by_email(db: Session, email: str) -> tuple:
    """
    Retrieve a user by their email address.

    Args:
        db: Database session
        email: Email address to search for

    Returns:
        Tuple containing:
            - User object if found, otherwise None
            - Response message
            - HTTP status code
    """
    user = db.query(UserModel).filter(UserModel.email == email).first()
    
    if user is None:
        logger.warning(f"No user found with email: '{email}'")
        return None, f"No se encontro este usuario con el correo {email}", 404
    
    logger.info(f"Retrieved user by email: '{email}'")
    
    return user, "Usuario encontrado", 200

def create_user(db: Session, user_data: user_schema.UserCreate) -> tuple:
    """
    Create a new user with proper password hashing.

    Args:
        db: Database session
        user_data: User creation data including password

    Returns:
        Tuple containing:
            - Created User object
            - Response message
            - HTTP status code
    """
    # Check for existing user with same email
    existing_user, _, _ = get_user_by_email(db, user_data.email)
    
    if existing_user:
        logger.error(f"Attempt to create user with existing email: '{user_data.email}'")
        return None, f"El usuario con el correo {user_data.email} ya se encuentra registrado", 400
    
    # Create user with hashed password
    hashed_password = get_password_hash(user_data.password.get_secret_value())
    user = UserModel(
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=hashed_password,
        role=user_schema.UserRole.USER
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    logger.info(f"Created new user: id={user.id}, email='{user.email}'")
    
    return user, "Usuario creado exitosamente", 201

def authenticate_user(db: Session, email: str, password: str) -> tuple:
    """
    Authenticate a user by email and password.

    Args:
        db: Database session
        email: User's email
        password: Plain text password to verify

    Returns:
        Tuple containing:
            - Authenticated User object if valid
            - Response message
            - HTTP status code
    """
    user, msg, status = get_user_by_email(db, email)
    
    if user is None:
        return None, msg, status
    
    if not verify_password(password, user.hashed_password):
        logger.warning(f"Authentication failed: invalid password for user '{email}'")
        return None, "Las credenciales son incorrectas", 401
    
    if not user.is_active:
        logger.warning(f"Authentication failed: inactive user '{email}'")
        return None, "Este usuario esta inactivo, comunicate a soporte si deseas reactivarlo", 403
    
    logger.info(f"Successful authentication for user: '{email}'")
    
    return user, "Autenticación exitosa", 200

def update_user(
    db: Session,
    user_id: int,
    user_data: user_schema.UserUpdate,
    current_user: UserModel
) -> tuple:
    """
    Update user information with security checks.

    Args:
        db: Database session
        user_id: ID of user to update
        user_data: Updated user data
        current_user: User performing the update

    Returns:
        Tuple containing:
            - Updated User object if successful
            - Response message
            - HTTP status code
    """
    user, msg, status = get_user(db, user_id)
    
    if user is None:
        return None, msg, status
    
    # Security checks
    if current_user.id != user_id and current_user.role != user_schema.UserRole.ADMIN:
        logger.warning(f"Unauthorized update attempt by user {current_user.id} for user {user_id}")
        return None, "No estas autorizado para actualizar este usuario", 403
    
    # Handle email update
    if user_data.email and user_data.email != user.email:
        if get_user_by_email(db, user_data.email):
            return None, "Este correo electronico ya esta registrado", 400
        user.email = user_data.email
    
    # Update other fields if provided
    if user_data.full_name:
        user.full_name = user_data.full_name
    
    # Handle password update with security check
    if user_data.password:
        if not user_data.current_password:
            return None, "Se require la contraseña actual", 400
        if not verify_password(user_data.current_password.get_secret_value(), user.hashed_password):
            return None, "Contraseña actual incorrecta", 400
        user.hashed_password = get_password_hash(user_data.password.get_secret_value())
    
    user.updated_at = datetime.now()
    
    db.commit()
    db.refresh(user)
    
    logger.info(f"Updated user: id={user_id}")
    
    return user, "Usuario actualizado correctamente", 200

def delete_user(
    db: Session,
    user_id: int,
    current_user: UserModel,
    delete_data: user_schema.UserDelete
) -> tuple:
    """
    Delete a user with security validation.

    Args:
        db: Database session
        user_id: ID of user to delete
        current_user: User requesting the deletion
        delete_data: Deletion confirmation data

    Returns:
        Tuple containing:
            - Deleted User object if successful
            - Response message
            - HTTP status code
    """
    user, msg, status = get_user(db, user_id)
    
    if user is None:
        return None, msg, status
    
    # Security checks
    if current_user.id != user_id and current_user.role != user_schema.UserRole.ADMIN:
        logger.warning(f"Unauthorized deletion attempt by user {current_user.id} for user {user_id}")
        return None, "No estas autorizado para eliminar este usuario", 403
    
    # Verify password for deletion
    if not verify_password(delete_data.password.get_secret_value(), user.hashed_password):
        logger.warning(f"Failed deletion attempt for user {user_id} - incorrect password")
        return None, "Contraseña incorrecta", 400
    
    db.delete(user)
    db.commit()
    
    logger.info(f"Deleted user: id={user_id}")
    
    return user, "Usuario eliminado correctamente", 200

def update_user_last_login(db: Session, user_id: int) -> tuple:
    """
    Update user's last login timestamp.

    Args:
        db: Database session
        user_id: ID of user to update
    
    Returns:
        Tuple containing:
            - Updated User Object if successfully
            - Response message
            - HTTP status code
    """
    user, msg, status = get_user(db, user_id)
    
    if user is None:
        return None, msg, status
    
    user.last_login = datetime.now()
    db.commit()
    logger.info(f"Updated last login for user: id={user_id}")
    
    return user, "Último acceso actualizado", 200

def change_user_role(
    db: Session,
    user_id: int,
    new_role: user_schema.UserRole,
    admin_user: UserModel
) -> tuple:
    """
    Change a user's role (admin only can perform this action).

    Args:
        db: Database session
        user_id: ID of user to update
        new_role: New role to assign
        admin_user: Admin user making the change

    Returns:
        Tuple containing:
            - Updated User object if successful
            - Response message
            - HTTP status code
    """
    if admin_user.role != user_schema.UserRole.ADMIN:
        logger.warning(f"Non-admin user {admin_user.id} attempted to change role for user {user_id}")
        return None, "Solo administradores pueden cambiar el role del usuario", 403

    user, msg, status = get_user(db, user_id)
    
    if user is None:
        return None, msg, status

    old_role = user.role
    user.role = new_role
    user.updated_at = datetime.now()

    db.commit()
    db.refresh(user)
    
    logger.info(
        f"Changed role for user {user_id} from {old_role} to {new_role} "
        f"by admin {admin_user.id}"
    )
    
    return user, "Rol del usuario actualizado", 200

def toggle_user_active(
    db: Session,
    user_id: int,
    admin_user: UserModel,
    reason: Optional[str] = None
) -> tuple:
    """
    Toggle a user's active status (activate or deactivate). Only admins can perform this.

    Args:
        db: Database session
        user_id: ID of the user to toggle
        admin_user: Admin performing the action
        reason: Optional reason for toggling

    Returns:
        Tuple containing:
            - Updated User object if successful
            - Response message
            - HTTP status code
    """
    if admin_user.role != user_schema.UserRole.ADMIN:
        logger.warning(f"Non-admin user {admin_user.id} attempted to deactivate user {user_id}")
        return None, "Solo los administradores pueden activar o desactivar usuarios", 403

    user, msg, status = get_user(db, user_id)
    
    if user is None:
        return None, msg, status

    user.is_active = not user.is_active
    user.updated_at = datetime.now()

    db.commit()
    db.refresh(user)
    
    action = "activado" if user.is_active else "desactivado"
    
    logger.info(f"Admin {admin_user.id} {action} user {user_id}. Reason: {reason or 'No specified'}")
    
    return user, f"Usuario {action} correctamente", 200

def calculate_user_statistics(db: Session, user_id: int) -> Dict[str, int]:
    """
    Calculate user's activity statistics dynamically.

    Args:
        db: Database session
        user_id: ID of user to calculate statistics for

    Returns:
        Tuple containing:
            -  Dictionary containing calculated statistics
            - Response message
            - HTTP status code
    """
    user, _, _ = get_user(db, user_id)
    
    if user is None:
        return {
            "total_boards": 0,
            "total_tasks": 0,
            "completed_tasks": 0
        }
        
    total_boards = len(user.boards)
    
    # Count tasks from all boards where user is owner or collaborator
    total_tasks = 0
    completed_tasks = 0
    
    # Tasks from owned boards
    for board in user.boards:
        for table in board.tables:
            total_tasks += len(table.tasks)
            completed_tasks += sum(1 for task in table.tasks if task.is_completed)
            
    # Tasks from boards where user is collaborator
    for membership in user.board_memberships:
        board = membership.board
        for table in board.tables:
            total_tasks += len(table.tasks)
            completed_tasks += sum(1 for task in table.tasks if task.is_completed)
            
    return {
        "total_boards": total_boards,
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks
    }