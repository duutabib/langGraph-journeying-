from langchain_core.messages import AIMessage

from src.agents.narrator import NarratorAgent
from src.agents.editor_agents import EditorAgent



class TestNarratorAgent:
    """Tests for the Narrator agent."""

    def test_name_property(self, mock_model):
        agent = NarratorAgent(model=mock_model)
        assert agent.name == "narrator"

    def test_invoke_returns_valid_state_update(
        self,
        mock_model,
        populated_state,
    ):
        mock_model.invoke.return_value = AIMessage(
            content="Once upon a time..."
        )
        agent = NarratorAgent(model=mock_model)
        result = agent.invoke(populated_state)

        assert "messages" in result
        assert "chapters" in result
        assert "current_agent" in result
        assert result["current_agent"] == "narrator"
    
    def test_invoke_increments_chapter(
        self,
        mock_model,
        populated_state
    ):
        mock_model.invoke.return_value = AIMessage(
            content="Chapter content"
        )
        agent = NarratorAgent(model=mock_model)

        result = agent.invoke(populated_state)

        assert result['current_chapter'] == 2
        assert 2 in result["chapters"]
    
    def test_invoke_handles_error(self, mock_model,
    populated_state):
        mock_model.invoke.side_effect = Exception("API Error")
        agent = NarratorAgent(model=mock_model)

        result = agent.invoke(populated_state)

        assert "error" in result
        assert result["error_count"] == 1
    

class TestEditorAgent:
    """Test for the Editor agent."""

    def test_name_property(self, mock_model):
        agent = EditorAgent(model=mock_model)
        assert agent.name == "editor"
    
    def test_revision_extraction(self, mock_model,
    populated_state):
        mock_model.invoke.return_value = AIMessage(
            content=(
                "Feedback here\n\n"
                "REVISED: Improve chapter content"
            )
        )
        agent = EditorAgent(model=mock_model)

        result = agent.invoke(populated_state)

        # Editor should update current chapter with revision
        assert result["chapters"][1] == "Improve chapter content"