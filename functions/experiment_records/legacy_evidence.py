"""Map legacy PNG inventory names to reproducible pipeline SVG candidates.

This Stage 5 map is intentionally non-curatorial. It records deterministic
candidate matches and regeneration gaps, but it never copies SVG snapshots or
adds figures to the curated evidence manifest.
"""

from __future__ import annotations

import argparse
import copy
import os
import re
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterable

import yaml

from .migrate_obsidian import MigrationError
from .validation import _sha256, _split_frontmatter, validate_experiment_note


LEGACY_HEADING = "### Legacy evidence inventory"
LEGACY_PNG = re.compile(r"^- `([^`]+[.]png)`\s*$", re.MULTILINE)
NUMBERED_STEM = re.compile(r"^[0-9]+_")
GENERIC_TOKENS = {
    "condition",
    "per",
    "plot",
    "plate",
    "reader",
    "protocol",
    "scale",
}
IMPORTANT_TOKENS = {
    "gfp",
    "intensity",
    "lgbit",
    "luminescence",
    "nanobit",
    "nanoluc",
    "normalized",
    "od600",
    "od660",
    "od700",
    "rfp",
    "yfp",
}


@dataclass(frozen=True)
class EvidenceMapPlan:
    """Rendered map plus note metadata updates for one scientific record."""

    canonical_note: Path
    map_path: Path
    map_text: str
    note_updates: tuple[tuple[Path, str], ...]
    status_counts: tuple[tuple[str, int], ...]


def _frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    metadata, body, issues = _split_frontmatter(
        path.read_text(encoding="utf-8"),
        location=str(path),
    )
    if issues:
        raise MigrationError("; ".join(str(issue) for issue in issues))
    return metadata, body


def _render_note(metadata: dict[str, Any], body: str) -> str:
    return (
        "---\n"
        + yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True)
        + "---\n\n"
        + body.rstrip()
        + "\n"
    )


def _relative_path(source: Path, base: Path) -> str:
    return Path(os.path.relpath(source, base)).as_posix()


def _results_context(body: str) -> str:
    results = body.split("## Results", 1)
    if len(results) != 2:
        return ""
    return results[1].split(LEGACY_HEADING, 1)[0].casefold()


def legacy_inventory(body: str) -> tuple[str, ...]:
    """Return the canonical inventory in source order."""

    if LEGACY_HEADING not in body:
        return ()
    section = body.split(LEGACY_HEADING, 1)[1].split("\n## ", 1)[0]
    return tuple(LEGACY_PNG.findall(section))


def _query(legacy_png: str, run_ids: Iterable[str]) -> str:
    stem = legacy_png[:-4]
    for run_id in sorted(run_ids, key=len, reverse=True):
        stem = re.sub(
            rf"^{re.escape(run_id)}\s*-\s*",
            "",
            stem,
            flags=re.IGNORECASE,
        )
    stem = re.sub(r"^[0-9]{6}\s*-\s*", "", stem)
    stem = re.sub(
        r"\s*\((?:black clear-bottom|white opaque)[^)]*\)\s*$",
        "",
        stem,
        flags=re.IGNORECASE,
    )
    stem = re.sub(
        r"\s*\((?:log|linear) scale\)\s*$",
        "",
        stem,
        flags=re.IGNORECASE,
    )
    return stem.strip()


def _target_run(
    legacy_png: str,
    *,
    run_ids: tuple[str, ...],
    canonical_run: str,
    results_context: str,
) -> tuple[str, str]:
    folded = legacy_png.casefold()
    exact = [run_id for run_id in run_ids if run_id.casefold() in folded]
    if exact:
        return max(exact, key=len), "filename-run-id"
    if len(run_ids) == 1:
        return run_ids[0], "only-registered-run"

    def matching(*needles: str) -> list[str]:
        return [
            run_id
            for run_id in run_ids
            if all(
                needle in run_id.split("_", 1)[-1].casefold()
                for needle in needles
            )
        ]

    qualifiers: list[str] = []
    if "0h" in folded and "135 gain" in folded:
        if "luminescence" in folded:
            qualifiers = matching("lum", "0h", "135gain")
        else:
            qualifiers = matching("od600", "0h")
    elif "1h" in folded and "135 gain" in folded:
        qualifiers = matching("lum", "1h", "135gain")
    elif "1h" in folded and "200 gain" in folded:
        qualifiers = matching("lum", "1h", "200gain")
    elif "hellen" in folded:
        qualifiers = matching("_hh")
    elif "90% gain" in folded or "gain- 90%" in folded:
        qualifiers = matching("90")
    elif "100% gain" in folded or "gain- 100%" in folded:
        qualifiers = (
            matching("100", "585615")
            if "585-615" in folded
            else [run_id for run_id in matching("100") if "585615" not in run_id]
        )
    elif "black clear-bottom" in folded:
        qualifiers = matching("optoplate")
    elif "white opaque" in folded:
        qualifiers = matching("opaque")
    if len(qualifiers) == 1:
        return qualifiers[0], "filename-qualifier"

    if "figures for 90% gain" in results_context:
        contextual = matching("90gain")
        if len(contextual) == 1:
            return contextual[0], "results-context"
    return canonical_run, "canonical-fallback"


