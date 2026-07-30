"""Compatibility normalization for plotting parameters from legacy runs."""

from __future__ import annotations

from copy import deepcopy
from typing import Any


_LEGEND_LOCATION_ALIASES = {
    "top left": "upper left",
    "top right": "upper right",
    "bottom left": "lower left",
    "bottom right": "lower right",
}


def normalize_plotting_config(
    config: dict[str, Any],
    *,
    plotting_type: str,
) -> dict[str, Any]:
    """Return a normalized copy without mutating the run's loaded config.

    Older plotting YAML used plain-language legend locations and could omit
    ``legend_handles_case``. Those values are normalized at the execution
    boundary so historical ``master_config.yaml`` files remain unchanged.
    """

    normalized = deepcopy(config)
    default_case = {
        "bar_graph": "bar",
        "line_graph": "line",
        "MIC_graph": "mic",
    }.get(plotting_type, "line")
    normalized.setdefault("legend_handles_case", default_case)

    for plot_key in ("bar_plot", "line_plot"):
        plot_config = normalized.get(plot_key)
        if not isinstance(plot_config, dict):
            continue
        legend = plot_config.get("legend")
        if not isinstance(legend, dict):
            continue
        location = legend.get("loc")
        if isinstance(location, str):
            legend["loc"] = _LEGEND_LOCATION_ALIASES.get(
                location.casefold().strip(),
                location,
            )
    return normalized
