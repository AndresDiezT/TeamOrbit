from sqlalchemy import Column, Integer, ForeignKey, DateTime, func, String
from sqlalchemy.orm import relationship
from app.db.base import Base
import enum

"""Enum for Task Priority Levels
    Attributes:
        LOW (str): Low priority
        MEDIUM (str): Medium priority
        HIGH (str): High priority
"""
class RoleEnum(str, enum.Enum):
    ADMIN = "Administrador"
    EDITOR = "Editor"
    VIEWER = "Espectador"

    def __str__(self):
        return self.value

"""SQLAlchemy model for Board_collaborator entity in the database
    Attributes:
        id (int): Primary key, unique identifier for each Board_collaborator
        role (str): Name of the Board_collaborator
        added_at (datetime): Timestamp when the Board_collaborator was created
"""
class BoardCollaborator(Base):
    __tablename__ = "board_collaborators"

    id = Column(Integer, primary_key=True, index=True)
    role = Column(String(20), default=RoleEnum.EDITOR.value, nullable=False)
    added_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relations
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    user = relationship("User", back_populates="board_memberships")
    board_id = Column(Integer, ForeignKey("boards.id", ondelete="CASCADE"))
    board = relationship("Board", back_populates="collaborators")
    
    def __repr__(self):
        return f"<BoardCollaborator board_id={self.board_id} user_id={self.user_id} role={self.role}>"
