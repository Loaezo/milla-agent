import re

from bs4 import BeautifulSoup, Comment
from httpx import AsyncClient
from langchain.tools import tool
from loguru import logger
from functools import lru_cache
from backend.service.chat.models import ToolSettings


@tool
async def responder_info_kavak() -> str:
    """Proporciona información verificada y esencial sobre la propuesta de
    valor de Kavak. Úsala para responder preguntas sobre la certificación,
    garantía, proceso de compra y venta de autos, o preguntas en general de Kavak."""
    try:
        logger.info("Requesting value from Kavak's URL...")
        response = await get_data_from_url()
        return _clean_html(response)
    except Exception:
        return (
            "La información no está disponible en este momento. "
            "Por favor, intenta más tarde"
        )

@lru_cache(maxsize=3)
async def get_data_from_url() -> str:
    """Fetch the raw data from the value URL."""
    _settings = ToolSettings()  # type: ignore
    client = AsyncClient()
    response = await client.get(_settings.values_url)
    return response.text


def _clean_html(html_content: str) -> str:
    """
    Parses an HTML string, extracts the main article content, and removes noise
    like tags, extra whitespace, and comments to prepare it for an LLM.

    Args:
        html_content: The raw HTML string obtained from httpx.

    Returns:
        A cleaned, structured string containing only the readable text.
    """
    soup = BeautifulSoup(html_content, "html.parser")
    main_content_div = soup.find("div", class_="post-content")

    if not main_content_div:
        main_content_div = soup.find("body")
        if not main_content_div:
            return "Error: Could not find the main content block to parse."

    for element in main_content_div(["script", "style", "noscript"]):
        element.decompose()

    for comment in main_content_div.find_all(
        string=lambda text: isinstance(text, Comment)
    ):
        comment.extract()

    clean_text = main_content_div.get_text(separator="\n", strip=True)
    clean_text = clean_text.replace("\u200b", "")

    clean_text = re.sub(r"[\r\n]{2,}", "\n\n", clean_text)
    clean_text = re.sub(r"[ \t]+", " ", clean_text)

    title = "No title found"
    raw_title = soup.find("title")
    if raw_title is not None:
        title = raw_title.text.strip()

    description = "No Description Found"

    description_tag = soup.find("meta", attrs={"name": "description"})
    if description_tag is not None:
        raw_description = description_tag.get("content", "")
        if isinstance(raw_description, str):
            description = raw_description.strip()

    final_output = f"DOCUMENT TITLE: {title}\n"
    final_output += f"DOCUMENT DESCRIPTION: {description}\n"
    final_output += "----------------------------------------\n"
    final_output += clean_text

    return final_output
