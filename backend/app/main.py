"""
Main Application Module

This is the main FastAPI application module that configures and starts
the API server, including middleware, exception handlers, and routers.
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import time
from typing import Callable

from app.db.base import Base
from app.db.session import engine
from app.core.config import settings
from app.core.error_handlers import register_exception_handlers
from app.utils.logger import get_logger

# Importing routers
from app.api.v1.endpoints.system_endpoints import router as system_router
from app.api.v1.endpoints.users_endpoints import router as users_router
from app.api.v1.endpoints.boards_endpoints import router as boards_router
from app.api.v1.endpoints.tables_endpoints import router as tables_router
from app.api.v1.endpoints.tasks_endpoints import router as tasks_router
from app.api.v1.endpoints.excel_endpoints import router as excels_router

logger = get_logger(__name__)

def create_app() -> FastAPI:
    """
    Factory function to create and configure the FastAPI application.
    
    Returns:
        FastAPI: Configured FastAPI application instance
    """
    app = FastAPI(
        title=settings.PROJECT_NAME,
        description="""
        Task Management System API
        
        Features:
        * User management and authentication
        * Board creation and collaboration
        * Task organization and tracking
        * Real-time updates
        """,
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json"
    )
    
    # Setup CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Request ID Middleware
    @app.middleware("http")
    async def add_request_id_header(request: Request, call_next: Callable):
        import uuid
        request_id = str(uuid.uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    
    # Process Time Middleware
    @app.middleware("http")
    async def add_process_time_header(request: Request, call_next: Callable):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)
        return response
    
    # Rate Limiting Middleware (simple implementation)
    from collections import defaultdict
    from datetime import datetime, timedelta
    request_counts = defaultdict(list)
    
    @app.middleware("http")
    async def rate_limit(request: Request, call_next: Callable):
        client_ip = request.client.host
        now = datetime.now()
        
        # Clean old requests
        request_counts[client_ip] = [
            req_time for req_time in request_counts[client_ip]
            if req_time > now - timedelta(minutes=1)
        ]
        
        if len(request_counts[client_ip]) >= settings.RATE_LIMIT_PER_MINUTE:
            return JSONResponse(
                status_code=429,
                content={"detail": "Demasiadas solicitudes. Por favor, intente más tarde."}
            )
        
        request_counts[client_ip].append(now)
        return await call_next(request)
    
    # Register exception handlers
    register_exception_handlers(app)
    
    # Register routers
    app.include_router(system_router, prefix=f"{settings.API_V1_STR}", tags=["System"])
    app.include_router(users_router, prefix=f"{settings.API_V1_STR}", tags=["Users"])
    app.include_router(boards_router, prefix=f"{settings.API_V1_STR}", tags=["Boards"])
    app.include_router(tables_router, prefix=f"{settings.API_V1_STR}", tags=["Tables"])
    app.include_router(tasks_router, prefix=f"{settings.API_V1_STR}", tags=["Tasks"])
    app.include_router(excels_router, prefix=f"{settings.API_V1_STR}", tags=["Excels"])
    
    @app.on_event("startup")
    async def startup_event():
        """Initialize services on startup."""
        logger.info("Starting up application...")
        # Create database tables
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created")
    
    @app.on_event("shutdown")
    async def shutdown_event():
        """Cleanup on shutdown."""
        logger.info("Shutting down application...")
    
    @app.get("/", tags=["Health"])
    async def root():
        """Health check endpoint."""
        return {
            "status": "ok",
            "message": "El gestor de tareas está funcionando correctamente",
            "version": settings.VERSION,
            "environment": "production" if settings.IS_PRODUCTION else "development"
        }
        
    return app

# Create the application instance
app = create_app()