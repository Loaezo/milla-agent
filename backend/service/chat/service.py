from abc import abstractmethod
from datetime import datetime
from pathlib import Path
from string import Template
from typing import Any, Protocol, override

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage
from langchain_core.runnables.config import RunnableConfig
from langchain_core.tools import BaseTool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph
from langgraph.store.memory import InMemoryStore
from loguru import logger

from backend.router.chat.models import UserQuery
from backend.service.chat.models import LLMSettings, ToolSettings
from backend.service.chat.tools import (
    calcular_financiamiento,
    consultar_catalogo,
    fuera_de_alcance,
    responder_info_kavak,
)


class BaseAgent(Protocol):
    name: str

    @abstractmethod
    async def chat(self, user_query: UserQuery) -> str:
        """Process an user's message and return a response."""
        raise NotImplementedError

    @abstractmethod
    def get_tools(self) -> list[BaseTool]:
        """Return the list of available tools for the Agent."""
        raise NotImplementedError

    @abstractmethod
    def get_system_prompt(self, path: Path) -> str:
        """Load the system message for the Agent."""
        raise NotImplementedError

    @abstractmethod
    def get_agent(
        self,
        llm_settings: LLMSettings,
        system_message_path: Path,
    ) -> CompiledStateGraph[Any, Any, Any, Any]:
        """Initialize the Agent with the LLM model and tools."""
        raise NotImplementedError


class MillaAgent(BaseAgent):
    name: str = "Milla"

    def __init__(
        self,
        llm_settings: LLMSettings | None = None,
        tool_settings: ToolSettings | None = None,
        agent: CompiledStateGraph | None = None,
    ):
        self.tool_settings = tool_settings or ToolSettings()  # type: ignore
        if agent is not None:
            self.agent = agent
            return
        _llm_settings = llm_settings or LLMSettings()  # type: ignore
        self.agent = self.get_agent(
            llm_settings=_llm_settings,
        )

    @override
    async def chat(self, user_query: UserQuery):
        config: RunnableConfig = {"configurable": {"thread_id": user_query.user_id}}
        user_message = HumanMessage(content=user_query.query)

        response = await self.agent.ainvoke(
            {"messages": [user_message]},
            config=config,
        )
        return response["messages"][-1].content

    def get_tools(self):
        return [
            consultar_catalogo,
            calcular_financiamiento,
            responder_info_kavak,
            fuera_de_alcance,
        ]

    def get_system_prompt(self, path: Path):
        try:
            today = datetime.now().strftime("%B %d, %Y")
            with open(path, "r") as f:
                template = Template(f.read())
                return template.substitute(name=self.name, today=today)
        except Exception as e:
            logger.error("Error loading system message {}", e)
            raise

    def get_agent(
        self,
        llm_settings: LLMSettings,
        system_message_path: Path = Path("backend/service/chat/SYSTEM.md"),
    ):
        model = init_chat_model(
            model=llm_settings.model,
            temperature=llm_settings.temperature,
            timeout=llm_settings.timeout,
            max_tokens=llm_settings.max_tokens,
            api_key=llm_settings.api_key.get_secret_value(),
        )

        return create_agent(
            model=model,
            tools=self.get_tools(),
            system_prompt=self.get_system_prompt(system_message_path),
            checkpointer=InMemorySaver(),
            store=InMemoryStore(),
        )
