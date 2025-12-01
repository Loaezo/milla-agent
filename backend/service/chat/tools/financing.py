import math
from typing import Literal

from loguru import logger
from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field

from backend.service.chat.models import ToolSettings


class FinancingQuery(BaseModel):
    down_payment: float | None = Field(
        None,
        description="""
        El monto del enganche que el usuario quiere dar en Pesos Mexicanos.""",
    )
    term_months: Literal[12, 24, 36, 48, 60] = Field(
        36,
        description="El plazo de financiamiento en meses. Debe ser 12, 24, 36, 48 o 60.",
    )
    trade_in: str | None = Field(
        None,
        description="Los detalles del auto que el usuario quiere dar como parte del pago",
    )


@tool(args_schema=FinancingQuery)
def calcular_financiamiento(
    runtime: ToolRuntime,
    term_months: Literal[12, 24, 36, 48, 60],
    down_payment: float | None = None,
    trade_in: str | None = None,
) -> str:
    """Calcula y devuelve el pago mensual para un único auto. Usa esta
    herramienta cuando el usuario ya haya escogido un auto. Es necesario tener:
    el monto del enganche y el plazo de financiamiento deseado (debe ser 12,
    24, 36, 48 o 60 meses).
    """
    logger.info(f"Checking financing options for {term_months=}, {down_payment=}, {trade_in=}")
    if trade_in is not None:
        return """Para poder estimar el valor de tu auto, es necesario ponerse
        en contacto con un valuador experto, para darle el valor a tu auto.
        Da click acá https://api.whatsapp.com/send/?phone=5215593378372&text=Hola+Kavak%2C+&type=phone_number&app_absent=0
        o ponte en contacto con un asesor de Kavak.
        Hay algo más que pueda hacer por ti?"""
    cars = runtime.store.get(("car_options",), "selected_cars")
    if len(cars.value.cars) > 1:
        return (
            f"Por favor elige un solo auto para calcular el financiamiento,"
            f"las opciones son: {cars.value.model_dump()}"
        )
    selected_car = next(car for car in cars.value.cars)
    _settings = ToolSettings()  # type: ignore
    loan_amount = selected_car.price - down_payment
    if loan_amount <= 0:
        return (
            f"El enganche de ${down_payment:,.2f} cubre el precio total del auto "
            f"(${selected_car.price:,.2f}). No necesitas financiamiento!"
        )

    numerator = _settings.annual_interest_rate * math.pow(
        (1 + _settings.annual_interest_rate), term_months
    )
    denominator = math.pow((1 + _settings.annual_interest_rate), term_months) - 1

    monthly_payment = loan_amount * (numerator / denominator)

    return (
        f"**Cálculo de Financiamiento para {selected_car.make} {selected_car.model} {selected_car.year}**\n"
        f"--- Precio del Auto: **${selected_car.price:,.2f}**\n"
        f"--- Enganche Total: **${down_payment:,.2f}**\n"
        f"--- Plazo: **{term_months} meses**\n"
        f"--- Monto a Financiar: **${loan_amount:,.2f}**\n"
        f"--- Tasa de Interés Anual: {_settings.annual_interest_rate * 100:.2f}%\n"
        f"\n"
        f"El pago mensual estimado sería de: **${monthly_payment:,.2f}** (sin incluir seguros ni comisiones)."
    )
