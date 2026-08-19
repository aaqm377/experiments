"""Validate run-local experiment Markdown and curated SVG evidence."""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

import yaml
from jsonschema import Draft202012Validator, FormatChecker

from .plate_contract import (
    PLATE_LAYOUT_CSV_FIELDS,
    PLATE_LAYOUT_HASH_MARKER,
    PLATE_LAYOUT_SCHEMA_VERSION,
)
from .research_records import (
    RESEARCH_SECTION_ORDER,
    ResearchRecordError,
    extract_record_entities,
)


REQUIRED_H2_SECTIONS = RESEARCH_SECTION_ORDER
PLATE_START_MARKER = "<!-- generated:plate-setup:start -->"
PLATE_END_MARKER = "<!-- generated:plate-setup:end -->"
CONCLUSION_HEADING = re.compile(r"^### (C[0-9]{2,})\b", re.MULTILINE)
STANDARD_SVG_EMBED = re.compile(
    r"!\[[^\]]*\]\((?:<)?([^)\s>]+\.svg)(?:>)?\)"
)
OBSIDIAN_SVG_EMBED = re.compile(r"!\[\[[^\]]+\.svg\]\]")
PNG_EMBED = re.compile(r"!\[[^\]]*\]\([^)]+\.png(?:\)|\s)")
OBSIDIAN_PNG_EMBED = re.compile(r"!\[\[[^\]]+\.png\]\]")


class _NoTimestampSafeLoader(yaml.SafeLoader):
    """Keep ISO dates as strings so JSON Schema format checks remain stable."""


_NoTimestampSafeLoader.yaml_implicit_resolvers = copy.deepcopy(
    yaml.SafeLoader.yaml_implicit_resolvers
)
for resolver_key, resolvers in _NoTimestampSafeLoader.yaml_implicit_resolvers.items():
    _NoTimestampSafeLoader.yaml_implicit_resolvers[resolver_key] = [
        resolver
        for resolver in resolvers
        if resolver[0] != "tag:yaml.org,2002:timestamp"
    ]


@dataclass(frozen=True, order=True)
class ValidationIssue:
    """One stable, user-facing validation failure."""

    location: str
    code: str
    message: str

    def __str__(self) -> str:
        return f"{self.location}: [{self.code}] {self.message}"


@lru_cache(maxsize=2)
def _schema(name: str) -> dict[str, Any]:
    path = Path(__file__).with_name("schemas") / name
    return json.loads(path.read_text(encoding="utf-8"))


def _yaml_mapping(text: str, *, location: str) -> tuple[dict[str, Any], list[ValidationIssue]]:
    try:
        value = yaml.load(text, Loader=_NoTimestampSafeLoader)
    except yaml.YAMLError as error:
        return {}, [
            ValidationIssue(
                location,
                "invalid-yaml",
                str(error).splitlines()[0],
            )
        ]
    if not isinstance(value, dict):
        return {}, [
            ValidationIssue(
                location,
                "invalid-yaml-root",
                "YAML must contain a mapping at the document root.",
            )
        ]
    return value, []


def _split_frontmatter(
    text: str,
    *,
    location: str,
) -> tuple[dict[str, Any], str, list[ValidationIssue]]:
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return {}, text, [
            ValidationIssue(
                location,
                "missing-frontmatter",
                "The note must begin with a YAML frontmatter delimiter.",
            )
        ]
    try:
        closing_index = lines.index("---", 1)
    except ValueError:
        return {}, text, [
            ValidationIssue(
                location,
                "unclosed-frontmatter",
                "The YAML frontmatter has no closing delimiter.",
            )
        ]
    metadata, issues = _yaml_mapping(
        "\n".join(lines[1:closing_index]),
        location=f"{location}:frontmatter",
    )
    body = "\n".join(lines[closing_index + 1 :]).lstrip("\n")
    return metadata, body, issues


