import sys
from loguru import logger

from backend.core.concepts import LogLevel


def setup_logging(level: LogLevel):
    logger.add(sys.stderr, level=level)