def _configured_axis(run_directory: Path) -> str | None:
    config_path = run_directory / "master_config.yaml"
    if not config_path.is_file():
        return None
    try:
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return None
    plotting = config.get("plotting") if isinstance(config, dict) else None
    params = plotting.get("params") if isinstance(plotting, dict) else None
    if not isinstance(params, dict):
        return None
    bar_plot = params.get("bar_plot")
    value = bar_plot.get("yaxis") if isinstance(bar_plot, dict) else None
    if not isinstance(value, str):
        return None
    scale = value.casefold().strip()
    return scale if scale in {"linear", "log"} else None


def _axis_scale(path: Path) -> str | None:
    folded = path.as_posix().casefold()
    if re.search(r"(?:^|[/_ ])log(?:_y)?(?:[/. ]|$)", folded):
        return "log"
    if re.search(r"(?:^|[/_ ])(?:lin|linear)(?:_y)?(?:[/. ]|$)", folded):
        return "linear"
    return None


def _tokens(value: str) -> set[str]:
    folded = value.casefold()
    folded = folded.replace("rfp-d700", "rfp od700")
    folded = folded.replace("rfpper", "rfp per")
    folded = folded.replace("luminescence", "intensity")
    folded = re.sub(r"[^a-z0-9]+", " ", folded)
    tokens = set(folded.split())
    if "nanobit" in tokens:
        tokens.update({"lgbit", "smbit"})
    if {"lgbit", "smbit"}.issubset(tokens):
        tokens.add("nanobit")
    return tokens


def _normalized_text(value: str) -> str:
    folded = value.casefold()
    folded = folded.replace("rfp-d700", "rfp od700")
    folded = folded.replace("rfpper", "rfp per")
    folded = folded.replace("luminescence", "intensity")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", folded).split())


def _candidate_label(path: Path) -> str:
    stem = NUMBERED_STEM.sub("", path.stem)
    stem = re.sub(r"_(?:linear|log)_y$", "", stem)
    return stem


def _weight(token: str) -> float:
    if token in IMPORTANT_TOKENS:
        return 3.0
    if token.isdigit():
        return 2.0
    if token in GENERIC_TOKENS:
        return 0.35
    return 1.5


def _score(query: str, candidate_path: Path) -> float:
    query_tokens = _tokens(query)
    candidate_tokens = _tokens(_candidate_label(candidate_path))
    if not query_tokens:
        return 0.0
    total = sum(_weight(token) for token in query_tokens)
    coverage = sum(
        _weight(token) for token in query_tokens if token in candidate_tokens
    ) / total
    extra = candidate_tokens - query_tokens
    extra_penalty = min(0.15, 0.0125 * len(extra))
    query_text = _normalized_text(query)
    candidate_text = _normalized_text(_candidate_label(candidate_path))
    sequence = SequenceMatcher(None, query_text, candidate_text).ratio()
    return round(max(0.0, min(1.0, (0.82 * coverage) + (0.18 * sequence) - extra_penalty)), 4)


