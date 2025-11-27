"""
User Schema Module

This module defines the Pydantic models for user-related operations in the API.
It includes schemas for user registration, authentication, profile management,
and relationship representations with boards and tasks.

Users are the core entities of the system, representing individuals who can
create boards, manage tasks, and collaborate with others.
"""
from datetime import datetime
from typing import Optional, Dict
from pydantic import BaseModel, ConfigDict, Field, validator, EmailStr, SecretStr
from enum import Enum

class UserRole(str, Enum):
    """Enumeration for user roles in the system"""
    ADMIN = "Administrador"
    USER = "Usuario"
    GUEST = "Invitado"

class UserBase(BaseModel):
    """Base schema for user operations with common fields.
    
    This class serves as the foundation for other user-related schemas,
    containing the essential fields that are common across different operations.
    """
    email: EmailStr = Field(
        ...,
        description="User's email address for login and notifications",
        example="usuario@example.com",
        title="Email Address"
    )
    full_name: str = Field(
        ...,
        description="User's full name",
        max_length=255,
        min_length=2,
        example="Andres Diez Tuberquia",
        title="Full Name"
    )
    
    @validator("email")
    def validate_email(cls, v):
        if not v or "@" not in v:
            raise ValueError("El correo electrónico es obligatorio y debe tener un formato válido.")
        dominio = v.split("@")[-1]
        if "." not in dominio:
            raise ValueError("El correo electrónico no tiene un dominio válido (por ejemplo, usuario@example.com).")
        return v

    @validator('full_name')
    def validate_full_name(cls, v):
        """Validate that the full name meets requirements."""
        if not v.strip():
            raise ValueError("El nombre no puede estar vacio o con espacios en blanco")
        if len(v.strip()) < 2:
            raise ValueError("El nombre debe tener al menos 2 caracteres")
        return v.strip()

class UserCreate(UserBase):
    """Schema for creating a new user.
    
    Includes password field and additional validation for user registration.
    """
    password: SecretStr = Field(
        ...,
        description="User's password (will be hashed)",
        min_length=8,
        max_length=100,
        title="Password"
    )
    
    @validator('password')
    def validate_password(cls, v):
        """Validate password complexity requirements."""
        password = v.get_secret_value()
        if len(password) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres")
        if not any(c.isupper() for c in password):
            raise ValueError("La contraseña debe contener al menos un letra mayuscula")
        if not any(c.islower() for c in password):
            raise ValueError("La contraseña debe contener al menos una letra minuscula")
        if not any(c.isdigit() for c in password):
            raise ValueError("La contraseña debe contener al menos un numero")
        return v

    model_config = ConfigDict(
        exclude={"password"},
        json_schema_extra={
            "example": {
                "email": "user@example.com",
                "full_name": "Andres Diez Tuberquia",
                "password": "SecurePass123"
            }
        }
    )
    
class UserCreateExcel(UserBase):
    """Schema for creating a new user.
    
    Includes password field and additional validation for user registration.
    """
    password: SecretStr = Field(
        ...,
        description="User's password (will be hashed)",
        min_length=8,
        max_length=100,
        title="Password"
    )
    
    role: UserRole = Field(
        default=UserRole.USER,
        description="User's role in the system",
        title="User Role"
    )
    
    @validator('password')
    def validate_password(cls, v):
        """Validate password complexity requirements."""
        password = v.get_secret_value()
        if len(password) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres")
        if not any(c.isupper() for c in password):
            raise ValueError("La contraseña debe contener al menos un letra mayuscula")
        if not any(c.islower() for c in password):
            raise ValueError("La contraseña debe contener al menos una letra minuscula")
        if not any(c.isdigit() for c in password):
            raise ValueError("La contraseña debe contener al menos un numero")
        return v
    
    @validator("role", pre=True, always=True)
    def validate_role(cls, v):
        v = str(v).strip().capitalize()
        roles_validos = ["Administrador", "Usuario"]

        if v not in roles_validos:
            raise ValueError(f"Rol inválido: '{v}'. Debe ser uno de {', '.join(roles_validos)}.")
        
        return v

class UserUpdate(BaseModel):
    """Schema for updating an existing user.
    
    All fields are optional to allow partial updates.
    Includes validation to ensure updates maintain data integrity.
    """
    email: Optional[EmailStr] = Field(
        None,
        description="New email address",
        example="nuevoemail@example.com",
        title="Updated Email"
    )
    full_name: Optional[str] = Field(
        None,
        description="New full name",
        max_length=255,
        min_length=2,
        example="Andres Diez Tuberquia",
        title="Updated Full Name"
    )
    password: Optional[SecretStr] = Field(
        None,
        description="New password (will be hashed)",
        min_length=8,
        max_length=100,
        title="Updated Password"
    )
    current_password: Optional[SecretStr] = Field(
        None,
        description="Current password (required for security-sensitive changes)",
        title="Current Password"
    )

    @validator('full_name')
    def validate_full_name(cls, v):
        """Validate the updated full name if provided."""
        if v is not None:
            if not v.strip():
                raise ValueError("El nombre no puede estar vacio o con espacios en blanco")
            if len(v.strip()) < 2:
                raise ValueError("El nombre debe tener al menos 2 caracteres")
            return v.strip()
        return v

    @validator('password')
    def validate_password(cls, v):
        """Validate the updated password if provided."""
        if v is not None:
            password = v.get_secret_value()
            if len(password) < 8:
                raise ValueError("La contraseña debe tener al menos 8 caracteres")
            if not any(c.isupper() for c in password):
                raise ValueError("La contraseña debe contener al menos un letra mayuscula")
            if not any(c.islower() for c in password):
                raise ValueError("La contraseña debe contener al menos una letra minuscula")
            if not any(c.isdigit() for c in password):
                raise ValueError("La contraseña debe contener al menos un numero")
        return v

