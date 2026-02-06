""" Edge and routing logic for the storytelling graph"""

from typing import Literal
from src.state.schemas import StoryState


def route_after_planning(
    state: StoryState
) -> Literal["character", "error_handler"]:
    """ Route after planning completes."""
    if state.get("error"):
        return "error_handler"
    return "character" 


def route_after_narrator(
    state: StoryState
) -> Literal["editor", "completion_check", 
"error_handler"]:
    """ Route after narrator writes a chapter.
    """
    if state.get("error"):
        return "error_handler"
    
    # send every chapter through editor
    return "editor"


def route_after_editor(
    state: StoryState
) -> Literal["completion_check",
"error_handler"]:
    """ Route after editor reviews."""
    if state.get("error"):
        return "error_handler"
    return "completion_check"

def route_completion(
    state: StoryState
) -> Literal["narrator", "finalizer", 
"__end__"]:
    """ Route based on completion status."""
    if state.get("error"):
        return "error_handler"

    next_agent = state.get("next_agent", "__end__")

    if next_agent == "finalizer":
        return "finalizer"
    
    elif next_agent == "narrator":
        return "narrator"
    return "__end__"


def route_from_error(
    state: StoryState
) -> Literal["narrator", "editor",
"character", "planner", "__end__"]:
    """ Route after error handling."""
    next_agent = state.get("next_agent", "__end__")

    valid_agents = {"narrator", "editor",
    "character", "planner"}
    if next_agent in valid_agents:
        return next_agent
    return "__end__"