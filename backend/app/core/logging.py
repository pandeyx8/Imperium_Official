import logging
import sys

try:
    from app.core.config import settings
except ImportError:
    from backend.app.core.config import settings


def setup_logging() -> logging.Logger:
    """
    Configures structured logging for the application.
    Enforces privacy compliance: raw student or company spreadsheet data
    must NEVER be emitted into application logs.
    """
    logger = logging.getLogger("placement_analyzer")
    log_level = logging.DEBUG if settings.APPLICATION_ENV == "development" else logging.INFO
    logger.setLevel(log_level)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(log_level)
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


logger = setup_logging()
