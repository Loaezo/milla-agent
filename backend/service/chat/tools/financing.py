import math
from typing import Literal

from langchain.tools import ToolRuntime, tool
from langchain_core.language_models.llms import BaseLLM
from langchain_openai import OpenAI
from loguru import logger
from pydantic import BaseModel, Field
import re
from backend.service.chat.models import Car, LLMSettings, ToolSettings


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
    trade_in: bool = Field(
        False,
        description="Si el usuario quiere dar un auto propio como parte del pago. Esto requiere la valuación de un valuador, y sólo es Verdadero cuando el usuario dice explícitamente que tiene un carro que quiere dar como enganche",
    )
    selection: str = Field(description="The car the user wants financing for")


@tool(args_schema=FinancingQuery, return_direct=True)
def calcular_financiamiento(
    runtime: ToolRuntime,
    term_months: Literal[12, 24, 36, 48, 60],
    selection: str,
    down_payment: float | None = None,
    trade_in: bool = False,
) -> str:
    """Calcula y devuelve el pago mensual para un auto. Usa esta
    herramienta cuando el usuario ya haya escogido un auto. Es necesario tener:
    el monto del enganche y el plazo de financiamiento deseado (debe ser 12,
    24, 36, 48 o 60 meses).
    """
    try:
        logger.info(
            f"Checking financing options for {term_months=}, {down_payment=}, {trade_in=}"
        )
        if trade_in:
            return """Para poder estimar el valor de tu auto, es necesario ponerse
            en contacto con un valuador experto, para darle el valor a tu auto.
            Da click acá https://api.whatsapp.com/send/?phone=5215593378372&text=Hola+Kavak%2C+&type=phone_number&app_absent=0
            o ponte en contacto con un asesor de Kavak.
            Hay algo más que pueda hacer por ti?"""

        cars = runtime.store.get(("car_options",), "selected_cars")
        _llm_settings = LLMSettings()
        selected_car = _select_car_from_memory(
            llm_settings=_llm_settings,
            options=cars.value.cars,
            selection=selection,
        )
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
    except Exception as e:
        logger.error(f"Error calculating financing: {e}")
        return "Lo siento, hubo un error al calcular el financiamiento. Por favor intenta de nuevo más tarde."


def _select_car_from_memory(
    llm_settings: LLMSettings,
    options: list[Car],
    selection: str,
    llm: BaseLLM | None = None,
):
    llm = llm or OpenAI(
        api_key=llm_settings.api_key,
        model=llm_settings.model,
        temperature=0,
    )
    cars = [car.model_dump() for car in options]
    input = f"""Give me the selected car stock ID as an int from the available
    options: input: {selection}, options: {cars}.
    Just give me the unique ID, no extra information, duplicates or characters
    like punctuation or whitespace.
    I will compare the ID with another int."""
    raw_output = llm.invoke(input)
    
    selected_id = int(re.search(r'\d+', raw_output).group())
    return next(car for car in options if car.stock_id == selected_id)


