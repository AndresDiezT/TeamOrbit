"""
Authentication Dependencies Module

This module provides FastAPI dependencies for authentication and authorization.
It includes functions to get the current user, verify admin status,
and handle token-based authentication.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.session import SessionLocal
from app.db.crud import user_crud
from app.utils.logger import get_logger

# Configure logger with appropriate context
logger = get_logger(__name__)

# OAuth2 scheme for token handling
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/users/login")

def get_db():
    """Database session dependency."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """
    Get the current authenticated user from the token.
    
    Args:
        token: JWT token from request
        db: Database session
    
    Returns:
        User: Current authenticated user
        
    Raises:
        HTTPException: If token is invalid or user not found
    """
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        token_data = decode_token(token)
        logger.warning(f"this is token data: {token_data}")
        if token_data is None:
            logger.warning("Token data is None")
            raise credentials_exception
    except JWTError as e:
        logger.error(f"JWTError: {str(e)}")
        raise credentials_exception
        
    user, _, _ = user_crud.get_user(db, user_id=token_data.user_id)
    logger.error(f"User {user} found")
    if not user:
        logger.error(f"User with ID {token_data.user_id} not found in database")
        raise credentials_exception
    
    if not user.is_active:
        logger.warning(f"User {user.id} is not active")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo"
        )
    
    return user


async def get_current_admin_user(
    current_user = Depends(get_current_user)
):
    """
    Verify that the current user is an admin.
    
    Args:
        current_user: User from get_current_user dependency
        
    Returns:
        User: Current admin user
        
    Raises:
        HTTPException: If user is not an admin
    """
    logger.warning(f"Founded {current_user.role} get_current_admin")
    if current_user.role != "Administrador":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requieren privilegios de administrador"
        )
    return current_user