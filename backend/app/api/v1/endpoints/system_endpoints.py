from fastapi import APIRouter, HTTPException, Request, Depends
from fastapi.responses import JSONResponse
from pathlib import Path
import subprocess
import logging
from typing import List, Dict, Optional

from app.core.deps import get_current_user, get_current_admin_user
from app.utils.helper import build_response
from app.utils.logger import LOGGER_FOLDER, logger

# Router configuration
router = APIRouter(
    prefix="/system",
    tags=["System"],
    responses={
        401: {"description": "No autorizado"},
        403: {"description": "Se requieren privilegios de administrador"}
    },
)

@router.get("/logs/latest")
async def get_latest_logs(
    lines: int = 50,
    current_user = Depends(get_current_admin_user),
    request: Request = None
):
    """
    Retrieves the last N lines from the log file.
    Only accessible by administrators.
    
    Args:
        lines: Number of lines to return (default: 50)
        current_user: Authenticated admin user
        request: FastAPI request object
    """
    request.state.context = f"Admin {current_user.id} retrieving last {lines} log lines"
    try:
        log_file = LOGGER_FOLDER / "app.log"
        
        if not log_file.exists():
            return build_response(success=False, message="Archivo de log no encontrado", status_code=404)
        
        # Read the last N lines from the file
        with open(log_file, 'r', encoding='utf-8') as f:
            all_lines = f.readlines()
            latest_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
        
        return build_response(
            data={
                "total_lines": len(all_lines),
                "returned_lines": len(latest_lines),
                "logs": [line.strip() for line in latest_lines]
            },
            message="Logs obtenidos exitosamente"
        )
    
    except Exception as e:
        logger.error(f"Error en get_latest_logs | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)


@router.post("/docker/restart")
async def restart_containers(
    container_names: Optional[List[str]] = None,
    current_user = Depends(get_current_admin_user),
    request: Request = None
):
    """
    Restarts Docker containers.
    Only accessible by administrators.
    
    Args:
        container_names: List of container names to restart.
                         If None, restarts all containers in the project.
        current_user: Authenticated admin user
        request: FastAPI request object
    """
    request.state.context = f"Admin {current_user.id} restarting Docker containers: {container_names or 'all'}"
    try:
        if container_names:
            # Restart specific container
            for container in container_names:
                result = subprocess.run(
                    ["docker", "restart", container],
                    capture_output=True,
                    text=True,
                    timeout=60,
                    cwd=".."
                )
                
                if result.returncode != 0:
                    return build_response(
                        success=False,
                        message=f"Error al reiniciar {container}: {result.stderr}",
                        status_code=500
                    )
            
            logger.info(f"Contenedores reiniciados: {container_names}")
            return build_response(
                data={
                    "containers": container_names
                },
                message="Contenedores reiniciados exitosamente"
            )
        else:
            # Restart all containers using docker-compose
            result = subprocess.run(
                ["docker-compose", "restart"],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                return build_response(
                    success=False,
                    message=f"Error al reiniciar contenedores: {result.stderr}",
                    status_code=500
                )
            
            logger.info("Todos los contenedores reiniciados")
            return build_response(
                message="Todos los contenedores reiniciados exitosamente"
            )
    
    except subprocess.TimeoutExpired:
        logger.error(f"Timeout en restart_containers | Context: {request.state.context}")
        return build_response(success=False, message="Timeout al reiniciar contenedores", status_code=408)
    except Exception as e:
        logger.error(f"Error en restart_containers | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)


@router.get("/routes")
async def list_all_routes(
    request: Request,
    current_user = Depends(get_current_admin_user)
):
    """
    Lists all available endpoints in the application.
    Only accessible by administrators.
    
    Args:
        request: FastAPI request object
        current_user: Authenticated admin user
    """
    request.state.context = f"Admin {current_user.id} listing all application routes"
    try:
        routes_info = []
        
        for route in request.app.routes:
            if hasattr(route, "methods") and hasattr(route, "path"):
                routes_info.append({
                    "path": route.path,
                    "name": route.name,
                    "methods": list(route.methods) if route.methods else [],
                })
        
        # Sort by path
        routes_info.sort(key=lambda x: x["path"])
        
        return build_response(
            data={
                "total_routes": len(routes_info),
                "routes": routes_info
            },
            message="Rutas obtenidas exitosamente"
        )
    
    except Exception as e:
        logger.error(f"Error en list_all_routes | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)


@router.get("/health")
async def health_check(
    current_user = Depends(get_current_admin_user),
    request: Request = None
):
    """
    System health check endpoint.
    Only accessible by administrators.
    
    Args:
        current_user: Authenticated admin user
        request: FastAPI request object
    """
    request.state.context = f"Admin {current_user.id} health check"
    return build_response(
        data={"service": "teamorbit"},
        message="Service is healthy"
    )


@router.get("/logs/stats")
async def get_log_stats(
    current_user = Depends(get_current_admin_user),
    request: Request = None
):
    """
    Retrieves statistics for the log file.
    Only accessible by administrators.
    
    Args:
        current_user: Authenticated admin user
        request: FastAPI request object
    """
    request.state.context = f"Admin {current_user.id} getting log statistics"
    try:
        log_file = LOGGER_FOLDER / "app.log"
        
        if not log_file.exists():
            return build_response(success=False, message="Archivo de log no encontrado", status_code=404)
        
        # Count log entries by level
        stats = {
            "INFO": 0,
            "WARNING": 0,
            "ERROR": 0,
            "DEBUG": 0,
            "CRITICAL": 0
        }
        
        total_lines = 0
        file_size = log_file.stat().st_size
        
        with open(log_file, 'r', encoding='utf-8') as f:
            for line in f:
                total_lines += 1
                for level in stats.keys():
                    if f"[{level}]" in line:
                        stats[level] += 1
                        break
        
        return build_response(
            data={
                "total_lines": total_lines,
                "file_size_bytes": file_size,
                "file_size_mb": round(file_size / (1024 * 1024), 2),
                "log_levels": stats,
                "file_path": str(log_file)
            },
            message="Estadísticas obtenidas exitosamente"
        )
    
    except Exception as e:
        logger.error(f"Error en get_log_stats | Context: {request.state.context} | Error: {str(e)}")
        return build_response(success=False, message="Ocurrió un error interno", status_code=500)