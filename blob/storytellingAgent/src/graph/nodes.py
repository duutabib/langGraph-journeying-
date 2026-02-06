""" Node definitions for storytelling graph."""
from typing import any, Callable
from src.state.schemas import StoryState
from src.agents.base import AgentRegistry
import structlog


logger = structlog.get_logger()


def create_agent_node(agent_name: str) -> Callable[[StoryState], dict]:
    """
    Factory function to create a node from an
    agent. 

    This wraps the agent invocation with proper
    error handling and state management.
    """
    def node(state: StoryState) -> dict[str, any]:
        agent = AgentRegistry.get(agent_name)

        # Increment iteration count
        iteration = state.get(
         "iteration_count", 0  
        )  + 1

        # Invoke agent
        result = agent.invoke(state)
        result['iteration_count'] = iteration

        return result

    node.__name__ = f"{agent_name}_node"
    return node


def planning_node(state: StoryState) -> dict[str, any]:
    """
    Initial planning node that creates story
    outline.

    This node runs first and establishes the
    story structure before any content generation.
    """
    agent = AgentRegistry.get("planner")
    return agent.invoke(state)

def error_handler_node(state: StoryState) -> dict[str, any]:
    """
    Handle errors and attempt recovery.

    strategies:
    1. Retry the failed agent
    2. Skip to next agent
    3. Terminate with partial results
    """
    error = state.get("error")
    error_count = state.get("error_count", 0)

    logger.warning(
        "error_recovery",
        error=error,
        error_count=error_count,
        current_agent=state.get(
            "current_agent"
        ),
    )

    if error_count >= 3:
        # Too many errors, terminate
        return {
            "next_agent": "__end__",
            "error": f"Terminated after {error_count} errors. Last: {error}",
        }
    
    # clear error and retry
    return {
        "error": None,
        "next_agent": state.get("current_agent"),
    }


def completion_check_node(state: StoryState) -> dict[str, any]:
    """
    Check if the story is complete.

    Returns state update indicating next step.
    """
    current = state.get("current_chapter", 0)
    total = state.get("total_chapters", 10)


    if current >= total:
        logger.info("story_complete", chapters=current)
        return {"next_agent": "finalizer"}

    return {"next_agent": "narrator"}
    
