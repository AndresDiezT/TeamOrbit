from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from typing import Any, Optional

from typing import List, Optional
import openpyxl
import pandas as pd
import io

def build_response(
    data: Any = None,
    message: Optional[str] = None,
    success: bool = True,
    status_code: int = 200
) -> JSONResponse:
    """
    Build a consistent response to the endpoints
    """
    payload = {
        "success": success,
        "message": str(message),
        "data": jsonable_encoder(data) if data is not None else None
    }
    return JSONResponse(
        content=payload,
        status_code=status_code
    )
    
def normalize_column_name(col: str) -> str:
    """
    Normalize column names: lower case and remove extra spaces
    """
    return col.strip().lower().replace(" ", "_")

def validate_columns(df_columns: List[str], required_columns: List[str]) -> tuple[bool, List[str], List[str]]:
    """
    Validate if DataFrame has required columns

    Returns:
        return (is_valid, missing_columns, invalid_columns)
    """
    # Normalize columns
    normalized_df_cols = [normalize_column_name(col) for col in df_columns]
    normalized_required = [normalize_column_name(col) for col in required_columns]
    
    missing = [col for col in normalized_required if col not in normalized_df_cols]
    invalid = [col for col in normalized_df_cols if col not in normalized_required]
    
    is_valid = len(missing) == 0
    
    return is_valid, missing, invalid

def get_excel_sheets(file_content: bytes) -> List[str]:
    """
    Get all sheet names from Excel file
    """
    workbook = openpyxl.load_workbook(io.BytesIO(file_content), read_only=True)
    return workbook.sheetnames

def read_excel_sheet(file_content: bytes, sheet_name: str = None) -> pd.DataFrame:
    """
    Read Excel sheet into pandas DataFrame
    """
    df = pd.read_excel(io.BytesIO(file_content), sheet_name=sheet_name)
    
    # Normalize column names
    df.columns = [normalize_column_name(col) for col in df.columns]
    
    # Remove rows where all values are NaN
    df = df.dropna(how='all')
    
    return df