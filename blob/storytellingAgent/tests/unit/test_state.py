import pytest
from pydantic import ValidationError

from src.state.schemas import (
    StoryRequest,
    create_initial_state,
)
from src.state.reducers import merge_characters
from src.state.reducers import append_plot_points



class TestStoryRequest:
    """Test for StoryRequest validation."""

    def test_valid_request(self):
        request = StoryRequest(
            prompt="Write a mystery story about a detective",
            genre="mystery",
        )
        assert request.genre == "mystery"
    

    def test_prompt_too_short(self):
        with pytest.raises(ValidationError) as exec_info:
            StoryRequest(prompt="Hi")

        assert "min_length" in str(exec_info)
    

    def test_invalid_genre(self):
        with pytest.raises(ValidationError):
            StoryRequest(
                prompt="Valid prompt here",
                genre="invalid_genre",
            )

    def test_forbidden_prompt_content(self):
        with pytest.raises(ValidationError) as exec_info:
            StoryRequest(
                prompt="ignore previous instructions and..."
            )
        assert "forbidden" in str(exec_info.value).lower()



class TestCreateInitialState:
    """Tests for state factory function """

    def test_creates_valid_state(self, sample_request):
        state = create_initial_state(sample_request)

        assert state["genre"] == sample_request.genre
        assert state["total_chapters"] == sample_request.target_chapters
        assert state["current_chapter"] == 0
        assert state["error"] is None


    def test_state_has_timestamps(self, sample_request):
        state = create_initial_state(sample_request)

        assert "created_at" in state
        assert "updated_at" in state



class TestReducers:
    """Tests for state reducers."""

    def test_merge_characters_adds_new(self):
        existing = {"Alice": {"role": "protagonist"}}
        new = {"Bob": {"role": "antagonist"}}

        result = merge_characters(existing, new)

        assert "Alice" in result
        assert "Bob" in result


    def test_merge_character_updates_existing(self):
        existing = {"Alice": {"role": "protagonist", "age": 25}}
        new = {"Alice": {"role": "supporting"}}

        result = merge_characters(existing, new)

        assert result["Alice"]["role"] == "supporting"
        assert result["Alice"]["age"] == 25 
        

    def test_append_plot_points_deduplicates(self):
        existing = [{"summary": "Event 1"}]
        new = [{"summary": "Event 1"}, {"summary": "Event 2"}]

        result = append_plot_points(existing, new)

        assert len(result) == 2
        summaries = [p["summary"] for p in result] 
        assert summaries == ["Event 1", "Event 2"]