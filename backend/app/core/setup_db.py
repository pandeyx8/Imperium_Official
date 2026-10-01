import asyncio
from urllib.parse import urlparse

import asyncpg

try:
    from app.core.config import settings
    from app.core.logging import logger
except ImportError:
    from backend.app.core.config import settings
    from backend.app.core.logging import logger


async def ensure_database_exists() -> bool:
    """
    Connects to the default PostgreSQL database ('postgres') and ensures
    the application target database exists. Creates it if missing.
    """
    raw_url = settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
    parsed = urlparse(raw_url)

    user = parsed.username or "postgres"
    password = parsed.password or ""
    host = parsed.hostname or "localhost"
    port = parsed.port or 5432
    target_db = parsed.path.lstrip("/") or "placement_analyzer"

    try:
        # Connect to system 'postgres' database
        sys_conn = await asyncpg.connect(
            user=user,
            password=password,
            host=host,
            port=port,
            database="postgres",
        )
        exists = await sys_conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", target_db)
        if not exists:
            logger.info(f"Target database '{target_db}' does not exist. Creating...")
            await sys_conn.execute(f'CREATE DATABASE "{target_db}"')
            logger.info(f"Database '{target_db}' created successfully.")
        else:
            logger.info(f"Database '{target_db}' exists.")
        await sys_conn.close()
        return True
    except Exception as exc:
        logger.error(f"Failed to verify/create target database: {exc}")
        return False


if __name__ == "__main__":
    asyncio.run(ensure_database_exists())
