"""Plan data-affecting plot changes as explicit pipeline recomputations.

The per-plot editor owns visual-only iterations.  This service owns the
opposite boundary: normalization, aggregation, and curve-fit model changes
produce a reviewed master-configuration draft and a downstream stage plan.
It has no Marimo dependency so the Hub and tests use the same rules.
"""

from __future__ import annotations

import copy
import difflib
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

import yaml

from .config_builder import parse_master_config_draft
from .controller import RunRecord, describe_run
from .plot_workspace import _load_mapping, _replace_top_level_section


class PlotRecomputeError(ValueError):
    """Raised when a data-affecting change cannot be safely scoped."""


@dataclass(frozen=True)
class PlotRecomputeTarget:
    """A named scientific control and its responsible pipeline stage."""

    id: str
    label: str
    stage: str
    description: str


@dataclass(frozen=True)
class PlotRecomputeDraft:
    """A validated configuration replacement and its immutable audit context."""

    target: PlotRecomputeTarget
    params: dict
    config_text: str
    diff_text: str
    issues: tuple

    @property
    def valid(self) -> bool:
        return not any(issue.severity == "error" for issue in self.issues)

    @property
    def changed(self) -> bool:
        return bool(self.diff_text.strip())

    @property
    def provenance(self) -> dict[str, object]:
        return {
            "kind": "data_affecting_plot_recompute",
            "control": self.target.id,
            "responsible_stage": self.target.stage,
            "config_diff": self.diff_text,
        }


_TRANSFORM_TARGETS = (
    PlotRecomputeTarget(
        id="normalization",
        label="Normalization",
        stage="df_transform",
        description="Changes transformed values; reruns Transform → Analysis → Plotting → Reporting.",
    ),
    PlotRecomputeTarget(
        id="aggregation",
        label="Aggregation",
        stage="df_transform",
        description="Changes grouped means, variation, or replicate aggregation; reruns Transform → Analysis → Plotting → Reporting.",
    ),
)
_FIT_TARGET = PlotRecomputeTarget(
    id="fit_model",
    label="Curve-fit model",
    stage="data_analysis",
    description="Changes curve-fit analysis; reruns Analysis → Plotting → Reporting.",
)


def _record(run: RunRecord | str | Path) -> RunRecord:
    return run if isinstance(run, RunRecord) else describe_run(run)


def _config(run: RunRecord | str | Path) -> dict:
    return _load_mapping(_record(run).path / "master_config.yaml")


def _curve_fit_script(config: Mapping[str, object]) -> tuple[int, Mapping[str, object]] | None:
    analysis = config.get("data_analysis")
    scripts = analysis.get("scripts") if isinstance(analysis, Mapping) else None
    if not isinstance(scripts, list):
        return None
    for index, script in enumerate(scripts):
        if not isinstance(script, Mapping):
            continue
        params = script.get("params")
        if str(script.get("file")) == "curve_fit" or (
            isinstance(params, Mapping)
            and str(params.get("module_type")) == "analyze_curve_fit"
        ):
            return index, script
    return None


def list_plot_recompute_targets(
    run: RunRecord | str | Path,
) -> tuple[PlotRecomputeTarget, ...]:
    """Return controls that the selected run can recompute safely."""
    config = _config(run)
    transform = config.get("df_transform")
    targets = list(_TRANSFORM_TARGETS) if isinstance(transform, Mapping) and isinstance(transform.get("params"), Mapping) else []
    if _curve_fit_script(config) is not None:
        targets.append(_FIT_TARGET)
    return tuple(targets)


def select_plot_recompute_target(
    run: RunRecord | str | Path,
    target_id: str | None,
) -> PlotRecomputeTarget | None:
    if not target_id:
        return None
    for target in list_plot_recompute_targets(run):
        if target.id == target_id:
            return target
    raise PlotRecomputeError("The selected recompute control is unavailable; reload the workspace.")


def plot_recompute_params_yaml(
    run: RunRecord | str | Path,
    target: PlotRecomputeTarget,
) -> str:
    """Return only the target's data-affecting parameter mapping."""
    config = _config(run)
    if target.stage == "df_transform":
        section = config.get("df_transform")
        params = section.get("params") if isinstance(section, Mapping) else None
    else:
        match = _curve_fit_script(config)
        params = match[1].get("params") if match is not None else None
    if not isinstance(params, Mapping):
        raise PlotRecomputeError(f"The {target.label} parameters are missing from master_config.yaml.")
    return yaml.safe_dump(dict(params), sort_keys=False, default_flow_style=False, width=1000)


def build_plot_recompute_draft(
    run: RunRecord | str | Path,
    target: PlotRecomputeTarget,
    params_text: str,
) -> PlotRecomputeDraft:
    """Validate a narrow replacement without allowing unrelated config edits."""
    record = _record(run)
    current_text = (record.path / "master_config.yaml").read_text(encoding="utf-8")
    current = _config(record)
    try:
        params = yaml.safe_load(params_text)
    except yaml.YAMLError as error:
        raise PlotRecomputeError(f"{target.label} YAML is invalid: {error}") from error
    if not isinstance(params, dict):
        raise PlotRecomputeError(f"{target.label} parameters must contain one YAML mapping.")
    updated = copy.deepcopy(current)
    if target.stage == "df_transform":
        updated["df_transform"]["params"] = params
        replacement = yaml.safe_dump({"df_transform": updated["df_transform"]}, sort_keys=False, default_flow_style=False, width=1000)
        section = "df_transform"
    else:
        match = _curve_fit_script(updated)
        if match is None:
            raise PlotRecomputeError("This run does not configure curve-fit analysis.")
        match[1]["params"] = params
        replacement = yaml.safe_dump({"data_analysis": updated["data_analysis"]}, sort_keys=False, default_flow_style=False, width=1000)
        section = "data_analysis"
    config_text = _replace_top_level_section(current_text, section, replacement)
    preview = parse_master_config_draft(config_text, expected_data_file=str(current.get("data_file") or ""))
    diff = "".join(difflib.unified_diff(current_text.splitlines(keepends=True), config_text.splitlines(keepends=True), fromfile="current/master_config.yaml", tofile="draft/master_config.yaml"))
    return PlotRecomputeDraft(target=target, params=params, config_text=config_text, diff_text=diff, issues=preview.issues)
