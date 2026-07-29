"""Command-line validation for run-local experiment records."""

from __future__ import annotations

import argparse
from pathlib import Path

from .validation import validate_experiment_notes


def _note_paths(values: list[Path]) -> list[Path]:
    notes: list[Path] = []
    for value in values:
        if value.is_file():
            notes.append(value)
            continue
        if not value.is_dir():
            notes.append(value)
            continue
        direct_note = value / f"{value.name}.md"
        if direct_note.is_file():
            notes.append(direct_note)
            continue
        notes.extend(
            path
            for path in value.rglob("*.md")
            if path.stem == path.parent.name
        )
    return sorted(dict.fromkeys(notes))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate run-local experiment Markdown and SVG evidence.",
    )
    parser.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="Experiment note, run folder, or directory containing run folders.",
    )
    parser.add_argument(
        "--no-files",
        action="store_true",
        help="Validate schemas and Markdown structure without checking linked files.",
    )
    args = parser.parse_args()

    notes = _note_paths(args.paths)
    issues = validate_experiment_notes(
        notes,
        check_files=not args.no_files,
    )
    if issues:
        print(f"FAILED: {len(issues)} issue(s) across {len(notes)} note(s)")
        for issue in issues:
            print(f"- {issue}")
        return 1
    print(f"Validated {len(notes)} experiment note(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