class UserRead(BaseModel):
    """Schema for reading user data.
    
    Includes user information but excludes sensitive data.
    Used for retrieving user profiles and user-related information.
    """
    id: int = Field(
        ...,
        description="Unique identifier for the user",
        gt=0,
        example=1,
        title="User ID"
    )
    email: EmailStr = Field(
        ...,
        description="User's email address",
        example="usuario@example.com",
        title="Email Address"
    )
    full_name: str = Field(
        ...,
        description="User's full name",
        example="Andres Diez Tuberquia",
        title="Full Name"
    )
    role: UserRole = Field(
        default=UserRole.USER,
        description="User's role in the system",
        title="User Role"
    )
    is_active: bool = Field(
        ...,
        description="Whether the user account is active",
        title="Account Status"
    )
    joined_at: datetime = Field(
        ...,
        description="When the user joined the system",
        title="Join Date"
    )
    updated_at: datetime = Field(
        ...,
        description="When the user profile was last updated",
        title="Last Update"
    )
    statistics: Dict = Field(
        default_factory=lambda: {
            "total_boards": 0,
            "total_tasks": 0,
            "completed_tasks": 0
        },
        description="User activity statistics",
        title="User Statistics"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "email": "user@example.com",
                "full_name": "John Doe",
                "role": "user",
                "is_active": True,
                "joined_at": "2025-11-04T10:00:00",
                "updated_at": "2025-11-04T10:00:00",
                "statistics": {
                    "total_boards": 0,
                    "total_tasks": 0,
                    "completed_tasks": 0
                }
            }
        }
    )

class UserDelete(BaseModel):
    """Schema for user deletion requests.
    
    Includes validation and security measures for account deletion.
    """
    id: int = Field(
        ...,
        description="ID of the user to delete",
        gt=0,
        example=1,
        title="User ID to Delete"
    )
    password: SecretStr = Field(
        ...,
        description="Current password to confirm deletion",
        title="Password Confirmation"
    )
    confirm_text: str = Field(
        ...,
        description="Text confirmation for deletion ('ELIMINAR')",
        example="ELIMINAR",
        title="Deletion Confirmation Text"
    )

    @validator('confirm_text')
    def validate_confirm_text(cls, v):
        """Validate the deletion confirmation text."""
        if v != "ELIMINAR":
            raise ValueError("La confirmación debe ser exactamente 'ELIMINAR'")
        return v

class UserLogin(BaseModel):
    """Schema for user login requests."""
    email: EmailStr = Field(
        ...,
        description="User's email address",
        example="usuario@example.com",
        title="Email Address"
    )
    password: SecretStr = Field(
        ...,
        description="User's password",
        title="Password"
    )

class UserPasswordReset(BaseModel):
    """Schema for password reset requests."""
    email: EmailStr = Field(
        ...,
        description="Email address for password reset",
        example="usuario@example.com",
        title="Email Address"
    )

class UserPasswordChange(BaseModel):
    """Schema for password change requests."""
    current_password: SecretStr = Field(
        ...,
        description="Current password",
        title="Current Password"
    )
    new_password: SecretStr = Field(
        ...,
        description="New password",
        min_length=8,
        title="New Password"
    )
    confirm_password: SecretStr = Field(
        ...,
        description="Confirm new password",
        title="Confirm New Password"
    )

    @validator('new_password')
    def validate_new_password(cls, v):
        """Validate the new password complexity."""
        password = v.get_secret_value()
        if len(password) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres")
        if not any(c.isupper() for c in password):
            raise ValueError("La contraseña debe contener al menos un letra mayuscula")
        if not any(c.islower() for c in password):
            raise ValueError("La contraseña debe contener al menos una letra minuscula")
        if not any(c.isdigit() for c in password):
            raise ValueError("La contraseña debe contener al menos un numero")
        return v

    @validator('confirm_password')
    def passwords_match(cls, v, values, **kwargs):
        """Validate that password confirmation matches."""
        if 'new_password' in values and v.get_secret_value() != values['new_password'].get_secret_value():
            raise ValueError("Passwords do not match")
        return v

class ChangeUserRole(BaseModel):
    role: UserRole

# Update forward references for nested models
UserRead.model_rebuild()