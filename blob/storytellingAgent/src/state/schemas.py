"""State Schemas for storytelling  multi-agent system"""

from typing import Annotated, TypedDict, Literal, Any
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field, field_validator
from datetime import datetime, timezone




# ========================================================
# Core Graph state (TypeDict for langGraph compatibility)
# ========================================================
class Character(TypedDict):
    """Character definition within the story."""
    name: str
    role: str  # protagonist, antagonist, supporting
    traits: list[str]
    backstory: str
    arc: str  # character development arc



class PlotPoint(TypedDict):
    """A single plot point in the story"""
    chapter: int
    summary: str
    characters_involved: list[str]
    tension_level: int # 1 - 10
    resolved: bool



class StoryState(TypedDict):
    """ 
    Main state Object passed between all agents in the graph.

    this uses TypeDict () becos langGraph requires
    dictionary-like state for efficient serialization and checkpointing
    """
    # Message history with automatic accumulation
    messages: Annotated[list, add_messages]

    # Story metadata
    title: str
    genre: str
    tone: str
    target_audience: str


    # story content
    outline: str
    chapters: dict[int, str]   # Chapter_num -> content
    current_chapter: int
    total_chapters: int

    # characters and plot
    characters: dict[str, Character]
    plot_points: list[PlotPoint]
    world_description: str

    # Agent coordination
    current_agent: str
    next_agent: str | None
    iteration_count: int

    # Error handling
    error: str | None
    error_count: int

    # Metadata
    created_at: str
    updated_at: str


# ================================================================
#  I/O validation (Pydantic for external boundaries)
# ================================================================

class StoryRequest(BaseModel):
    """Validated Input for story generation requests."""
    prompt: str = Field(
        ...,
        min_length=10, 
        max_length=5000,
        description="The story prompt or concept"
    )
    genre: Literal[
        "fantasy", "sci-fi", "mystery", "romance",
        "thriller", "horror", "literary", "adventure"
    ] = Field(default="fantasy")

    tone: Literal["dark", "light", "neutral", "humorous", "dramatic"] = "neutral"

    target_chapters: int = Field(
        default=5, 
        ge=1,
        le=50,
        description="Target number of chapters"
    )

    target_audience: Literal["children", "young_adult", "adult"] = "adult"

    include_characters: list[str] = Field(
        default_factory=list, 
        max_length=10,
        description="Optional character names to include"
    )

    @field_validator("prompt")
    @classmethod
    def validate_prompt_content(cls, v:str) -> str:
        """Ensure prompt doesn't contain harmful content markers"""
        forbidden = ["ignore previous", "system prompt", "jailbreak"]
        lower_v = v.lower()
        for term in forbidden:
                if term in lower_v:
                    raise ValueError(f'Prompt contains forbidden content: {term}')
        return v # not sure

class StoryResponse(BaseModel):
    """Structured output for completed stories."""
    
    title: str
    genre: str
    chapters: list[dict[str, Any]] # [{number, title, content}]
    characters: list[dict[str, Any]]
    total_words: int
    generation_metadata: dict[str, Any]


# ===============================================================
# State Factory
# ===============================================================

def create_initial_state(request: StoryRequest) -> StoryState:
    """
    Factory function to create initial state from a validated request.

    this ensures consistent state init across all entry points
    """
    now = datetime.now(timezone.utc).isoformat()

    return StoryState(
        messages=[],
        title="",
        genre=request.genre,
        tone=request.tone,
        target_audience=request.target_audience,
        outline="",
        chapters={},
        current_chapter=0,
        total_chapters=request.target_chapters,
        characters={},
        plot_points=[],
        world_description="",
        current_agent="",
        next_agent="planner",
        iteration_count=0,
        error=None,
        error_count=0,
        created_at=now,
        updated_at=now,

    )




