""" Pytest fixtures for testing."""

from contextlib import contextmanager
import pytest
from unittest.mock import Mock, AsyncMock, MagicMock
from langchain_core.messages import AIMessage


from src.config.settings import Settings
from src.state.schemas import (
    StoryState, 
    create_initial_state, 
    StoryRequest
)
from src.agents.base import AgentRegistry


@pytest.fixture
def mock_settings():
    """ Mock settings for testing."""
    return Settings(
        anthropic_api_key="placeholder",
        model_name="claude-sonnet-4---",
        log_level="DEBUG",
    )

@pytest.fixture
def mock_model():
    """Mock language model."""
    model = MagicMock()
    model.invoke.return_value = AIMessage(content="Test response")
    model.bind_tools.return_value = model
    return model


@pytest.fixture
def mock_async_model():
    """Mock async language model."""
    model = MagicMock()
    model.ainvoke = AsyncMock(return_value=AIMessage(content="Test response"))
    model.bind_tools.return_value = model
    return model


@pytest.fixture
def sample_request():
    """ Sample story request for testing."""
    return StoryRequest(
        prompt="Write a story about a brave knight",
        genre="fantasy",
        tone="neutral",
        target_chapters=3,
    )

@pytest.fixture
def initial_state(sample_request):
    """Initial state for testing."""
    return create_initial_state(sample_request)


@pytest.fixture
def populated_state():
    """State with some content for testing mid-graph
    scenarios."""
    return StoryState(
        messages=[],
        title="The Brave Knight",
        genre="fantasy",
        tone="neutral",
        target_audience="adult",
        outline="A knight embraks on a quest...",
        chapters={1: "Chapter 1 content..."},
        current_chapter=1,
        total_chapters=3,
        characters={
            "Sir Galahad":{
                "name": "Sir Galahad",
                "role": "protagonist",
                "traits": ["brave", "honorable"],
                "backstory": "A noble knight...",
                "arc": "Learns humility",
            }
        },
        plot_points=[],
        world_description="A medieval fantasy world",
        current_agent="narrator",
        next_agent=None,
        iteration_count=5,
        error=None,
        error_count=0,
        created_at="2024-01-01T00:00:00",
        updated_at="2024-01-01T00:00:00",
    )


@pytest.fixture(autouse=True)
def clear_registry():
    """Clear agent registry before each test."""
    AgentRegistry._agents.clear()
    yield
    AgentRegistry._agents.clear()