def _ranked_candidates(
    query: str,
    *,
    run_id: str,
    experiment_root: Path,
    configured_axis: str | None,
) -> tuple[dict[str, Any], ...]:
    svg_root = experiment_root / run_id / "results" / "svg"
    paths = sorted(svg_root.rglob("*.svg")) if svg_root.is_dir() else []
    if configured_axis:
        compatible = [
            path
            for path in paths
            if _axis_scale(path) in {configured_axis, None}
        ]
        explicit = [
            path for path in compatible if _axis_scale(path) == configured_axis
        ]
        paths = explicit or compatible
    ranked = sorted(
        ((_score(query, path), path) for path in paths),
        key=lambda item: (-item[0], item[1].as_posix()),
    )
    return tuple(
        {
            "run_id": run_id,
            "path": path.relative_to(experiment_root).as_posix(),
            "sha256": _sha256(path),
            "score": score,
            "axis_scale": _axis_scale(path),
        }
        for score, path in ranked[:3]
    )


def _classification(candidates: tuple[dict[str, Any], ...]) -> tuple[str, str, bool]:
    if not candidates:
        return "needs-regeneration", "none", True
    top = candidates[0]["score"]
    second = candidates[1]["score"] if len(candidates) > 1 else 0.0
    margin = top - second
    if top < 0.45:
        return "unmatched", "none", False
    if top >= 0.72 and (
        len(candidates) == 1
        or (top == 1.0 and second < 1.0)
        or margin >= 0.02
    ):
        return ("matched", "high" if top >= 0.86 and margin >= 0.08 else "medium", False)
    return "ambiguous", "low", False


def _mapping_path(note_path: Path) -> Path:
    return note_path.parent / "evidence" / "legacy-map.yaml"


def plan_legacy_evidence_map(
    canonical_note: Path | str,
    *,
    experiment_root: Path | str,
) -> EvidenceMapPlan:
    """Build one deterministic Stage 5 map without writing files."""

    note_path = Path(canonical_note).resolve()
    root = Path(experiment_root).resolve()
    issues = validate_experiment_note(note_path)
    blocking = [
        issue
        for issue in issues
        if issue.code not in {"missing-legacy-evidence-map"}
    ]
    if blocking:
        raise MigrationError(
            f"{note_path}: canonical validation failed: "
            + "; ".join(str(issue) for issue in blocking)
        )
    metadata, body = _frontmatter(note_path)
    if metadata.get("note_role") != "canonical":
        raise MigrationError(f"{note_path}: source note is not canonical")
    inventory = legacy_inventory(body)
    if not inventory:
        raise MigrationError(f"{note_path}: no legacy PNG inventory was found")
    run_ids_value = metadata.get("run_ids")
    canonical_run = metadata.get("canonical_run")
    experiment_id = metadata.get("experiment_id")
    if (
        not isinstance(run_ids_value, list)
        or not all(isinstance(value, str) for value in run_ids_value)
        or not isinstance(canonical_run, str)
        or not isinstance(experiment_id, str)
    ):
        raise MigrationError(f"{note_path}: invalid canonical relationship metadata")
    run_ids = tuple(run_ids_value)
    context = _results_context(body)
    entries: list[dict[str, Any]] = []
    for index, legacy_png in enumerate(inventory, start=1):
        query = _query(legacy_png, run_ids)
        target_run, basis = _target_run(
            legacy_png,
            run_ids=run_ids,
            canonical_run=canonical_run,
            results_context=context,
        )
        axis = _configured_axis(root / target_run)
        candidates = _ranked_candidates(
            query,
            run_id=target_run,
            experiment_root=root,
            configured_axis=axis,
        )
        status, confidence, requires_regeneration = _classification(candidates)
        entries.append(
            {
                "id": f"L{index:02d}",
                "legacy_png": legacy_png,
                "query": query,
                "target_run": target_run,
                "target_run_basis": basis,
                "configured_axis_scale": axis,
                "status": status,
                "confidence": confidence,
                "requires_regeneration": requires_regeneration,
                "candidates": list(candidates),
            }
        )

    counts = Counter(entry["status"] for entry in entries)
    mapping = {
        "schema_version": 1,
        "experiment_id": experiment_id,
        "canonical_run": canonical_run,
        "source": "markdown-legacy-evidence-inventory",
        "summary": {
            "total": len(entries),
            "matched": counts["matched"],
            "ambiguous": counts["ambiguous"],
            "unmatched": counts["unmatched"],
            "needs_regeneration": counts["needs-regeneration"],
        },
        "entries": entries,
    }
    map_path = _mapping_path(note_path)
    map_text = yaml.safe_dump(mapping, sort_keys=False, allow_unicode=True)

    note_updates: list[tuple[Path, str]] = []
    for local_run in run_ids:
        local_note = root / local_run / f"{local_run}.md"
        if not local_note.is_file():
            raise MigrationError(f"Registered run note does not exist: {local_note}")
        local_metadata, local_body = _frontmatter(local_note)
        updated_metadata = copy.deepcopy(local_metadata)
        updated_metadata["legacy_evidence_map"] = _relative_path(
            map_path,
            local_note.parent,
        )
        note_updates.append(
            (local_note, _render_note(updated_metadata, local_body))
        )
    return EvidenceMapPlan(
        canonical_note=note_path,
        map_path=map_path,
        map_text=map_text,
        note_updates=tuple(note_updates),
        status_counts=tuple(sorted(counts.items())),
    )


