"""Base agent class for all storytelling agents..."""

from abc import ABC, abstractmethod
from typing import Any
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage
from langchain_core.tools import BaseTool
import structlog

logger = structlog.get_logger()


class BaseStoryAgent(ABC):
    """
    Abstract base class for all story agents.

    Provides common functionality:
    - Model binding with tools
    - Consistent invocation pattern
    - Logging and error handling
    - State update formatting
    """

    def __init__(
        self, 
        model: BaseChatModel,
        tools: list[BaseTool] | None = None, 
        max_retries: int = 2, 

    ): 
        self._model = model
        self._tools = tools or []
        self._max_retries = max_retries


        # Bind tools if provided
        if self._tools:
            self._bound_model = model.bind_tools(self._tools)
        else:
            self._bound_model= model
        
    @property
    @abstractmethod
    def name(self) -> str:
        """ Unique identifier for this agent."""
        pass

    @abstractmethod
    def get_system_prompt(self, state: dict[str, Any]) -> str:
        """
        Generate the system prompt based on current state.

        This allows dynamic prompts that incorporate context.
        """
        pass


    def _format_context(self, state: dict[str, Any]) -> str:
        """ Format relevant state as context for the agent. """
        context_parts = []
        
        if state.get("outline"):
            context_parts.append(f"## Story Outline \n{state['outline']}")

        if state.get("characters"):
            chars = "\n".join(
                f"- {name}: {data.get('role', 'unknown role')}"
                for name, data in state["characters"].items()
            )
            context_parts.append(f"## Characters\n{chars}")


        if state.get("chapters"):
            latest = max(state["chapters"].keys())
            context_parts.append(
                f"## Latest Chapter ({latest})\n{state['chapters'][latest]
                [:500]}...."
            )

        return "\n\n".join(context_parts)
            

    def _build_messages(self, state: dict[str, Any]) -> list[BaseMessage]:
        """ Build the message list for model invocation. """
        system_prompt = self.get_system_prompt(state)
        context = self._format_context(state)

        messages = [
            SystemMessage(content=f"{system_prompt}\n\n{context}"),
        ]
        # Add conversations history (last N messages to manage context)
        history = state.get("messages", [])[-10:]
        messages.extend(history)

        return messages



    def invoke(self, state: dict[str, Any]) -> dict[str, Any]:
        """
        Execute the agent's logic and return state updates.

        Returns a partial state dict that will be merged with current state.
        """
        logger.info(
            "agent_invoked",
            agent=self.name,
            current_chapter=state.get("current_chapter"),
            iteration=state.get("iteration_count"),

        )

        try:
            messages = self._build_messages(state)
            response = self._bound_model.invoke(messages)

            # Process tool calls if any
            if hasattr(response, "tool_calls") and response.tool_calls:
                return self._handle_tool_calls(state, response)

            return self._process_response(state, response)

        except Exception as e:
            logger.error("agent_error", agent=self.name, error=str(e))
            return {
                "error": f"{self.name} failed: {str(e)}",
                "error_count": state.get("error_count", 0) + 1, 
            }

    def _handle_tool_calls(
        self,
        state: dict[str, Any],
        response: BaseMessage,
    ) -> dict[str, Any]:
        """ Process tool calls from the model response."""
        # Override in subclasses that use tools
        return self._process_response(state, response)

    
    @abstractmethod
    def _process_response(
        self,
        state: dict[str, Any],
        response: BaseMessage
    ) -> dict[str, Any]:
        """
        Process the model response and return state updates.

        Each agent implements this extract relevant informations
        from the response and format state updates.
        """
        pass

class AgentRegistry:
    """ Registry for managing agent instances. """

    _agents: dict[str, BaseStoryAgent] = {}

    @classmethod
    def register(cls, agent:BaseStoryAgent) -> None:
        cls._agents[agent.name] = agent


    @classmethod
    def get(cls, name: str) -> BaseStoryAgent:
        if name not in cls._agents:
            raise KeyError(f"Agent '{name}' not registered")
        return cls._agents[name]

    @classmethod
    def all(cls) -> dict[str, BaseStoryAgent]:
        return cls._agents.copy()


    