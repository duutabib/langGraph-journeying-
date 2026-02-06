from typing import Any
from langchain_core.messages import BaseMessage
from src.agents.base import BaseStoryAgent
from src.prompts.editor import EDITOR_SYSTEM_PROMPT



class EditorAgent(BaseStoryAgent):
    """
    The Editor agent reviews and improves written content.

    Responsibilities:
    - Check consistency with previous chapters
    - Improve prose quality
    - Ensure character voice consistency
    - Flag plot holes or inconsistencies
    """

    @property
    def name(self) -> str:
        return "editor"
    
    def get_system_prompt(self, state: dict[str, Any]) -> str:
        return EDITOR_SYSTEM_PROMPT.format(
            genre=state.get("genre", "fantasy"),
            chapter_count=len(state.get("chapters", {})),
        )

    def _process_response(
        self,
        state: dict[str, Any],
        response: BaseMessage
    ) -> dict[str, Any]:
        """ Process editor feedback and revisions."""
        content = response.content

        # Parse structured feedback if using structured output
        # otherwise, treat as revised chapter content
        current_chapter = state.get("current_chapter", 1)
        chapters = state.get("chapters", {}).copy()

        # Editor revises the current chapter
        if "REVISED:" in content:
            revised = content.split("REVISED:", 1)[1].strip()
            chapters[current_chapter] = revised
        
        return {
            "messages": [response],
            "chapters": chapters,
            "current_agent": self.name,
        }