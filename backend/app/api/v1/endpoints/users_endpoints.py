"""
User Endpoints Module

This module handles all user-related HTTP endpoints including:
- User CRUD operations
- Authentication and authorization
- Profile management
- Statistics tracking
"""
from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List, Optional, Dict
from datetime import timedelta

from app.db.session import SessionLocal
from app.db.crud import user_crud
from app.schemas import user_schema
from app.core.deps import get_current_user, get_current_admin_user
from app.core.security import create_access_token

from app.utils.helper import build_response
from app.utils.logger import get_logger

# Configure logger with appropriate context
logger = get_logger(__name__)

# Router configuration
router = APIRouter(
    prefix="/users",
    tags=["Users"],
    responses={404: {"description": "Usuario no encontrado"}},
)

# Database session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=List[user_schema.UserRead])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    is_active: bool = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    List all users with optional search.
    
    Args:
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        search: Optional search term for filtering
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        List of user objects
    """
    request.state.context = "Listing all users"
    try:
        result, msg, status = user_crud.get_users(db, skip=skip, limit=limit, is_active=is_active, search=search)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in list_users | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.get("/{user_id}", response_model=user_schema.UserRead)
async def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Get details of a specific user.
    
    Args:
        user_id: ID of the user to retrieve
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        User object if found
    """
    request.state.context = f"Retrieving user with ID={user_id}"
    try:
        result, msg, status = user_crud.get_user(db, user_id=user_id)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in get_user | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)


@router.post("/register", response_model=user_schema.UserRead, status_code=201)
async def register_user(
    user_data: user_schema.UserCreate,
    db: Session = Depends(get_db),
    request: Request = None
):
    """
    Create a new user.
    
    Args:
        user: User creation data
        db: Database session
        request: FastAPI request object
    
    Returns:
        Newly created user object
    """
    request.state.context = f"Creating user with email='{user_data.email}'"
    try:
        result, msg, status = user_crud.create_user(db, user_data)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in create_user | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.post("/login")
async def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
    request: Request = None
):
    """
    Authenticate user and return access token.
    
    Args:
        form_data: OAuth2 form data (username/email + password)
        db: Database session
        request: FastAPI request object
    
    Returns:
        Access token
    """
    request.state.context = f"Login attempt for email='{form_data.username}'"
    try:
        result, msg, status = user_crud.authenticate_user(db, email=form_data.username, password=form_data.password)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)
        
        user = result
        
        # Crear token JWT
        access_token_expires = timedelta(minutes=60)
        access_token = create_access_token(
            data={"sub": str(user.id), "email": user.email},
            expires_delta=access_token_expires
        )

        # Actualizar last_login
        user_crud.update_user_last_login(db, user.id)

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user_schema.UserRead.model_validate(user)
        }
    except Exception as e:
        logger.error(f"Error in login_user | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.put("/{user_id}", response_model=user_schema.UserRead)
async def update_user(
    user_id: int,
    user_data: user_schema.UserUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Update an existing user.
    
    Args:
        user_id: ID of the user to update
        user: Updated user data
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Updated user object
    """
    request.state.context = f"Updating user with ID={user_id}"
    try:
        result, msg, status = user_crud.update_user(db, user_id, user_data, current_user=current_user)
        
        if not result:
            return build_response(success=False, message=msg, status_code=status)

        return build_response(data=result, message=msg, status_code=status)
    except Exception as e:
        logger.error(f"Error in update_user | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.patch("/{user_id}/toggle")
async def toggle_user_status(
    user_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
    request: Request = None
):
    """
    Toggle the 'is_active' status of a user.
    If active → deactivate
    If inactive → activate
    """
    request.state.context = f"Toggling user active status for ID={user_id}"

    try:
        # Obtener el usuario
        user, msg, status = user_crud.get_user(db, user_id)

        if not user:
            return build_response(success=False, message=msg, status_code=status)

        # Cambiar el estado
        new_state = not user.is_active
        user.is_active = new_state

        db.commit()
        db.refresh(user)

        return build_response(
            data={
                "user_id": user.id,
                "new_status": "active" if new_state else "inactive",
                "is_active": new_state
            },
            message=f"Usuario {'activado' if new_state else 'desactivado'} exitosamente.",
            status_code=200
        )
    except Exception as e:
        logger.error(f"Error in toggle_user_status | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)

@router.put("/{user_id}/role")
async def change_user_role(
    user_id: int,
    role_data: user_schema.ChangeUserRole,
    db: Session = Depends(get_db),
    admin_user = Depends(get_current_user),
    request: Request = None
):
    """
    Change the role of a user.
    
    Args:
        user_id: ID of the user whose role will be changed
        role_data: New role information (e.g., 'ADMIN' or 'USER')
        db: Database session
        current_user: Currently authenticated user (must be admin)
        request: FastAPI request object
    
    Returns:
        Updated user with the new role.
    """
    request.state.context = f"Changing role of user ID={user_id} to '{role_data.role}'"
    try:
        result, message, status = user_crud.change_user_role(db, user_id, new_role=role_data.role, admin_user=admin_user)

        if not result:
            return build_response(success=False, message=message, status_code=status)
        
        return build_response(data=result, message=message, status_code=status)
    except Exception as e:
        logger.error(f"Error in change_user_role | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)
    
@router.put("/{user_id}/toggle-active")
async def toggle_user_active(
    user_id: int,
    db: Session = Depends(get_db),
    admin_user = Depends(get_current_user),
    request: Request = None
):
    """
    Toggle user's active status (activate or deactivate).
    
    Args:
        user_id: ID of the user to toggle active status
        db: Database session
        current_user: Currently authenticated user
        request: FastAPI request object
    
    Returns:
        Updated user object with new active status
    """
    request.state.context = f"Toggling active status for user ID={user_id}"
    try:
        result, message, status = user_crud.toggle_user_active(db, user_id, admin_user=admin_user)

        if not result:
            return build_response(success=False, message=message, status_code=status)
        
        return build_response(data=result, message=message, status_code=status)
    except Exception as e:
        logger.error(f"Error in toggle_user_active | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)
    
@router.get("/analytics/statistics")
async def get_user_statistics(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Get user statistics for charts
    """
    try:
        # Get all users
        users, _, _ = user_crud.get_users(db, skip=0, limit=10000)
        
        if not users:
            return build_response(
                data={
                    "total_users": 0,
                    "active_users": 0,
                    "inactive_users": 0,
                    "users_by_role": {},
                    "users_by_month": []
                }
            )
        
        # Calculate statistics
        total = len(users)
        active = sum(1 for u in users if u.is_active)
        inactive = total - active
        
        # Users by role
        roles = {}
        for user in users:
            role = user.role or "USER"
            roles[role] = roles.get(role, 0) + 1
        
        # Users by month (last 12 months)
        monthly_data = {}
        for user in users:
            if user.joined_at:
                month_key = user.joined_at.strftime("%Y-%m")
                monthly_data[month_key] = monthly_data.get(month_key, 0) + 1
        
        # Sort by month
        sorted_months = sorted(monthly_data.items())[-12:]
        
        return build_response(
            data={
                "total_users": total,
                "active_users": active,
                "inactive_users": inactive,
                "users_by_role": roles,
                "users_by_month": [
                    {"month": month, "count": count}
                    for month, count in sorted_months
                ]
            }
        )
        
    except Exception as e:
        logger.error(f"Error getting statistics: {str(e)}")
        return build_response(
            success=False,
            message=f"Error al obtener estadísticas: {str(e)}",
            status_code=500
        )