def _jsonschema_issues(
    value: dict[str, Any],
    *,
    schema_name: str,
    location: str,
) -> list[ValidationIssue]:
    validator = Draft202012Validator(
        _schema(schema_name),
        format_checker=FormatChecker(),
    )
    issues = []
    for error in sorted(
        validator.iter_errors(value),
        key=lambda item: tuple(str(part) for part in item.absolute_path),
    ):
        field = ".".join(str(part) for part in error.absolute_path)
        issue_location = f"{location}:{field}" if field else location
        issues.append(
            ValidationIssue(
                issue_location,
                "schema",
                error.message,
            )
        )
    return issues


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_file_hash(
    path: Path,
    expected: Any,
    *,
    location: str,
    missing_code: str,
    hash_code: str,
) -> list[ValidationIssue]:
    if not path.is_file():
        return [
            ValidationIssue(
                location,
                missing_code,
                f"Referenced file does not exist: {path}",
            )
        ]
    if isinstance(expected, str) and _sha256(path) != expected:
        return [
            ValidationIssue(
                location,
                hash_code,
                f"SHA-256 does not match {path}.",
            )
        ]
    return []


def _resolved(base: Path, value: Any) -> Path | None:
    if not isinstance(value, str) or not value:
        return None
    return (base / value).resolve()


def _validate_markdown_body(
    body: str,
    metadata: dict[str, Any],
    *,
    note_path: Path,
) -> list[ValidationIssue]:
    location = str(note_path)
    issues: list[ValidationIssue] = []
    h1_titles = re.findall(r"^# (.+)$", body, flags=re.MULTILINE)
    expected_title = metadata.get("title")
    if len(h1_titles) != 1:
        issues.append(
            ValidationIssue(
                location,
                "h1-count",
                "The note must contain exactly one level-one heading.",
            )
        )
    elif isinstance(expected_title, str) and h1_titles[0] != expected_title:
        issues.append(
            ValidationIssue(
                location,
                "title-mismatch",
                "The level-one heading must exactly match frontmatter.title.",
            )
        )

    h2_sections = re.findall(r"^## (.+)$", body, flags=re.MULTILINE)
    positions = []
    for section in REQUIRED_H2_SECTIONS:
        count = h2_sections.count(section)
        if count != 1:
            issues.append(
                ValidationIssue(
                    location,
                    "section-count",
                    f"Section '## {section}' must occur exactly once.",
                )
            )
        else:
            positions.append(h2_sections.index(section))
    if len(positions) == len(REQUIRED_H2_SECTIONS) and positions != sorted(positions):
        issues.append(
            ValidationIssue(
                location,
                "section-order",
                "Required level-two sections are not in the canonical order.",
            )
        )

    start_count = body.count(PLATE_START_MARKER)
    end_count = body.count(PLATE_END_MARKER)
    if start_count != 1 or end_count != 1:
        issues.append(
            ValidationIssue(
                location,
                "plate-markers",
                "The generated plate-summary markers must each occur exactly once.",
            )
        )
    elif body.index(PLATE_START_MARKER) > body.index(PLATE_END_MARKER):
        issues.append(
            ValidationIssue(
                location,
                "plate-marker-order",
                "The plate-summary start marker must precede the end marker.",
            )
        )

    plate_setup = metadata.get("plate_setup")
    plate_source = plate_setup.get("source") if isinstance(plate_setup, dict) else None
    if isinstance(plate_source, str):
        plain_link = f"]({plate_source})"
        bracketed_link = f"](<{plate_source}>)"
        if plain_link not in body and bracketed_link not in body:
            issues.append(
                ValidationIssue(
                    location,
                    "plate-link",
                    f"The note must link to plate_setup.source ({plate_source}).",
                )
            )
    plate_normalized = (
        plate_setup.get("normalized") if isinstance(plate_setup, dict) else None
    )
    if isinstance(plate_normalized, str):
        plain_link = f"]({plate_normalized})"
        bracketed_link = f"](<{plate_normalized}>)"
        if plain_link not in body and bracketed_link not in body:
            issues.append(
                ValidationIssue(
                    location,
                    "plate-layout-link",
                    (
                        "The note must link to plate_setup.normalized "
                        f"({plate_normalized})."
                    ),
                )
            )
        expected_hash = plate_setup.get("normalized_sha256")
        marker_hashes = PLATE_LAYOUT_HASH_MARKER.findall(body)
        if marker_hashes != [expected_hash]:
            issues.append(
                ValidationIssue(
                    location,
                    "plate-layout-summary-hash",
                    (
                        "The generated plate summary must contain exactly one "
                        "normalized CSV hash matching frontmatter."
                    ),
                )
            )

    if OBSIDIAN_SVG_EMBED.search(body):
        issues.append(
            ValidationIssue(
                location,
                "obsidian-svg-embed",
                "Use portable Markdown SVG embeds instead of Obsidian wiki embeds.",
            )
        )
    if PNG_EMBED.search(body) or OBSIDIAN_PNG_EMBED.search(body):
        issues.append(
            ValidationIssue(
                location,
                "png-evidence",
                "Final experiment notes must use curated SVG evidence, not PNG embeds.",
            )
        )
    try:
        extract_record_entities(
            "---\nplaceholder: true\n---\n\n" + body,
            path=note_path,
        )
    except ResearchRecordError as error:
        issues.append(
            ValidationIssue(
                location,
                "structured-entry",
                str(error),
            )
        )
    return issues


