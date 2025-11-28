from fastapi import Request, FastAPI
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from sqlalchemy.exc import SQLAlchemyError
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Handle Validation Errors
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Use jsonable_encoder to convert errors in JSON serializable
    errors = jsonable_encoder(exc.errors())
    
    logger.warning(
        f"Validation error - Method: {request.method} "
        f"- Path: {request.url.path} "
        f"- Errors: {errors}"
    )
    
    return JSONResponse(
        status_code=422,
        content={
            "error": "Validation failed",
            "detail": errors
        }
    )

# Handle SqlAlchemy General Errors
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    context = getattr(request.state, "context", "No context provided")
    logger.error(
        f"Database error: {exc} "
        f"- Method: {request.method} "
        f"- Path: {request.url.path} "
        f"- Context: {context} "
        f"- Client: {request.client.host}"
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "Database error",
            "detail": str(exc),
            "path": request.url.path,
            "context": context
        }
    )
    
# Handle to general Errors
async def general_exception_handler(request: Request, exc: Exception):
    context = getattr(request.state, "context", "No context provided")
    
    logger.error(
        f"Unhandled error: {exc} "
        f"- Path: {request.url.path} "
        f"- Context: {context}",
        exc_info=True
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "path": request.url.path,
            "context": context
        },
    )
    
# Register all exception handlers
def register_exception_handlers(app: FastAPI):
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)