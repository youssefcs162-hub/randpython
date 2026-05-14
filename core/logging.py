import os
import sys
import time

from fastapi import Request
from loguru import logger

os.makedirs("logs", exist_ok=True)

logger.remove()
logger.add(
    sys.stdout,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    ),
    level="DEBUG",
    colorize=True,
)
logger.add(
    "logs/app.log",
    rotation="10 MB",
    retention="30 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{line} - {message}",
)


async def log_requests(request: Request, call_next):
    start = time.time()
    client = request.client.host if request.client else "unknown"
    logger.info(f"→ {request.method} {request.url.path} | client={client}")
    try:
        response = await call_next(request)
        duration = round((time.time() - start) * 1000, 2)
        logger.info(
            f"← {request.method} {request.url.path} "
            f"| status={response.status_code} | {duration}ms"
        )
        return response
    except Exception as e:
        logger.error(f"✗ {request.method} {request.url.path} | error={e}")
        raise
