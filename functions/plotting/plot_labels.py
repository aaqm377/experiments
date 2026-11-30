"""Presentation-only plot labels and numeric formatting."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pandas as pd


X_LABEL_FIELDS = (
    "condition",
    "reporter",
    "condition_reporter",
    "parameter_1",
    "parameter_2",
)


def is_analysis_plot(relative_path: Path, producer: object = None) -> bool:
    """Identify analysis plots using index metadata or their results location."""
    return (
        isinstance(producer, Mapping) and producer.get("stage") == "data_analysis"
    ) or relative_path.parts[:1] == ("analysis",)


def format_fold_change_value(value: float) -> str:
    """Show at most one decimal place without displaying negative zero."""
    text = f"{value:.1f}".removesuffix(".0")
    return "0" if text == "-0" else text


def normalize_x_label_fields(value: object) -> dict[str, bool] | None:
    """Normalize a configured label checklist, or return ``None`` for fallback."""
    if not isinstance(value, Mapping):
        return None
    return {field: bool(value.get(field, False)) for field in X_LABEL_FIELDS}


def configured_x_label_fields(config: Mapping[str, Any]) -> dict[str, bool] | None:
    """Prefer Step 4 settings while supporting historical transform configs."""
    bar_plot = config.get("bar_plot")
    if isinstance(bar_plot, Mapping):
        configured = normalize_x_label_fields(bar_plot.get("x_label_fields"))
        if configured is not None:
            return configured
    return normalize_x_label_fields(config.get("plotting_label"))


def _blank(value: object) -> bool:
    return value is None or pd.isna(value) or str(value).strip() == ""


def _text(value: object) -> str:
    return "" if _blank(value) else str(value).strip()


def _number(value: object) -> str:
    if _blank(value):
        return ""
    try:
        return f"{float(value):g}"
    except (TypeError, ValueError):
        return _text(value)


def _parameter_label(row: Mapping[str, object], prefix: str) -> str:
    name = _text(row.get(prefix))
    value = _number(row.get(f"{prefix}_value"))
    units = _text(row.get(f"{prefix}_units"))
    if not name and not value and not units:
        return ""
    return f"{name} ({value}{units})" if value or units else name


def label_metadata(row: Mapping[str, object]) -> dict[str, str]:
    """Return each selectable x-label part for one canonical metadata row."""
    condition = _text(row.get("condition"))
    reporter = _text(row.get("reporter"))
    return {
        "condition": condition,
        "reporter": reporter,
        "condition_reporter": (
            f"{condition} ({reporter})" if condition and reporter else condition or reporter
        ),
        "parameter_1": _parameter_label(row, "parameter_1"),
        "parameter_2": _parameter_label(row, "parameter_2"),
    }


def format_x_label(row: Mapping[str, object], fields: Mapping[str, bool]) -> str:
    """Format one display label without affecting data identity or grouping."""
    metadata = label_metadata(row)
    return "\n".join(
        metadata[field]
        for field in X_LABEL_FIELDS
        if fields.get(field, False) and metadata[field]
    )


def frame_x_labels(frame: pd.DataFrame, fields: Mapping[str, bool] | None) -> list[str]:
    """Build labels from metadata, falling back to legacy exported labels."""
    if fields is None:
        if "plotting_label" in frame.columns:
            return [str(value) for value in frame["plotting_label"].tolist()]
        return [str(value) for value in frame.get("unique_label", []).tolist()]
    return [format_x_label(row, fields) for _, row in frame.iterrows()]
