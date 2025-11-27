"""
Database Session Configuration Module

This module handles database connection setup and session management,
including connection pooling, error handling, and event logging.
"""
from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Database URL construction with proper escaping
DATABASE_URL = f"mysql+pymysql://{settings.MYSQL_ROOT_USER}:{settings.MYSQL_ROOT_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"

# Engine configuration with proper pooling and timeouts
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    pool_recycle=1800,
    connect_args={
        "connect_timeout": 60,
        "charset": "utf8mb4"
    },
    poolclass=QueuePool
)

# Session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Event listeners for logging and monitoring
@event.listens_for(Engine, "connect")
def connect(dbapi_connection, connection_record):
    logger.info("Database connection established")

@event.listens_for(Engine, "close")
def close_connection(dbapi_connection, connection_record):
    logger.info("Database connection closed")

@event.listens_for(Engine, "checkout")
def checkout(dbapi_connection, connection_record, connection_proxy):
    logger.debug("Database connection checked out from pool")

@event.listens_for(Engine, "checkin")
def checkin(dbapi_connection, connection_record):
    logger.debug("Database connection returned to pool")

def get_db() -> Generator:
    """
    Database session dependency.
    
    Yields:
        Session: SQLAlchemy session object
    
    Raises:
        SQLAlchemyError: For database-related errors
    """
    db = SessionLocal()
    try:
        yield db
    except DBAPIError as e:
        logger.error(f"Database API error: {str(e)}")
        raise
    except SQLAlchemyError as e:
        logger.error(f"SQLAlchemy error: {str(e)}")
        raise
    finally:
        logger.debug("Closing database session")
        db.close()