def _validate_plate_layout_csv(
    path: Path,
    metadata: dict[str, Any],
    *,
    location: str,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            fieldnames = reader.fieldnames
            rows = list(reader)
    except (OSError, UnicodeError, csv.Error) as error:
        return [
            ValidationIssue(
                location,
                "invalid-plate-layout-csv",
                f"Could not read normalized plate CSV: {error}",
            )
        ]

    if fieldnames != list(PLATE_LAYOUT_CSV_FIELDS):
        return [
            ValidationIssue(
                location,
                "plate-layout-columns",
                "Normalized plate CSV columns do not match the version 1 contract.",
            )
        ]
    if not rows:
        return [
            ValidationIssue(
                location,
                "empty-plate-layout",
                "Normalized plate CSV must contain at least one well row.",
            )
        ]

    local_run = metadata.get("local_run")
    invalid_run_rows = [
        str(index)
        for index, row in enumerate(rows, start=2)
        if row.get("run_id") != local_run
    ]
    if invalid_run_rows:
        issues.append(
            ValidationIssue(
                location,
                "plate-layout-run-id",
                "CSV run_id differs from local_run on row(s): "
                + ", ".join(invalid_run_rows[:10]),
            )
        )

    invalid_versions = [
        str(index)
        for index, row in enumerate(rows, start=2)
        if row.get("schema_version") != str(PLATE_LAYOUT_SCHEMA_VERSION)
    ]
    if invalid_versions:
        issues.append(
            ValidationIssue(
                location,
                "plate-layout-schema-version",
                "Invalid CSV schema_version on row(s): "
                + ", ".join(invalid_versions[:10]),
            )
        )

    keys: list[tuple[int, str]] = []
    invalid_rows: list[str] = []
    plate_counts: dict[int, int] = {}
    for index, row in enumerate(rows, start=2):
        try:
            plate = int(row["plate"])
            column = int(row["column"])
            source_block = int(row["source_block"])
        except (TypeError, ValueError):
            invalid_rows.append(str(index))
            continue
        well = row.get("well", "")
        row_label = row.get("row", "")
        well_match = re.fullmatch(r"([A-Z]+)([0-9]+)", well)
        valid = (
            plate >= 1
            and column >= 1
            and source_block >= 1
            and well_match is not None
            and well_match.group(1) == row_label
            and int(well_match.group(2)) == column
            and row.get("occupied") in {"true", "false"}
            and (
                row.get("source_fill_color", "") == ""
                or re.fullmatch(
                    r"#[A-F0-9]{6}",
                    row.get("source_fill_color", ""),
                )
                is not None
            )
            and row.get("semantic_source")
            in {"structured", "reconciled", "workbook-text"}
            and (
                (row.get("occupied") == "true")
                == bool(row.get("source_text"))
            )
        )
        try:
            unparsed = json.loads(row.get("unparsed_lines_json", ""))
            valid = valid and isinstance(unparsed, list) and all(
                isinstance(value, str) for value in unparsed
            )
        except json.JSONDecodeError:
            valid = False
        if not valid:
            invalid_rows.append(str(index))
        keys.append((plate, well))
        plate_counts[plate] = plate_counts.get(plate, 0) + 1

    if invalid_rows:
        issues.append(
            ValidationIssue(
                location,
                "plate-layout-row",
                "Invalid normalized well row(s): "
                + ", ".join(invalid_rows[:10]),
            )
        )
    duplicate_keys = sorted(
        {
            f"{plate}:{well}"
            for plate, well in keys
            if keys.count((plate, well)) > 1
        }
    )
    if duplicate_keys:
        issues.append(
            ValidationIssue(
                location,
                "duplicate-plate-well",
                "Duplicate normalized plate/well keys: "
                + ", ".join(duplicate_keys[:10]),
            )
        )
    plate_numbers = sorted(plate_counts)
    if plate_numbers != list(range(1, len(plate_numbers) + 1)):
        issues.append(
            ValidationIssue(
                location,
                "plate-layout-plate-order",
                "Normalized plate numbers must be contiguous from 1.",
            )
        )
    invalid_geometries = [
        f"{plate}:{count}"
        for plate, count in sorted(plate_counts.items())
        if count not in {6, 12, 24, 48, 96}
    ]
    if invalid_geometries:
        issues.append(
            ValidationIssue(
                location,
                "plate-layout-geometry",
                "Unsupported well count for plate(s): "
                + ", ".join(invalid_geometries),
            )
        )
    return issues


def _validate_note_relationships(
    metadata: dict[str, Any],
    *,
    note_path: Path,
    check_files: bool,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    location = str(note_path)
    run_ids = metadata.get("run_ids")
    local_run = metadata.get("local_run")
    canonical_run = metadata.get("canonical_run")
    if isinstance(run_ids, list):
        if local_run not in run_ids:
            issues.append(
                ValidationIssue(
                    f"{location}:frontmatter.local_run",
                    "local-run-membership",
                    "local_run must appear in run_ids.",
                )
            )
        if canonical_run not in run_ids:
            issues.append(
                ValidationIssue(
                    f"{location}:frontmatter.canonical_run",
                    "canonical-run-membership",
                    "canonical_run must appear in run_ids.",
                )
            )

    if isinstance(local_run, str):
        if note_path.parent.name != local_run:
            issues.append(
                ValidationIssue(
                    location,
                    "folder-name",
                    "The containing run folder must match local_run.",
                )
            )
        if note_path.name != f"{local_run}.md":
            issues.append(
                ValidationIssue(
                    location,
                    "note-name",
                    "The note filename must be '<local_run>.md'.",
                )
            )

    role = metadata.get("note_role")
    if role == "canonical" and local_run != canonical_run:
        issues.append(
            ValidationIssue(
                f"{location}:frontmatter.note_role",
                "canonical-local-run",
                "A canonical note must live in canonical_run.",
            )
        )
    if role == "mirror" and local_run == canonical_run:
        issues.append(
            ValidationIssue(
                f"{location}:frontmatter.note_role",
                "mirror-local-run",
                "A mirror note must not live in canonical_run.",
            )
        )

    if not check_files:
        return issues

    plate_setup = metadata.get("plate_setup")
    if isinstance(plate_setup, dict):
        source_path = _resolved(note_path.parent, plate_setup.get("source"))
        if source_path is not None:
            issues.extend(
                _check_file_hash(
                    source_path,
                    plate_setup.get("source_sha256"),
                    location=f"{location}:frontmatter.plate_setup.source",
                    missing_code="missing-plate-setup",
                    hash_code="plate-setup-hash",
                )
            )
        normalized_path = _resolved(note_path.parent, plate_setup.get("normalized"))
        if normalized_path is not None:
            normalized_location = (
                f"{location}:frontmatter.plate_setup.normalized"
            )
            normalized_issues = _check_file_hash(
                normalized_path,
                plate_setup.get("normalized_sha256"),
                location=normalized_location,
                missing_code="missing-plate-layout",
                hash_code="plate-layout-hash",
            )
            issues.extend(normalized_issues)
            if not normalized_issues:
                issues.extend(
                    _validate_plate_layout_csv(
                        normalized_path,
                        metadata,
                        location=normalized_location,
                    )
                )

    if role == "mirror":
        canonical_path = _resolved(note_path.parent, metadata.get("canonical_note"))
        if canonical_path is not None:
            expected_canonical = (
                note_path.parent.parent
                / str(canonical_run)
                / f"{canonical_run}.md"
            ).resolve()
            if canonical_path != expected_canonical:
                issues.append(
                    ValidationIssue(
                        f"{location}:frontmatter.canonical_note",
                        "canonical-note-path",
                        "canonical_note must point to the registered canonical run.",
                    )
                )
            if not canonical_path.is_file():
                issues.append(
                    ValidationIssue(
                        f"{location}:frontmatter.canonical_note",
                        "missing-canonical-note",
                        f"Canonical note does not exist: {canonical_path}",
                    )
                )
            else:
                canonical_metadata, _, canonical_issues = _split_frontmatter(
                    canonical_path.read_text(encoding="utf-8"),
                    location=str(canonical_path),
                )
                issues.extend(canonical_issues)
                if canonical_metadata:
                    if canonical_metadata.get("note_role") != "canonical":
                        issues.append(
                            ValidationIssue(
                                f"{location}:frontmatter.canonical_note",
                                "canonical-note-role",
                                "canonical_note must reference a canonical note.",
                            )
                        )
                    shared_fields = (
                        "schema_version",
                        "type",
                        "experiment_id",
                        "title",
                        "project",
                        "family_id",
                        "experiment_date",
                        "replicate",
                        "canonical_run",
                        "run_ids",
                        "review_status",
                        "tags",
                    )
                    mismatches = [
                        field
                        for field in shared_fields
                        if metadata.get(field) != canonical_metadata.get(field)
                    ]
                    if mismatches:
                        issues.append(
                            ValidationIssue(
                                f"{location}:frontmatter",
                                "mirror-metadata",
                                "Mirror metadata differs from the canonical note: "
                                + ", ".join(mismatches),
                            )
                        )
                    canonical_manifest = _resolved(
                        canonical_path.parent,
                        canonical_metadata.get("evidence_manifest"),
                    )
                    mirror_manifest = _resolved(
                        note_path.parent,
                        metadata.get("evidence_manifest"),
                    )
                    if canonical_manifest != mirror_manifest:
                        issues.append(
                            ValidationIssue(
                                f"{location}:frontmatter.evidence_manifest",
                                "mirror-evidence-manifest",
                                "A mirror must reference the canonical evidence manifest.",
                            )
                        )
                    canonical_legacy_map = _resolved(
                        canonical_path.parent,
                        canonical_metadata.get("legacy_evidence_map"),
                    )
                    mirror_legacy_map = _resolved(
                        note_path.parent,
                        metadata.get("legacy_evidence_map"),
                    )
                    if canonical_legacy_map != mirror_legacy_map:
                        issues.append(
                            ValidationIssue(
                                f"{location}:frontmatter.legacy_evidence_map",
                                "mirror-legacy-evidence-map",
                                "A mirror must reference the canonical legacy evidence map.",
                            )
                        )
    return issues


def _validate_evidence(
    body: str,
    metadata: dict[str, Any],
    *,
    note_path: Path,
    check_files: bool,
) -> list[ValidationIssue]:
    location = str(note_path)
    manifest_path = _resolved(note_path.parent, metadata.get("evidence_manifest"))
    if manifest_path is None:
        return []
    if not manifest_path.is_file():
        if check_files:
            return [
                ValidationIssue(
                    f"{location}:frontmatter.evidence_manifest",
                    "missing-evidence-manifest",
                    f"Evidence manifest does not exist: {manifest_path}",
                )
            ]
        return []

    manifest, issues = _yaml_mapping(
        manifest_path.read_text(encoding="utf-8"),
        location=str(manifest_path),
    )
    if issues:
        return issues
    issues.extend(
        _jsonschema_issues(
            manifest,
            schema_name="evidence-manifest.schema.json",
            location=str(manifest_path),
        )
    )
    if manifest.get("experiment_id") != metadata.get("experiment_id"):
        issues.append(
            ValidationIssue(
                f"{manifest_path}:experiment_id",
                "evidence-experiment-id",
                "Evidence manifest experiment_id must match the note.",
            )
        )

    figures = manifest.get("figures")
    if not isinstance(figures, list):
        return issues
    figure_ids = [figure.get("id") for figure in figures if isinstance(figure, dict)]
    duplicate_ids = sorted(
        {
            figure_id
            for figure_id in figure_ids
            if figure_id is not None and figure_ids.count(figure_id) > 1
        }
    )
    if duplicate_ids:
        issues.append(
            ValidationIssue(
                f"{manifest_path}:figures",
                "duplicate-figure-id",
                f"Figure IDs must be unique: {', '.join(duplicate_ids)}.",
            )
        )

    conclusion_ids = set(CONCLUSION_HEADING.findall(body))
    run_ids = set(metadata.get("run_ids") or [])
    snapshot_paths: set[Path] = set()
    for index, figure in enumerate(figures):
        if not isinstance(figure, dict):
            continue
        figure_location = f"{manifest_path}:figures.{index}"
        figure_id = figure.get("id")
        snapshot_path = _resolved(manifest_path.parent, figure.get("snapshot"))
        if (
            isinstance(figure_id, str)
            and snapshot_path is not None
            and snapshot_path.stem != figure_id
        ):
            issues.append(
                ValidationIssue(
                    f"{figure_location}.snapshot",
                    "snapshot-name",
                    "The evidence snapshot filename must match its figure ID.",
                )
            )
        if snapshot_path is not None:
            snapshot_paths.add(snapshot_path)
            if check_files:
                issues.extend(
                    _check_file_hash(
                        snapshot_path,
                        figure.get("sha256"),
                        location=f"{figure_location}.snapshot",
                        missing_code="missing-evidence-snapshot",
                        hash_code="evidence-snapshot-hash",
                    )
                )

        source = figure.get("source")
        if isinstance(source, dict):
            if source.get("run_id") not in run_ids:
                issues.append(
                    ValidationIssue(
                        f"{figure_location}.source.run_id",
                        "evidence-run-id",
                        "Evidence source.run_id must appear in the note's run_ids.",
                    )
                )
            source_path = _resolved(manifest_path.parent, source.get("path"))
            if source_path is not None and check_files:
                issues.extend(
                    _check_file_hash(
                        source_path,
                        source.get("sha256"),
                        location=f"{figure_location}.source.path",
                        missing_code="missing-evidence-source",
                        hash_code="evidence-source-hash",
                    )
                )

        supports = figure.get("supports")
        if isinstance(supports, list):
            missing_conclusions = sorted(set(supports) - conclusion_ids)
            if missing_conclusions:
                issues.append(
                    ValidationIssue(
                        f"{figure_location}.supports",
                        "missing-conclusion",
                        "Evidence references undefined conclusions: "
                        + ", ".join(missing_conclusions),
                    )
                )

    embedded_paths = {
        (note_path.parent / value).resolve()
        for value in STANDARD_SVG_EMBED.findall(body)
    }
    missing_embeds = snapshot_paths - embedded_paths
    extra_embeds = embedded_paths - snapshot_paths
    for path in sorted(missing_embeds):
        issues.append(
            ValidationIssue(
                location,
                "missing-evidence-embed",
                f"Evidence snapshot is not embedded in the note: {path}",
            )
        )
    for path in sorted(extra_embeds):
        issues.append(
            ValidationIssue(
                location,
                "unregistered-svg-embed",
                f"SVG embed is not registered in the evidence manifest: {path}",
            )
        )
    return issues


def _validate_legacy_evidence_map(
    body: str,
    metadata: dict[str, Any],
    *,
    note_path: Path,
    check_files: bool,
) -> list[ValidationIssue]:
    """Validate the non-curatorial Stage 5 candidate map."""

    location = str(note_path)
    map_path = _resolved(note_path.parent, metadata.get("legacy_evidence_map"))
    if map_path is None:
        return []
    if not map_path.is_file():
        if check_files:
            return [
                ValidationIssue(
                    f"{location}:frontmatter.legacy_evidence_map",
                    "missing-legacy-evidence-map",
                    f"Legacy evidence map does not exist: {map_path}",
                )
            ]
        return []

    mapping, issues = _yaml_mapping(
        map_path.read_text(encoding="utf-8"),
        location=str(map_path),
    )
    if issues:
        return issues
    issues.extend(
        _jsonschema_issues(
            mapping,
            schema_name="legacy-evidence-map.schema.json",
            location=str(map_path),
        )
    )
    if mapping.get("experiment_id") != metadata.get("experiment_id"):
        issues.append(
            ValidationIssue(
                f"{map_path}:experiment_id",
                "legacy-map-experiment-id",
                "Legacy evidence map experiment_id must match the note.",
            )
        )
    if mapping.get("canonical_run") != metadata.get("canonical_run"):
        issues.append(
            ValidationIssue(
                f"{map_path}:canonical_run",
                "legacy-map-canonical-run",
                "Legacy evidence map canonical_run must match the note.",
            )
        )

    entries = mapping.get("entries")
    if not isinstance(entries, list):
        return issues
    inventory_section = (
        body.split("### Legacy evidence inventory", 1)[1].split("\n## ", 1)[0]
        if "### Legacy evidence inventory" in body
        else ""
    )
    inventory = re.findall(
        r"^- `([^`]+[.]png)`\s*$",
        inventory_section,
        flags=re.MULTILINE,
    )
    mapped_inventory = [
        entry.get("legacy_png")
        for entry in entries
        if isinstance(entry, dict)
    ]
    if inventory != mapped_inventory:
        issues.append(
            ValidationIssue(
                f"{map_path}:entries",
                "legacy-map-inventory",
                "Map entries must exactly match the note's legacy PNG inventory.",
            )
        )

    status_counts: dict[str, int] = {}
    run_ids = set(metadata.get("run_ids") or [])
    experiment_root = note_path.parent.parent
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        entry_location = f"{map_path}:entries.{index}"
        status = entry.get("status")
        if isinstance(status, str):
            status_counts[status] = status_counts.get(status, 0) + 1
        target_run = entry.get("target_run")
        if target_run not in run_ids:
            issues.append(
                ValidationIssue(
                    f"{entry_location}.target_run",
                    "legacy-map-run-id",
                    "target_run must appear in the note's run_ids.",
                )
            )
        requires_regeneration = entry.get("requires_regeneration")
        candidates = entry.get("candidates")
        if (
            status == "needs-regeneration"
            and (
                requires_regeneration is not True
                or candidates != []
            )
        ):
            issues.append(
                ValidationIssue(
                    entry_location,
                    "legacy-map-regeneration-state",
                    "needs-regeneration entries require regeneration and have no candidates.",
                )
            )
        if not isinstance(candidates, list):
            continue
        for candidate_index, candidate in enumerate(candidates):
            if not isinstance(candidate, dict):
                continue
            candidate_location = (
                f"{entry_location}.candidates.{candidate_index}"
            )
            candidate_run = candidate.get("run_id")
            if candidate_run != target_run:
                issues.append(
                    ValidationIssue(
                        f"{candidate_location}.run_id",
                        "legacy-map-candidate-run",
                        "Candidate run_id must equal the entry target_run.",
                    )
                )
            source_path = _resolved(experiment_root, candidate.get("path"))
            if source_path is not None and check_files:
                issues.extend(
                    _check_file_hash(
                        source_path,
                        candidate.get("sha256"),
                        location=f"{candidate_location}.path",
                        missing_code="missing-legacy-map-source",
                        hash_code="legacy-map-source-hash",
                    )
                )

    summary = mapping.get("summary")
    expected_summary = {
        "total": len(entries),
        "matched": status_counts.get("matched", 0),
        "ambiguous": status_counts.get("ambiguous", 0),
        "unmatched": status_counts.get("unmatched", 0),
        "needs_regeneration": status_counts.get("needs-regeneration", 0),
    }
    if isinstance(summary, dict) and summary != expected_summary:
        issues.append(
            ValidationIssue(
                f"{map_path}:summary",
                "legacy-map-summary",
                "Legacy evidence map summary does not match its entries.",
            )
        )
    return issues


def validate_experiment_note(
    note_path: Path | str,
    *,
    check_files: bool = True,
) -> tuple[ValidationIssue, ...]:
    """Return every schema, structure, relationship, and file-integrity issue."""

    path = Path(note_path).resolve()
    if not path.is_file():
        return (
            ValidationIssue(
                str(path),
                "missing-note",
                "Experiment note does not exist.",
            ),
        )
    return validate_experiment_note_text(
        path.read_text(encoding="utf-8"),
        note_path=path,
        check_files=check_files,
    )


def validate_experiment_note_text(
    text: str,
    *,
    note_path: Path | str,
    check_files: bool = True,
) -> tuple[ValidationIssue, ...]:
    """Validate proposed note text against its eventual run-local location.

    Callers that prepare an edit can validate it before replacing the file. The
    supplied path still anchors relative plate and evidence references, while
    the candidate Markdown remains entirely in memory.
    """

    path = Path(note_path).resolve()

    metadata, body, issues = _split_frontmatter(
        text,
        location=str(path),
    )
    if metadata:
        issues.extend(
            _jsonschema_issues(
                metadata,
                schema_name="experiment-note.schema.json",
                location=f"{path}:frontmatter",
            )
        )
        issues.extend(
            _validate_markdown_body(
                body,
                metadata,
                note_path=path,
            )
        )
        issues.extend(
            _validate_note_relationships(
                metadata,
                note_path=path,
                check_files=check_files,
            )
        )
        issues.extend(
            _validate_evidence(
                body,
                metadata,
                note_path=path,
                check_files=check_files,
            )
        )
        issues.extend(
            _validate_legacy_evidence_map(
                body,
                metadata,
                note_path=path,
                check_files=check_files,
            )
        )
    return tuple(sorted(set(issues)))


def validate_experiment_notes(
    note_paths: Iterable[Path | str],
    *,
    check_files: bool = True,
) -> tuple[ValidationIssue, ...]:
    """Validate several notes and return one deterministic issue collection."""

    issues = []
    for note_path in note_paths:
        issues.extend(
            validate_experiment_note(
                note_path,
                check_files=check_files,
            )
        )
    return tuple(sorted(set(issues)))
