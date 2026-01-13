from datetime import datetime
from typing import Optional
from pydantic import BaseModel, HttpUrl, field_validator


class URLCreate(BaseModel):
    original_url: str
    custom_alias: Optional[str] = None
    expires_at: Optional[datetime] = None

    @field_validator("original_url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v

    @field_validator("custom_alias")
    @classmethod
    def validate_alias(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if len(v) < 3 or len(v) > 20:
                raise ValueError("Alias must be between 3 and 20 characters")
            if not v.isalnum():
                raise ValueError("Alias must contain only alphanumeric characters")
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "original_url": "https://www.example.com/very/long/url/that/needs/shortening",
                    "custom_alias": "mylink",
                    "expires_at": None,
                }
            ]
        }
    }


class URLResponse(BaseModel):
    id: int
    original_url: str
    short_code: str
    short_url: str
    custom_alias: Optional[str]
    clicks: int
    is_active: bool
    created_at: datetime
    expires_at: Optional[datetime]

    model_config = {"from_attributes": True}


class URLStats(BaseModel):
    short_code: str
    original_url: str
    short_url: str
    clicks: int
    is_active: bool
    created_at: datetime
    expires_at: Optional[datetime]

    model_config = {"from_attributes": True}


class URLUpdate(BaseModel):
    is_active: Optional[bool] = None
    expires_at: Optional[datetime] = None

    model_config = {
        "json_schema_extra": {
            "examples": [{"is_active": False, "expires_at": None}]
        }
    }


class MessageResponse(BaseModel):
    message: str
