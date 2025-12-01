from langchain_core.tools import BaseTool
from loguru import logger


def fuera_de_alcance():
    """Notifica que la pregunta del cliente está fuera del alcance de Milla.
    Usa esta herramienta si la consulta NO está relacionada con autos,
    Kavak, financiamiento, o el propio funcionamiento de Milla."""
    logger.info("Handling out of scope query")
    return "Lo siento, pero no puedo ayudarte con esa consulta ya que está fuera de mi alcance."
