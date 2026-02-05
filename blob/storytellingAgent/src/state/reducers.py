""" Custom reducers for complex state updates. """
from typing import Any


def merge_characters(
    existing: dict[str, Any],
    new: dict[str, Any]
) -> dict[str, Any]:
    """
    Merge character dict, update existing characters
    and add new ones.
    """
    result = existing.copy()
    for name, char_data in new.items():
        if name in result:
            # update existing character, preserving fields not in new
            result[name] = {**result[name], **char_data}
        else:
            result[name] = char_data
    return result



def append_plot_points(
    existing: list[dict],
    new: list[dict],
) -> list[dict]:
    """ Append new plot points, avoid duplicates by summary."""
    existing_summaries = {p.get("summary") for p in existing}
    result = existing.copy()
    for point in new:
        if point.get("summary") not in existing_summaries:
            result.append(point)
    return result

