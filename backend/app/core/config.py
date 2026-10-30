from typing import List, Optional, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "KrishiMitra MarketLink API"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "development_secret_key_do_not_use_in_prod"

    # Database Configuration (PostgreSQL-ready through environment variables)
    DATABASE_URL: Optional[str] = None
    DATABASE_CONNECT_TIMEOUT: int = 5

    # CORS Origins
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    # MSG91 SMS Settings (Placeholders for Phase 6)
    MSG91_AUTH_KEY: Optional[str] = None
    MSG91_TEMPLATE_ID: Optional[str] = None
    MSG91_SENDER_ID: Optional[str] = None

    # Open Government Data (data.gov.in) API Settings
    OGD_API_KEY: Optional[str] = None
    OGD_RESOURCE_ID: str = "9ef84268-d588-465a-a308-a864a43d0070"
    OGD_API_BASE_URL: str = "https://api.data.gov.in/resource"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        if isinstance(v, list):
            return v
        return [str(v)]


settings = Settings()
