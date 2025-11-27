"""
Security Utilities Module

This module provides security-related utilities for:
- Password hashing and verification using Passlib (bcrypt)
- JWT access and refresh token generation
- Token decoding and validation
- User authentication helpers

It ensures secure user authentication and password management.
"""
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import ValidationError
from app.schemas.token_schema import TokenData  # optional if you have this schema
from app.core.config import settings
from app.utils.logger import get_logger

# Configure logger with appropriate context
logger = get_logger(__name__)

# Initialize password hashing context using bcrypt
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# JWT settings
SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS = settings.REFRESH_TOKEN_EXPIRE_DAYS

# ----------------------------
# PASSWORD HASHING
# ----------------------------
def get_password_hash(password: str) -> str:
    """
    Hash a plain text password using bcrypt.

    Args:
        password (str): Plain text password

    Returns:
        str: Hashed password
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify that a plain password matches its hashed version.

    Args:
        plain_password (str): User's plain text password
        hashed_password (str): Hashed password from database

    Returns:
        bool: True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)

# ----------------------------
# JWT TOKEN GENERATION
# ----------------------------
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Generate a JWT access token with an expiration time.

    Args:
        data (dict): Data to encode in the token (e.g., user_id, email)
        expires_delta (timedelta, optional): Custom expiration period

    Returns:
        str: Encoded JWT token
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: dict) -> str:
    """
    Generate a JWT refresh token.

    Args:
        data (dict): Data to encode (usually user_id or email)

    Returns:
        str: Encoded JWT refresh token
    """
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = {**data, "exp": expire, "type": "refresh"}
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# ----------------------------
# TOKEN VALIDATION
# ----------------------------
def decode_token(token: str) -> Optional[TokenData]:
    """
    Decode and validate a JWT token.

    Args:
        token (str): Encoded JWT token

    Returns:
        TokenData: Decoded token data if valid, None otherwise
    """
    
    logger.info(f"=== Starting token decode ===")
    logger.info(f"Token (first 30 chars): {token[:30]}...")
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        sub = payload.get("sub")
        email = payload.get("email")
        exp = payload.get("exp")
        token_type = payload.get("type", "access")
        
        if sub is None:
            logger.error("✗ Token validation FAILED: 'sub' field is missing")
            return None
            
        token_data = TokenData(
            user_id=int(sub),
            email=email,
            exp=exp,
            type=token_type
        )
        
        logger.info(f"✓ Token validated successfully for user_id={token_data.user_id}")
        
        return token_data
        
    except jwt.ExpiredSignatureError:
        logger.warning("✗ Token has expired")
        return None
    except JWTError as e:
        logger.error(f"✗ JWTError: {str(e)}")
        return None
    except ValidationError as e:
        logger.error(f"✗ ValidationError: {str(e)}")
        return None
    except ValueError as e:
        logger.error(f"✗ ValueError converting sub to int: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"✗ Unexpected error: {type(e).__name__} - {str(e)}")
        return None