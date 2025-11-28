from sqlalchemy import String, Integer, Column, Boolean, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.db.base import Base
from datetime import datetime
import enum

"""Enum for Task Priority Levels
    Attributes:
        LOW (str): Low priority
        MEDIUM (str): Medium priority
        HIGH (str): High priority
"""
class PriorityEnum(str, enum.Enum):
    LOW = "Bajo"
    MEDIUM = "Medio"
    HIGH = "Alto"

    def __str__(self):
        return self.value

"""SQLAlchemy model for Task entity in the database
    Attributes:
        id (int): Primary key, unique identifier for each task
        title (str): Title of the task
        description (str): Detailed description of the task
        is_completed (bool): Status indicating if the task is completed
        created_at (datetime): Timestamp when the task was created
        updated_at (datetime): Timestamp when the task was last updated
        due_date (datetime): Expiration date for the task
"""
class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(String(1024), nullable=True)
    priority = Column(String(10), default=PriorityEnum.MEDIUM.value, nullable=False)
    is_completed = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)
    due_date = Column(DateTime, nullable=True) # expiration date for the task
    
    # Relations
    table_id = Column(Integer, ForeignKey("tables.id", ondelete="CASCADE"))
    table = relationship("BoardTable", back_populates="tasks")
    assigned_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    assigned = relationship("User", back_populates="tasks")