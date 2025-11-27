from fastapi import APIRouter, Depends, UploadFile, File, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from typing import Dict, Optional
import pandas as pd
import io
import json
import asyncio
from datetime import datetime

from app.db.session import SessionLocal
from app.db.crud import user_crud
from app.schemas import user_schema
from app.core.deps import get_current_user
from app.utils.logger import get_logger
from app.utils.helper import build_response, normalize_column_name, validate_columns, get_excel_sheets, read_excel_sheet

logger = get_logger(__name__)

router = APIRouter(
    prefix="/excel",
    tags=["Excel Operations"],
)

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

#WebSocket Connection Manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"WebSocket connected: {client_id}")

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            logger.info(f"WebSocket disconnected: {client_id}")

    async def send_message(self, client_id: str, message: dict):
        if client_id in self.active_connections:
            try:
                await self.active_connections[client_id].send_json(message)
            except Exception as e:
                logger.error(f"Error sending message to {client_id}: {str(e)}")

manager = ConnectionManager()

# ========
# EXCEL ENDPOINTS
# ========
@router.post("/users/validate")
async def validate_excel(
    file: UploadFile = File(...),
    current_user = Depends(get_current_user)
):
    """
    Validate Excel file and return sheet info and preview
    """
    try:
        # Read file content
        file_content = await file.read()
        
        # Get sheet names
        sheets = get_excel_sheets(file_content)
        
        if len(sheets) == 0:
            raise build_response(status_code=400, message="El archivo Excel no tiene hojas", success=False)
        
        # Required columns for users table
        required_columns = ["email", "full_name", "password", "role"]
        
        # Process each sheet
        sheets_data = []
        valid_sheets = []
        
        for sheet_name in sheets:
            try:
                df = read_excel_sheet(file_content, sheet_name)
                
                # Validate columns
                is_valid, missing, invalid = validate_columns(df.columns.tolist(), required_columns)
                
                # Get preview (first 10 rows)
                preview = df.head(10).fillna("").to_dict('records')
                
                sheet_info = {
                    "sheet_name": sheet_name,
                    "is_valid": is_valid,
                    "row_count": len(df),
                    "columns": df.columns.tolist(),
                    "missing_columns": missing,
                    "invalid_columns": invalid,
                    "preview": preview
                }
                
                sheets_data.append(sheet_info)
                
                if is_valid:
                    valid_sheets.append(sheet_name)
                    
            except Exception as e:
                logger.error(f"Error processing sheet {sheet_name}: {str(e)}")
                sheets_data.append({
                    "sheet_name": sheet_name,
                    "is_valid": False,
                    "error": str(e)
                })
        
        # If at least one sheet is valid, continue
        if len(valid_sheets) == 0:
            return build_response(
                success=False,
                message="Ninguna hoja del Excel tiene las columnas correctas, ingresa otro excel o corrige este",
                data={"sheets": sheets_data},
                status_code=400
            )
        
        return build_response(
            data={
                "total_sheets": len(sheets),
                "valid_sheets": valid_sheets,
                "sheets": sheets_data,
                "required_columns": required_columns
            },
            message="Excel validado correctamente",
            status_code=200,
            success=True            
        )
        
    except Exception as e:
        logger.error(f"Error validating Excel: {str(e)}")
        return build_response(success=False, message=f"Error al validar el archivo: {str(e)}", status_code=500
        )
        
