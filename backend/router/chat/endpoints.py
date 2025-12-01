from typing import Annotated

from fastapi import APIRouter, Depends, Form, Response
from loguru import logger
from twilio.twiml.messaging_response import MessagingResponse

from backend.router.chat.models import UserQuery
from backend.service.chat import get_milla_agent
from backend.service.chat.service import BaseAgent

router = APIRouter(
    prefix="/chat",
    tags=["chat"],
)
AGENT_DEP = Annotated[BaseAgent, Depends(get_milla_agent)]


@router.post("/whatsapp")
async def chat(
    agent: AGENT_DEP,
    Body: Annotated[str, Form()],
    WaId: Annotated[str, Form()],
):
    resp = MessagingResponse()
    try:
        logger.info("Received message from user via WhatsApp")
        user_query = UserQuery(user_id=WaId, query=Body)
        agent_response = await agent.chat(user_query=user_query)
        resp.message(agent_response)
        return Response(content=str(resp), media_type="application/xml")
    except Exception as e:
        logger.error(f"An unexpected error happened: {e}")
