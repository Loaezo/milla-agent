from pydantic_settings import BaseSettings

from backend.core.concepts import LogLevel


class Settings(BaseSettings):
    log_level: LogLevel = LogLevel.INFO
