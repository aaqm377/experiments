"""Shared constants for normalized experiment plate layouts."""

from __future__ import annotations

import re


PLATE_LAYOUT_SCHEMA_VERSION = 1
PLATE_LAYOUT_CSV_FIELDS = (
    "schema_version",
    "run_id",
    "plate",
    "plate_name",
    "plate_type",
    "source_sheet",
    "source_block",
    "well",
    "row",
    "column",
    "occupied",
    "condition",
    "reporter",
    "selection",
    "parameter_1",
    "parameter_1_value",
    "parameter_1_units",
    "parameter_2",
    "parameter_2_value",
    "parameter_2_units",
    "replicate",
    "control",
    "reference",
    "unparsed_lines_json",
    "source_text",
    "source_fill_color",
    "semantic_source",
)
PLATE_LAYOUT_HASH_MARKER_TEMPLATE = (
    "<!-- normalized:plate-layout-sha256:{digest} -->"
)
PLATE_LAYOUT_HASH_MARKER = re.compile(
    r"<!-- normalized:plate-layout-sha256:([a-f0-9]{64}) -->"
)
