from loguru import logger
import pandas as pd
from langchain.tools import ToolRuntime, tool
from pydantic import BaseModel, Field, computed_field

from backend.service.chat.models import Car, CarOptions


class CatalogQuery(BaseModel):
    kilometers: int | None = Field(
        None,
        description="El kilometraje máximo del auto.",
    )
    max_price: float | None = Field(
        None,
        description="""
        El precio máximo del auto en Pesos Mexicanos. Si el usuario dice cosas
        vagas como "barato", caro, accesible, este campo se queda nulo.""",
    )
    make: str | None = None
    model: str | None = None
    min_year: int | None = None
    bluetooth: bool | None = Field(
        None,
        description="Si cuenta con conectividad bluetooth.",
    )
    car_play: bool | None = Field(
        None,
        description="Si cuenta con Apple CarPlay o Android Auto.",
    )
    stock_id: int | None = Field(
        None,
        description="""El ID del auto que el usuario ha elegido. Llena este
        valor sólo cuando se ha elegido un auto, no cuando hay varias opciones
        y se están evaluando distintas opciones.""",
    )

    @property
    def no_filter_provided(self) -> bool:
        return all(
            (
                self.kilometers is None,
                self.max_price is None,
                self.make is None,
                self.model is None,
                self.min_year is None,
                self.bluetooth is None,
                self.car_play is None,
            )
        )


@tool(args_schema=CatalogQuery)
def consultar_catalogo(
    runtime: ToolRuntime,
    kilometers: int | None = None,
    max_price: float | None = None,
    make: str | None = None,
    model: str | None = None,
    min_year: int | None = None,
    bluetooth: bool | None = None,
    car_play: bool | None = None,
    stock_id: int | None = None,
):
    """Busca y filtra el inventario de autos Kavak disponibles. Usa esta
    herramienta sólo  Si te piden algo acerca del catálogo, para encontrar
    modelos, marcas, año, kilometraje, precio, etc de los autos. Da la
    respuesta en viñetas como una lista de opciones disponibles en markdown,
    incluyendo el stock_id. Siempre usa esta herramienta para verificar que el
    auto que escogió el usuario es el correcto, y hasta que te lo confirme,
    llama a la herramienta `calcular_financiamiento`"""
    try:
        query_model = CatalogQuery(
            kilometers=kilometers,
            max_price=max_price,
            make=make,
            model=model,
            min_year=min_year,
            bluetooth=bluetooth,
            car_play=car_play,
            stock_id=stock_id,
        )
        logger.info(f"Checking catalog for query {query_model.model_dump(exclude_none=True)}")
        df_catalog = load_catalog()
        if query_model.no_filter_provided:
            return get_default_options(df_catalog=df_catalog)
        df_options = _filter_cars(df_catalog, query_model)
        options = CarOptions(cars=[Car(**row) for _, row in df_options.iterrows()])
        runtime.store.put(("car_options",), "selected_cars", options)
        return f"Los resultados son: {df_options.to_string()}"
    except Exception as e:
        logger.error(f"Error loading caralog: {e}")
        return f"Hubo un problema: {e}"


def load_catalog(filepath="backend/service/chat/stock.csv") -> pd.DataFrame:
    """Loads the CSV, cleans column names, and ensures correct types."""
    df = pd.read_csv(filepath)
    df.columns = df.columns.str.lower().str.replace(" ", "_")
    feature_columns = ["bluetooth", "car_play"]
    df[feature_columns] = df[feature_columns].fillna("No")
    for col in feature_columns:
        df[col] = df[col].astype(str).str.lower().str.strip().str.contains("sí")

    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df["km"] = pd.to_numeric(df["km"], errors="coerce")
    df.dropna(subset=["price"], inplace=True)
    return df


def _filter_cars(df: pd.DataFrame, query: CatalogQuery, n=5) -> pd.DataFrame:
    """Filters the DataFrame based on provided criteria."""
    mask = pd.Series(True, index=df.index)
    if query.make:
        mask &= df["make"].str.lower() == query.make.lower()
    if query.model:
        model_mask = df["model"].str.lower().str.contains(query.model.lower(), na=False)
        model_mask |= (
            df["version"].str.lower().str.contains(query.model.lower(), na=False)
        )
        mask &= model_mask

    if query.max_price is not None:
        mask &= df["price"] <= query.max_price
    df["year"] = pd.to_numeric(df["year"], errors="coerce")

    if query.min_year is not None:
        mask &= df["year"] >= query.min_year

    if query.bluetooth:
        mask &= df["bluetooth"] == query.bluetooth

    if query.car_play:
        mask &= df["car_play"] == query.car_play

    return df[mask].head(n)


def get_default_options(df_catalog: pd.DataFrame, n: int = 5) -> str:
    """Returns a default set of options from the catalog ordered by price."""
    q25_price = df_catalog["price"].quantile(0.25)
    results = _filter_cars(
        df_catalog,
        query=CatalogQuery(max_price=q25_price),  # type: ignore
        n=n,
    )
    options = results.head(n)[["make", "model", "year", "price"]]
    return options.to_string(index=False)
