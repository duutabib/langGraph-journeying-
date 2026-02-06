from typing import Any
from langchain_core.messages import BaseMessage
from src.agents.base import BaseStoryAgent
from src.prompts.narrator import NARRATOR_SYSTEM_PROMPT



class NarratorAgent(BaseStoryAgent):
    """
    The Narrator agent is responsible for writing story chapters.

    it takes the outline, characters, and previous chapters to
    generate coherent narrative content.
    """

    @property
    def name(self) -> str:
        return "narrator"

    def get_system_prompt(self, state: dict[str, Any]) -> str:
        return NARRATOR_SYSTEM_PROMPT.format(
            genre=state.get("genre", "fantasy"),
            tone=state.get("tone", "neutral"),
            target_audience=state.get("target_audience", "adult"),
            current_chapter=state.get("current_chapter", 1), 
            total_chapters=state.get("total_chapters", 10)
        )

    def _process_response(
        self,
        state: dict[str, Any],
        response: BaseMessage,
    ) -> dict[str, Any]:
        """ Extract chapter content from narrator response."""
        content = response.content
        current_chapter= state.get("current_chapter", 0) + 1


        # Update chapters dict
        chapters = state.get("chapters", {}).copy()
        chapters[current_chapter] = content


        return {
            "messages": [response],
            "chapters": chapters,
            "current_chapter": current_chapter,
            "current_agent": self.name,
            "update_at": self.__get_timestamp(),
        }

    def __get_timestamp(self) -> str:
        from datetime import datetime, timezone
        return datetime.now(timezone).isoformat()
