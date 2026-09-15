"""Planning-only experimental-condition tables for the main hub."""

from __future__ import annotations

import csv
from io import StringIO
from pathlib import Path
from typing import Any, Iterable, Mapping


CONDITION_PLAN_COLUMNS = (
    "Condition",
    "Reporter",
    "Selection",
    "Inducer 1",
    "Inducer 1 Concentration",
    "Inducer 2",
    "Inducer 2 Concentration",
    "Note",
)
CONDITION_PLAN_START_MARKER = "<!-- condition-plan:start -->"
CONDITION_PLAN_END_MARKER = "<!-- condition-plan:end -->"


def empty_condition_plan(row_count: int = 6) -> list[dict[str, str]]:
    """Return blank rows with a stable Markdown/export column order."""

    if row_count < 1:
        raise ValueError("Condition plans require at least one editable row.")
    return [dict.fromkeys(CONDITION_PLAN_COLUMNS, "") for _ in range(row_count)]


def condition_plan_editor_rows(
    value: Any,
    *,
    minimum_rows: int = 6,
) -> list[dict[str, str]]:
    """Return persisted plan rows padded for the editable setup table."""

    if minimum_rows < 1:
        raise ValueError("Condition plans require at least one editable row.")
    rows = [dict(row) for row in normalize_condition_plan(value)]
    padding = minimum_rows - len(rows)
    if padding > 0:
        rows.extend(empty_condition_plan(padding))
    return rows


def _row_records(value: Any) -> Iterable[Mapping[str, Any]]:
    if value is None:
        return ()
    if hasattr(value, "to_dict"):
        records = value.to_dict(orient="records")
        return records if isinstance(records, list) else ()
    if isinstance(value, Mapping):
        columns = {
            str(key): list(items)
            for key, items in value.items()
            if isinstance(items, (list, tuple))
        }
        row_count = max((len(items) for items in columns.values()), default=0)
        return tuple(
            {
                column: items[index] if index < len(items) else ""
                for column, items in columns.items()
            }
            for index in range(row_count)
        )
    if isinstance(value, (list, tuple)):
        return tuple(row for row in value if isinstance(row, Mapping))
    raise TypeError("Condition plan data must be a table or row mappings.")


def normalize_condition_plan(value: Any) -> tuple[dict[str, str], ...]:
    """Normalize editor output and omit rows that remain completely blank."""

    normalized = []
    for row in _row_records(value):
        record = {
            column: "" if row.get(column) is None else str(row.get(column)).strip()
            for column in CONDITION_PLAN_COLUMNS
        }
        if any(record.values()):
            normalized.append(record)
    return tuple(normalized)


def _markdown_value(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\r\n", "<br>")
        .replace("\n", "<br>")
    )


def _split_markdown_row(line: str) -> tuple[str, ...]:
    """Split one generated Markdown table row while honoring escaped pipes."""

    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        raise ValueError("Condition-plan table rows must start and end with '|'.")
    values: list[str] = []
    current: list[str] = []
    escaped = False
    for character in stripped[1:-1]:
        if escaped:
            current.append(character)
            escaped = False
        elif character == "\\":
            escaped = True
        elif character == "|":
            values.append("".join(current).strip())
            current = []
        else:
            current.append(character)
    if escaped:
        current.append("\\")
    values.append("".join(current).strip())
    return tuple(values)


def load_condition_plan_from_note(note_path: Path | str) -> tuple[dict[str, str], ...]:
    """Read the generated condition-plan block from a canonical experiment note."""

    path = Path(note_path).resolve()
    text = path.read_text(encoding="utf-8")
    start_count = text.count(CONDITION_PLAN_START_MARKER)
    end_count = text.count(CONDITION_PLAN_END_MARKER)
    if start_count == 0 and end_count == 0:
        return ()
    if start_count != 1 or end_count != 1:
        raise ValueError(f"Invalid condition-plan markers in {path}")
    start = text.index(CONDITION_PLAN_START_MARKER) + len(CONDITION_PLAN_START_MARKER)
    end = text.index(CONDITION_PLAN_END_MARKER, start)
    table_lines = [
        line for line in text[start:end].splitlines() if line.strip().startswith("|")
    ]
    if len(table_lines) < 2:
        return ()
    header = _split_markdown_row(table_lines[0])
    if header != CONDITION_PLAN_COLUMNS:
        raise ValueError(f"Unexpected condition-plan columns in {path}")
    rows = []
    for line in table_lines[2:]:
        values = _split_markdown_row(line)
        if len(values) != len(CONDITION_PLAN_COLUMNS):
            raise ValueError(f"Invalid condition-plan row in {path}")
        rows.append(
            {
                column: value.replace("<br>", "\n")
                for column, value in zip(CONDITION_PLAN_COLUMNS, values)
            }
        )
    return normalize_condition_plan(rows)


def condition_plan_table_markdown(value: Any) -> str:
    """Render the planning table using the experiment-note column layout."""

    rows = normalize_condition_plan(value)
    header = "| " + " | ".join(CONDITION_PLAN_COLUMNS) + " |"
    separator = "| " + " | ".join("---" for _ in CONDITION_PLAN_COLUMNS) + " |"
    body = [
        "| "
        + " | ".join(_markdown_value(row[column]) for column in CONDITION_PLAN_COLUMNS)
        + " |"
        for row in rows
    ]
    return "\n".join((header, separator, *body))


def condition_plan_markdown(value: Any, *, title: str) -> str:
    """Return a standalone Markdown export for one condition plan."""

    return (
        f"# {title} — Experimental Condition Plan\n\n"
        "> Planning reference only. Plate assignments and downstream data are "
        "generated from the separate Plate layout.\n\n"
        + condition_plan_table_markdown(value)
        + "\n"
    )


def condition_plan_csv(value: Any) -> bytes:
    """Return a spreadsheet-friendly CSV export of non-empty planning rows."""

    buffer = StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=CONDITION_PLAN_COLUMNS)
    writer.writeheader()
    writer.writerows(normalize_condition_plan(value))
    return buffer.getvalue().encode("utf-8-sig")


def write_condition_plan_to_note(note_path: Path | str, value: Any) -> bool:
    """Insert or update a non-empty planning table in the canonical note."""

    rows = normalize_condition_plan(value)
    if not rows:
        return False
    path = Path(note_path).resolve()
    text = path.read_text(encoding="utf-8")
    marker_block = (
        CONDITION_PLAN_START_MARKER
        + "\n\n"
        + condition_plan_table_markdown(rows)
        + "\n\n"
        + CONDITION_PLAN_END_MARKER
    )
    if CONDITION_PLAN_START_MARKER in text or CONDITION_PLAN_END_MARKER in text:
        if text.count(CONDITION_PLAN_START_MARKER) != 1 or text.count(
            CONDITION_PLAN_END_MARKER
        ) != 1:
            raise ValueError(f"Invalid condition-plan markers in {path}")
        start = text.index(CONDITION_PLAN_START_MARKER)
        end = text.index(CONDITION_PLAN_END_MARKER) + len(CONDITION_PLAN_END_MARKER)
        updated = text[:start] + marker_block + text[end:]
    else:
        anchor = "## Plate setup"
        if anchor not in text:
            raise ValueError(f"Cannot add a condition plan without '{anchor}' in {path}")
        section = (
            "## Condition plan\n\n"
            "> Planning reference only. This table does not generate wells or "
            "replace the downstream Plate setup table.\n\n"
            + marker_block
            + "\n\n"
        )
        updated = text.replace(anchor, section + anchor, 1)
    if updated == text:
        return False
    path.write_text(updated, encoding="utf-8")
    return True
