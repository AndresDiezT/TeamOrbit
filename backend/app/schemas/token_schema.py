"""
Token Schema Module

This module defines the Pydantic models for authentication tokens.
It includes schemas for access tokens, refresh tokens, and token data validation.
"""

from typing import Optional
from pydantic import BaseModel, Field

class Token(BaseModel):
    """Schema for token response."""
    access_token: str = Field(
        ...,
        description="JWT access token",
        title="Access Token"
    )
    refresh_token: str = Field(
        ...,
        description="JWT refresh token",
        title="Refresh Token"
    )
    token_type: str = Field(
        default="bearer",
        description="Type of token",
        title="Token Type"
    )

class TokenData(BaseModel):
    """Schema for decoded token data."""
    user_id: int = Field(
        ...,
        description="ID of the authenticated user",
        title="User ID"
    )
    email: str = Field(
        ...,
        description="Email of the authenticated user",
        title="User Email"
    )
    exp: Optional[int] = Field(
        None,
        description="Token expiration timestamp",
        title="Expiration Time"
    )
    type: Optional[str] = Field(
        None,
        description="Token type (access or refresh)",
        title="Token Type"
    )