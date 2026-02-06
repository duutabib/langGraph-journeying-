# Character development agent

from typing import any
import json
from langchain_core.messages import BaseMessage
from src.agents.base import BaseStoryAgent
from src.prompts.character import CHARACTER_SYSTEM_PROMPT


class CharacterAgent(BaseStoryAgent):
    """
    The character agent develops and maintains
    character profiles.

    Responsibilities:
    - Create detailed character profiles
    - Track character arcs across chapters
    - Ensure character consistency
    - Develop character relationships
    """

    @property
    def name(self) -> str:
        return "character"

    def get_system_prompt(self, state: dict[str, any]) -> dict[str, any]:
        existing_chars = list(state.get("characters", {}).keys())
        return CHARACTER_SYSTEM_PROMPT.format(
            genre=state.get("genre", 
            "fantasy"),
            existing_characters=", ".join(
                existing_chars
            ) or "None yet",
        )


    def _process_response(
        self,
        state: dict[str, any],
        response: BaseMessage
    ) -> dict[str, any]:

        """Extract character information from
        response."""
        content = response.content

        # Attempt to parse structured characters data
        characters = state.get("characters", {}).copy()

        try:
            # Try to extract JSON character data
            if "```json" in content:
                json_str = content.split(
                    "```json")[1].split("```")[0]
                new_chars = json.loads(json_str)
                characters.update(new_chars)
        except (json.JSONDecodeError, IndexError):
            # Fall back to unstructured update
            pass


        return {
            "messages": [response],
            "characters": characters,
            "current_agent": self.name,
        }
         

