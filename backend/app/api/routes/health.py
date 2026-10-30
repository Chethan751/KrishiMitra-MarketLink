from typing import Any, Dict
from fastapi import APIRouter
from backend.app.core.config import settings
from backend.app.db.session import check_db_connection

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Service Health Check")
def health_check() -> Dict[str, Any]:
    """
    Service health check returning core application status and database connectivity state.
    Designed to function smoothly without crashing when the database is offline or unconfigured.
    """
    if not settings.DATABASE_URL:
        db_status = "unconfigured"
        db_message = "DATABASE_URL is not set in the environment."
    else:
        connected, detail = check_db_connection()
        db_status = "connected" if connected else "unreachable"
        db_message = detail

    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": "0.1.0",
        "phase": "Phase 3: PostgreSQL Database Foundation",
        "database_status": db_status,
        "database_message": db_message,
    }


@router.get("/db-health", summary="Database Connectivity Diagnostics")
def database_health() -> Dict[str, Any]:
    """
    Detailed database readiness probe reporting connection reachability,
    configured dialect, and operational health.
    """
    is_configured = bool(settings.DATABASE_URL)
    connected = False
    message = "DATABASE_URL is not configured."
    dialect = None

    if is_configured and settings.DATABASE_URL:
        dialect = settings.DATABASE_URL.split("://")[0] if "://" in settings.DATABASE_URL else "unknown"
        connected, message = check_db_connection()

    return {
        "database_configured": is_configured,
        "database_connected": connected,
        "dialect": dialect,
        "message": message,
        "phase": "Phase 3: PostgreSQL Database Foundation",
    }
