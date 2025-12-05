from httpx import URL
from pydantic import BaseModel, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMSettings(BaseSettings):
    api_key: SecretStr
    model: str
    temperature: float = Field(0, ge=0, le=1)
    timeout: int = 10
    max_tokens: int = 1000

    model_config = SettingsConfigDict(env_prefix="LLM_")


class ToolSettings(BaseSettings):
    values_url: URL
    annual_interest_rate: float = 0.1

    @field_validator("values_url", mode="before")
    def validate_url(cls, value: str) -> URL:
        return URL(value)


class Car(BaseModel):
    stock_id: int
    price: float
    make: str
    model: str
    year: int
    version: str
    bluetooth: bool = Field(False, exclude=True)
    largo: float = Field(0, exclude=True)
    ancho: float = Field(0, exclude=True)
    altura: float = Field(0, exclude=True)
    car_play: bool = Field(False, exclude=True)


class CarOptions(BaseModel):
    cars: list[Car]
