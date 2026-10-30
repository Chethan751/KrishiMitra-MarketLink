import logging
from typing import Generator, Optional, Tuple
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.config import settings

logger = logging.getLogger(__name__)

_engine: Optional[Engine] = None
_SessionLocal: Optional[sessionmaker] = None


def get_engine() -> Optional[Engine]:
    """
    Returns the initialized SQLAlchemy Engine or creates one using DATABASE_URL.
    Keeps credentials strictly inside environment configuration.
    """
    global _engine
    if _engine is not None:
        return _engine

    if not settings.DATABASE_URL:
        logger.warning(
            "DATABASE_URL is not configured in environment. Database features will operate in unconfigured mode."
        )
        return None

    try:
        # Determine engine arguments based on dialect
        connect_args = {}
        if settings.DATABASE_URL.startswith("sqlite"):
            connect_args["check_same_thread"] = False
        else:
            # PostgreSQL connection timeout
            connect_args["connect_timeout"] = getattr(settings, "DATABASE_CONNECT_TIMEOUT", 5)

        _engine = create_engine(
            settings.DATABASE_URL,
            pool_pre_ping=True,
            connect_args=connect_args,
            echo=False,
        )
        return _engine
    except Exception as exc:
        logger.error(f"Failed to initialize database engine: {exc}")
        return None


def get_session_factory() -> Optional[sessionmaker]:
    """Returns the sessionmaker instance bound to the active engine."""
    global _SessionLocal
    if _SessionLocal is not None:
        return _SessionLocal

    engine = get_engine()
    if engine is None:
        return None

    _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return _SessionLocal


def get_db() -> Generator[Optional[Session], None, None]:
    """
    FastAPI dependency yielding a safe database session.
    Ensures sessions are closed properly after each request.
    """
    session_factory = get_session_factory()
    if session_factory is None:
        yield None
        return

    db = session_factory()
    try:
        yield db
    except SQLAlchemyError as exc:
        db.rollback()
        logger.error(f"Database session error: {exc}")
        raise
    finally:
        db.close()


def check_db_connection() -> Tuple[bool, str]:
    """
    Safely executes a lightweight connection test against the configured database.
    Returns (is_connected: bool, message: str) without raising unhandled exceptions.
    """
    if not settings.DATABASE_URL:
        return False, "DATABASE_URL environment variable is not configured."

    engine = get_engine()
    if engine is None:
        return False, "Database engine could not be initialized with current configuration."

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "Database connection verified successfully."
    except OperationalError as op_err:
        logger.warning(f"Database operational connectivity failure: {op_err}")
        return False, f"Database operational error: server may be unreachable or credentials rejected."
    except Exception as exc:
        logger.error(f"Unexpected database connectivity check failure: {exc}")
        return False, f"Database connection error: {str(exc)}"

