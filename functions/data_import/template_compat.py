"""Compatibility readers for legacy and current plate metadata templates."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd


def canonical_template_column(value: object) -> str:
    """Normalize a legacy display header to the pipeline's snake-case key."""

    text = str(value).strip()
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_").lower()


def read_template_metadata(
    path: str | Path,
    *,
    sheet_name: str | int = 0,
) -> pd.DataFrame:
    """Read template metadata with case-insensitive legacy column support."""

    template = pd.read_excel(path, sheet_name=sheet_name)
    normalized_columns = [
        canonical_template_column(column)
        for column in template.columns
    ]
    duplicates = sorted(
        {
            column
            for column in normalized_columns
            if normalized_columns.count(column) > 1
        }
    )
    if duplicates:
        raise ValueError(
            "Template columns collide after normalization: "
            + ", ".join(duplicates)
        )
    template.columns = normalized_columns
    if "position" not in template.columns:
        raise ValueError("Template workbook must contain a position column.")
    return template.set_index("position")