def discover_canonical_notes(experiment_root: Path | str) -> tuple[Path, ...]:
    """Find all version 1 canonical experiment notes."""

    from .run_identity import is_run_alias

    root = Path(experiment_root).resolve()
    notes: list[Path] = []
    for path in sorted(root.glob("*/*.md")):
        if path.stem != path.parent.name or is_run_alias(path.parent):
            continue
        metadata, _ = _frontmatter(path)
        if (
            metadata.get("schema_version") == 1
            and metadata.get("type") == "experiment"
            and metadata.get("note_role") == "canonical"
        ):
            notes.append(path)
    return tuple(notes)


def plan_legacy_evidence_maps(
    canonical_notes: Iterable[Path | str],
    *,
    experiment_root: Path | str,
) -> tuple[EvidenceMapPlan, ...]:
    """Preflight a stable ordered batch of Stage 5 maps."""

    return tuple(
        plan_legacy_evidence_map(note, experiment_root=experiment_root)
        for note in canonical_notes
    )


def write_legacy_evidence_maps(
    plans: Iterable[EvidenceMapPlan],
    *,
    force: bool = False,
) -> tuple[Path, ...]:
    """Write a preflighted batch, refusing map overwrites by default."""

    batch = tuple(plans)
    existing = [plan.map_path for plan in batch if plan.map_path.exists()]
    if existing and not force:
        raise MigrationError(
            "Refusing to overwrite existing Stage 5 maps: "
            + ", ".join(str(path) for path in existing)
        )
    written: list[Path] = []
    for plan in batch:
        plan.map_path.parent.mkdir(parents=True, exist_ok=True)
        plan.map_path.write_text(plan.map_text, encoding="utf-8")
        written.append(plan.map_path)
    for plan in batch:
        for note_path, note_text in plan.note_updates:
            note_path.write_text(note_text, encoding="utf-8")
            written.append(note_path)
    return tuple(written)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Map legacy PNG inventory names to pipeline SVG candidates.",
    )
    parser.add_argument(
        "--experiment-root",
        required=True,
        type=Path,
        help="Repository experiment_data directory.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write maps and note pointers. The default is a dry run.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace existing maps (only valid with --write).",
    )
    args = parser.parse_args()
    if args.force and not args.write:
        parser.error("--force requires --write")
    try:
        plans = plan_legacy_evidence_maps(
            discover_canonical_notes(args.experiment_root),
            experiment_root=args.experiment_root,
        )
        if args.write:
            write_legacy_evidence_maps(plans, force=args.force)
    except MigrationError as error:
        parser.error(str(error))

    action = "WROTE" if args.write else "DRY RUN"
    totals: Counter[str] = Counter()
    for plan in plans:
        counts = dict(plan.status_counts)
        totals.update(counts)
        print(
            f"{action}: {plan.canonical_note.parent.name}: "
            f"{sum(counts.values())} reference(s), "
            f"{counts.get('matched', 0)} matched, "
            f"{counts.get('ambiguous', 0)} ambiguous, "
            f"{counts.get('unmatched', 0)} unmatched, "
            f"{counts.get('needs-regeneration', 0)} need regeneration"
        )
    print(
        f"{action}: {len(plans)} map(s), {sum(totals.values())} reference(s); "
        f"{totals['matched']} matched, {totals['ambiguous']} ambiguous, "
        f"{totals['unmatched']} unmatched, "
        f"{totals['needs-regeneration']} need regeneration."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
