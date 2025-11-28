from sqlalchemy import String, Integer, Column, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.db.base import Base
from datetime import datetime

"""SQLAlchemy model for Table entity in the database
    Attributes:
        id (int): Primary key, unique identifier for each table
        name (str): Name of the table
        order (int): Integer position of the table
        created_at (datetime): Timestamp when the table was created
        updated_at (datetime): Timestamp when the table was last updated
"""
class BoardTable(Base):
    __tablename__ = "tables"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    order = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)
    
    # Relations
    board_id = Column(Integer, ForeignKey("boards.id"), nullable=False)
    board = relationship("Board", back_populates="tables")
    tasks = relationship("Task", back_populates="table", cascade="all, delete-orphan")