@router.post("/users/import/{client_id}")
async def import_users(
    client_id: str,
    file: UploadFile = File(...),
    sheet_name: Optional[str] = None,
    preview_data: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Import users from Excel file with WebSocket progress updates
    """
    try:
        # Verify if client is connected
        if client_id not in manager.active_connections:
            logger.warning(f"Client {client_id} not connected, waiting...")
            # wait a moment to connect
            await asyncio.sleep(1)
            
            if client_id not in manager.active_connections:
                return build_response(
                    success=False,
                    message="WebSocket no conectado. Por favor, intenta nuevamente.",
                    status_code=400
                )
        
        # Parse preview data if provided
        if preview_data:
            try:
                data_list = json.loads(preview_data)
                df = pd.DataFrame(data_list)
                df.columns = [normalize_column_name(col) for col in df.columns]
                logger.info(f"Using preview data with {len(df)} rows")
            except Exception as e:
                logger.error(f"Error parsing preview data: {str(e)}")
                file_content = await file.read()
                df = read_excel_sheet(file_content, sheet_name)
        else:
            # Read file normally
            file_content = await file.read()
            df = read_excel_sheet(file_content, sheet_name)
        
        total_rows = len(df)
        success_count = 0
        error_count = 0
        errors = []
        
        logger.info(f"Starting import for client {client_id}, total rows: {total_rows}")
        
        # Send initial status
        await manager.send_message(client_id, {
            "type": "progress",
            "stage": "start",
            "total": total_rows,
            "current": 0,
            "percentage": 0,
            "message": "Iniciando importación..."
        })
        
        # new little pause to ensure that message to send
        await asyncio.sleep(0.5)
        
        # Process each row
        for index, row in df.iterrows():
            try:
                # Create user data
                user_data = user_schema.UserCreateExcel(
                    email=str(row.get("email", "")),
                    full_name=str(row.get("full_name", "")),
                    password=str(row.get("password", "")),
                    role=str(row.get("role", "Usuario")).capitalize()
                )
                
                # Validate role
                if user_data.role not in ["Usuario", "Administrador"]:
                    user_data.role = "Usuario"
                
                # Create user
                result, msg, status = user_crud.create_user(db, user_data)
                
                if result:
                    success_count += 1
                else:
                    error_count += 1
                    errors.append({
                        "row": index + 2,  # +2 because Excel starts at 1 and has header
                        "email": user_data.email,
                        "error": msg
                    })
                    
                # Send progress update MORE FREQUENTLY
                # For small files (< 50 rows): update every row
                # For medium files (50-200 rows): update every 3 rows
                # For large files (> 200 rows): update every 5 rows
                update_frequency = 1 if total_rows < 50 else (3 if total_rows < 200 else 5)
                
                if (index + 1) % update_frequency == 0 or (index + 1) == total_rows:
                    percentage = int(((index + 1) / total_rows) * 100)
                    
                    message_data = {
                        "type": "progress",
                        "stage": "processing",
                        "total": total_rows,
                        "current": index + 1,
                        "percentage": percentage,
                        "success": success_count,
                        "errors": error_count,
                        "message": f"Procesando fila {index + 1} de {total_rows}..."
                    }
                    
                    logger.info(f"Sending progress to {client_id}: {percentage}%")           
                    await manager.send_message(client_id, message_data)
                        
                    # New short break to avoid saturation
                    await asyncio.sleep(0.1)
                    
            except Exception as e:
                error_count += 1
                errors.append({
                    "row": index + 2,
                    "error": str(e)
                })
        
        # Send completion status
        completion_message = {
            "type": "complete",
            "total": total_rows,
            "success": success_count,
            "errors": error_count,
            "percentage": 100,
            "error_details": errors[:50],
            "message": f"Importación completada: {success_count} exitosos, {error_count} errores"
        }
        
        logger.info(f"Import complete for {client_id}: {success_count}/{total_rows}")
        await manager.send_message(client_id, completion_message)
        
        return build_response(
            data={
                "total": total_rows,
                "success": success_count,
                "errors": error_count,
                "error_details": errors[:50]
            },
            message=f"Importación completada: {success_count}/{total_rows} usuarios importados",
            success=True,
            status_code=200
        )
        
    except Exception as e:
        logger.error(f"Error importing users: {str(e)}")
        error_message = {
            "type": "error",
            "message": str(e),
            "percentage": 0
        }
        await manager.send_message(client_id, error_message)
        return build_response(
            success=False, 
            message=f"Error al importar usuarios: {str(e)}", 
            status_code=500
        )

@router.get("/users/export")
async def export_users(
    skip: int = 0,
    limit: int = 10000,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    role: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Export users to Excel file
    """
    try:
        # Get users with filters
        result, msg, status = user_crud.get_users(
            db, 
            skip=skip, 
            limit=limit, 
            is_active=is_active, 
            search=search
        )
        
        if not result:
            return build_response(
                success=False,
                message="No hay usuarios para exportar",
                status_code=404
            )
        
        # Convert to DataFrame
        users_data = []
        for user in result:
            users_data.append({
                "ID": user.id,
                "Email": user.email,
                "Nombre Completo": user.full_name,
                "Rol": user.role,
                "Activo": "Sí" if user.is_active else "No",
                "Fecha Creación": user.joined_at.strftime("%Y-%m-%d %H:%M:%S") if user.joined_at else "",
                "Último Login": user.last_login.strftime("%Y-%m-%d %H:%M:%S") if user.last_login else "Nunca"
            })
        
        df = pd.DataFrame(users_data)
        
        # Create Excel file in memory
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Usuarios', index=False)
            
            # Auto-adjust column width
            worksheet = writer.sheets['Usuarios']
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(cell.value)
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        output.seek(0)
        
        # Return file
        from fastapi.responses import StreamingResponse
        
        filename = f"usuarios_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
        
    except Exception as e:
        logger.error(f"Error exporting users: {str(e)}")
        return build_response(success=False, message=f"Error al exportar usuarios: {str(e)}", status_code=500)

# ============================================
# WEBSOCKET ENDPOINT
# ============================================
@router.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """
    WebSocket endpoint for real-time progress updates
    """
    await manager.connect(websocket, client_id)
    try:
        while True:
            # Keep connection alive
            data = await websocket.receive_text()
            
            # Echo back (for ping/pong)
            if data == "ping":
                await websocket.send_text("pong")
                
    except WebSocketDisconnect:
        manager.disconnect(client_id)
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        manager.disconnect(client_id)