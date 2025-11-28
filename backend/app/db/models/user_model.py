from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum, JSON
from sqlalchemy.orm import relationship
from app.db.base import Base
from datetime import datetime
import enum

class UserRole(str, enum.Enum):
    """Enumeration for user roles in the system"""
    ADMIN = "Administrador"
    USER = "Usuario"
    GUEST = "Invitado"

    def __str__(self):
        return self.value

"""SQLAlchemy model for User entity in the database
    Attributes:
        id (int): Primary key, unique identifier for each user
        email (str): Email address of the user
        full_name (str): Full name of the user
        hashed_password (str): Hashed password for authentication
        is_active (bool): Status indicating if the user is active
        joined_at (datetime): Timestamp when the user joined
        updated_at (datetime): Timestamp when the user was last updated
"""
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    role = Column(String(20), default=UserRole.USER.value, nullable=False)
    
    # Timestamps
    joined_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)
    last_login = Column(DateTime, default=datetime.now, nullable=False)
    
    # Relations
    boards = relationship("Board", back_populates="owner", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="assigned") # inverse relation
    board_memberships = relationship("BoardCollaborator", back_populates="user", cascade="all, delete-orphan")