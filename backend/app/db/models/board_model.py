from sqlalchemy import String, Integer, Column, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.db.base import Base
from datetime import datetime

"""SQLAlchemy model for Board entity in the database
    Attributes:
        id (int): Primary key, unique identifier for each board
        name (str): Name of the board
        description (str): Detailed description of the board
        created_at (datetime): Timestamp when the task was created
        updated_at (datetime): Timestamp when the task was last updated
        owner_id (int): foreign key with user
"""
class Board(Base):
    __tablename__ = "boards"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(String(1024), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)

    # Relations
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    owner = relationship("User", back_populates="boards")
    tables = relationship("BoardTable", back_populates="board", cascade="all, delete-orphan")
    collaborators = relationship("BoardCollaborator", back_populates="board", cascade="all, delete-orphan")