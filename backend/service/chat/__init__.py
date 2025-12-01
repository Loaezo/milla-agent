from backend.service.chat.service import MillaAgent
from loguru import logger

_MILLA_AGENT_INSTANCE: MillaAgent | None = None


def get_milla_agent():
    global _MILLA_AGENT_INSTANCE
    if _MILLA_AGENT_INSTANCE is None:
        logger.info("Initializing MillaAgent")
        _MILLA_AGENT_INSTANCE = MillaAgent()
    return _MILLA_AGENT_INSTANCE
