"""Experiment reporting helpers."""

from typing import Any


def generate_experiment_hub(*args: Any, **kwargs: Any):
    """Load and call the HTML report generator without eager module imports."""
    from .html_report import generate_experiment_hub as _generate_experiment_hub

    return _generate_experiment_hub(*args, **kwargs)


__all__ = ["generate_experiment_hub"]
