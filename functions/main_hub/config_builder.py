#!/usr/bin/env python3
"""Schema-aware assembly helpers for run-local ``master_config.yaml`` files."""

from __future__ import annotations

import ast
import copy
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping

import yaml

from .controller import EXPERIMENT_ROOT, PROJECT_ROOT, RunRecord, _is_within


STEP_DIRECTORIES = {
    "data_import": "data_import",
    "df_transform": "df_transform",
    "data_analysis": "data_analysis",
    "plotting": "plotting",
}
STEP_ORDER = tuple(STEP_DIRECTORIES)
DEFAULT_SETUP_MODULE_TYPES = {
    "data_import": "extract_2_wavelengths_timeseries_data",
    "df_transform": "df_transform_data",
    "plotting": "plot_lum_graph",
}
PLATE_FORMAT_DEFAULTS = {
    6: {"plate_format": 6, "row_num": 2, "col_num": 3, "index_num": "AB"},
    12: {"plate_format": 12, "row_num": 3, "col_num": 4, "index_num": "ABC"},
    24: {"plate_format": 24, "row_num": 4, "col_num": 6, "index_num": "ABCD"},
    48: {"plate_format": 48, "row_num": 6, "col_num": 8, "index_num": "ABCDEF"},
    96: {
        "plate_format": 96,
        "row_num": 8,
        "col_num": 12,
        "index_num": "ABCDEFGH",
    },
}
DEFAULT_REPORTING = {
    "enabled": True,
    "output_file": "experiment_hub.html",
    "rows_per_page": 50,
    "include_raw_data": True,
    "include_final_data": True,
    "include_analysis": True,
}


class _FirstKeySafeLoader(yaml.SafeLoader):
    """Load copy-template YAMLs while retaining the first documented alternative."""


class _UniqueKeySafeLoader(yaml.SafeLoader):
    """Reject duplicate keys in user-edited YAML drafts."""


def _construct_first_key_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        value = loader.construct_object(value_node, deep=deep)
        if key not in mapping:
            mapping[key] = value
    return mapping


_FirstKeySafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_first_key_mapping,
)


def _construct_unique_key_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"found duplicate key {key!r}",
                key_node.start_mark,
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_UniqueKeySafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_key_mapping,
)


@dataclass(frozen=True)
class ModuleOption:
    """One selectable Python function described by a step YAML."""

    step: str
    file: str
    module_type: str
    yaml_path: Path
    python_path: Path
    params: dict
    description: str

    @property
    def key(self) -> str:
        return f"{self.step}:{self.file}:{self.module_type}"

    @property
    def label(self) -> str:
        return f"{self.file}.py → {self.module_type}"

    def table_row(self) -> dict[str, str]:
        try:
            template_path = str(self.yaml_path.relative_to(PROJECT_ROOT))
        except ValueError:
            template_path = str(self.yaml_path)
        return {
            "Stage": self.step,
            "Python file": f"{self.file}.py",
            "Function": self.module_type,
            "Description": self.description,
            "Template": template_path,
        }


@dataclass(frozen=True)
class ValidationIssue:
    """One validation result attached to a config path."""

    severity: str
    path: str
    message: str


@dataclass(frozen=True)
class ConfigPreview:
    """Rendered config plus validation results and selected modules."""

    config: dict
    yaml_text: str
    issues: tuple[ValidationIssue, ...]
    selections: tuple[ModuleOption, ...]

    @property
    def valid(self) -> bool:
        return not any(issue.severity == "error" for issue in self.issues)


@dataclass(frozen=True)
class ConfigWriteResult:
    """Outcome of an atomic config write."""

    config_path: Path
    backup_path: Path | None
    changed: bool


_MODULE_PATTERN = re.compile(
    r"^\s*(?:#\s*)?module_type\s*:\s*['\"]?([^'\"#\s]+)",
    re.MULTILINE,
)
_FILE_PATTERN = re.compile(
    r"^\s*file\s*:\s*['\"]?([^'\"#\s]+)",
    re.MULTILINE,
)


def _normalize_copy_template(text: str) -> str:
    """Normalize indentation without changing the template's values."""
    expanded = text.expandtabs(8)
    file_match = re.search(r"^(\s*)file\s*:", expanded, re.MULTILINE)
    if file_match is None:
        return expanded
    base_indent = len(file_match.group(1))
    normalized = []
    for line in expanded.splitlines():
        stripped = line.lstrip(" ")
        indentation = len(line) - len(stripped)
        if (
            stripped
            and not stripped.startswith("#")
            and indentation >= base_indent
        ):
            line = line[base_indent:]
        normalized.append(line)
    return "\n".join(normalized)


def _template_defaults(text: str, module_type: str) -> dict:
    normalized = _normalize_copy_template(text)
    loaded = yaml.load(normalized, Loader=_FirstKeySafeLoader)
    if not isinstance(loaded, dict):
        loaded = {}
    params = {
        key: copy.deepcopy(value)
        for key, value in loaded.items()
        if key not in {"file", "module_type"}
    }
    return {"module_type": module_type, **params}


def _module_description(text: str, module_type: str) -> str:
    lines = text.expandtabs(8).splitlines()
    for index, line in enumerate(lines):
        match = _MODULE_PATTERN.match(line)
        if match is None or match.group(1) != module_type:
            continue
        comments = []
        for prior in reversed(lines[max(0, index - 4) : index]):
            comment = prior.strip()
            if not comment.startswith("#"):
                if comment:
                    break
                continue
            content = comment.lstrip("#").strip()
            if content and set(content) != {"-"} and ".py function" not in content:
                comments.append(content)
        if comments:
            return " ".join(reversed(comments))
    return f"Function {module_type} from the {Path(module_type).stem} step template."


def discover_config_modules(
    functions_root: str | Path = PROJECT_ROOT / "functions",
) -> tuple[ModuleOption, ...]:
    """Discover selectable module functions from the canonical step YAMLs."""
    root = Path(functions_root).expanduser().resolve()
    options = []
    for step in STEP_ORDER:
        folder = root / STEP_DIRECTORIES[step]
        for yaml_path in sorted(folder.glob("*.yaml"), key=lambda path: path.name.casefold()):
            text = yaml_path.read_text(encoding="utf-8")
            file_match = _FILE_PATTERN.search(text)
            file_name = file_match.group(1) if file_match else yaml_path.stem
            module_types = tuple(dict.fromkeys(_MODULE_PATTERN.findall(text)))
            for module_type in module_types:
                options.append(
                    ModuleOption(
                        step=step,
                        file=file_name,
                        module_type=module_type,
                        yaml_path=yaml_path.resolve(),
                        python_path=(folder / f"{file_name}.py").resolve(),
                        params=_template_defaults(text, module_type),
                        description=_module_description(text, module_type),
                    )
                )
    return tuple(options)


def modules_for_step(
    catalog: Iterable[ModuleOption],
    step: str,
) -> tuple[ModuleOption, ...]:
    """Return catalog options for one pipeline stage."""
    return tuple(option for option in catalog if option.step == step)


def module_catalog_by_key(
    catalog: Iterable[ModuleOption],
) -> dict[str, ModuleOption]:
    return {option.key: option for option in catalog}


def _read_mapping(path: Path) -> dict:
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _plate_format_for_run(run_path: Path) -> int | None:
    info = _read_mapping(run_path / "gen_template_info.yaml")
    metadata = info.get("metadata", {})
    if not isinstance(metadata, dict):
        return None
    try:
        plate_format = int(metadata.get("plate_format"))
    except (TypeError, ValueError):
        return None
    return plate_format if plate_format in PLATE_FORMAT_DEFAULTS else None


def _params_for_run(option: ModuleOption, run_path: Path) -> dict:
    params = copy.deepcopy(option.params)
    plate_format = _plate_format_for_run(run_path)
    if plate_format is not None and "plate_format" in params:
        params.update(PLATE_FORMAT_DEFAULTS[plate_format])
    return params


def _section_config(option: ModuleOption, run_path: Path) -> dict:
    return {
        "file": option.file,
        "params": _params_for_run(option, run_path),
    }


def _analysis_config(
    options: Iterable[ModuleOption],
    run_path: Path,
) -> dict:
    scripts = [_section_config(option, run_path) for option in options]
    return {"enabled": bool(scripts), "scripts": scripts}


def _render_section(title: str, key: str, value: object) -> str:
    body = yaml.safe_dump(
        {key: value},
        sort_keys=False,
        allow_unicode=True,
        width=1000,
    ).rstrip()
    return (
        "# ====================================================================================================\n\n"
        f"# {title}\n"
        f"{body}\n"
    )


def render_master_config(config: Mapping[str, object]) -> str:
    """Render a config with the generated template's durable step markers."""
    sections = [
        "# Configuration file with experimental metadata.\n\n"
        "# ====================================================================================================\n"
        "# ====================================================================================================\n\n"
        "# Experiment data file\n"
        + yaml.safe_dump(
            {"data_file": config["data_file"]},
            sort_keys=False,
            allow_unicode=True,
        ).rstrip()
        + "\n",
        _render_section("STEP 1: DATA IMPORT", "data_import", config["data_import"]),
        _render_section(
            "STEP 2: DATAFRAME TRANSFORMATION",
            "df_transform",
            config["df_transform"],
        ),
        _render_section(
            "STEP 3: DATA ANALYSIS",
            "data_analysis",
            config["data_analysis"],
        ),
        _render_section("STEP 4: PLOTTING", "plotting", config["plotting"]),
    ]
    known = {
        "data_file",
        "data_import",
        "df_transform",
        "data_analysis",
        "plotting",
        "reporting",
    }
    extras = {key: value for key, value in config.items() if key not in known}
    if extras:
        sections.append(
            "# ====================================================================================================\n\n"
            "# ADDITIONAL RUN SETTINGS\n"
            + yaml.safe_dump(
                extras,
                sort_keys=False,
                allow_unicode=True,
                width=1000,
            ).rstrip()
            + "\n"
        )
    sections.append(
        _render_section(
            "STEP 5: REPORTING",
            "reporting",
            config.get("reporting", DEFAULT_REPORTING),
        )
    )
    sections.append(
        "# ====================================================================================================\n"
        "# ====================================================================================================\n"
    )
    return "\n".join(sections)


def _function_names(path: Path) -> set[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, SyntaxError):
        return set()
    return {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def validate_master_config(
    config: Mapping[str, object],
    selections: Iterable[ModuleOption] = (),
    *,
    expected_data_file: str | None = None,
) -> tuple[ValidationIssue, ...]:
    """Validate the keys and compatibility rules consumed by ``master_main.py``."""
    issues: list[ValidationIssue] = []

    def error(path: str, message: str):
        issues.append(ValidationIssue("error", path, message))

    data_file = config.get("data_file")
    if not isinstance(data_file, str) or not data_file.endswith(".xlsx"):
        error("data_file", "Set data_file to the run workbook name ending in .xlsx.")
    elif expected_data_file is not None and data_file != expected_data_file:
        error(
            "data_file",
            f"New-run configs must use {expected_data_file!r}.",
        )

    present_steps = [key for key in config if key in STEP_ORDER]
    if present_steps != list(STEP_ORDER):
        error(
            "root",
            "Keep processing sections ordered as data_import, df_transform, "
            "data_analysis, then plotting.",
        )

    for step in ("data_import", "df_transform", "plotting"):
        section = config.get(step)
        if not isinstance(section, dict):
            error(step, "Section must be a mapping.")
            continue
        if not section.get("file"):
            error(f"{step}.file", "Select a source Python file.")
        params = section.get("params")
        if not isinstance(params, dict):
            error(f"{step}.params", "Parameters must be a mapping.")
        elif not params.get("module_type"):
            error(f"{step}.params.module_type", "Select a module function.")

    transform = config.get("df_transform", {})
    transform_params = transform.get("params", {}) if isinstance(transform, dict) else {}
    if isinstance(transform_params, dict) and not isinstance(
        transform_params.get("plotting_label"), dict
    ):
        error(
            "df_transform.params.plotting_label",
            "The transform template must provide plotting_label settings.",
        )

    analysis = config.get("data_analysis")
    if not isinstance(analysis, dict):
        error("data_analysis", "Section must be a mapping.")
    else:
        enabled = analysis.get("enabled")
        scripts = analysis.get("scripts")
        if not isinstance(enabled, bool):
            error("data_analysis.enabled", "Use true or false.")
        if not isinstance(scripts, list):
            error("data_analysis.scripts", "Scripts must be an ordered list.")
        elif enabled and not scripts:
            error(
                "data_analysis.scripts",
                "Select at least one analysis module or disable analysis.",
            )
        else:
            for index, script in enumerate(scripts):
                prefix = f"data_analysis.scripts[{index}]"
                if not isinstance(script, dict):
                    error(prefix, "Each analysis script must be a mapping.")
                    continue
                if not script.get("file"):
                    error(f"{prefix}.file", "Select an analysis Python file.")
                params = script.get("params")
                if not isinstance(params, dict) or not params.get("module_type"):
                    error(
                        f"{prefix}.params.module_type",
                        "Select an analysis module function.",
                    )

    selected = tuple(selections)
    if selected:
        for step in ("data_import", "df_transform", "plotting"):
            option = next(
                (option for option in selected if option.step == step),
                None,
            )
            if option is None:
                continue
            section = config.get(step, {})
            params = section.get("params", {}) if isinstance(section, dict) else {}
            if (
                not isinstance(section, dict)
                or section.get("file") != option.file
                or not isinstance(params, dict)
                or params.get("module_type") != option.module_type
            ):
                error(
                    step,
                    "Use the module selector to change this stage's file or function; "
                    "the YAML editor is for its parameters.",
                )
        expected_analysis = [
            (option.file, option.module_type)
            for option in selected
            if option.step == "data_analysis"
        ]
        actual_analysis = []
        if isinstance(analysis, dict) and isinstance(analysis.get("scripts"), list):
            for script in analysis["scripts"]:
                if not isinstance(script, dict):
                    continue
                params = script.get("params", {})
                actual_analysis.append(
                    (
                        script.get("file"),
                        params.get("module_type")
                        if isinstance(params, dict)
                        else None,
                    )
                )
        if actual_analysis != expected_analysis or (
            isinstance(analysis, dict)
            and analysis.get("enabled") != bool(expected_analysis)
        ):
            error(
                "data_analysis",
                "Use the analysis selector to add, remove, or reorder analysis "
                "modules; edit their parameters in YAML.",
            )

    module_references = []
    for step in ("data_import", "df_transform", "plotting"):
        section = config.get(step, {})
        params = section.get("params", {}) if isinstance(section, dict) else {}
        if isinstance(section, dict) and isinstance(params, dict):
            module_references.append(
                (
                    step,
                    str(section.get("file") or ""),
                    str(params.get("module_type") or ""),
                    step,
                )
            )
    if isinstance(analysis, dict) and isinstance(analysis.get("scripts"), list):
        for index, script in enumerate(analysis["scripts"]):
            if not isinstance(script, dict):
                continue
            params = script.get("params", {})
            if isinstance(params, dict):
                module_references.append(
                    (
                        "data_analysis",
                        str(script.get("file") or ""),
                        str(params.get("module_type") or ""),
                        f"data_analysis.scripts[{index}]",
                    )
                )
    for step, file_name, module_type, issue_path in module_references:
        if not file_name or not module_type:
            continue
        python_path = (
            PROJECT_ROOT
            / "functions"
            / STEP_DIRECTORIES[step]
            / f"{file_name}.py"
        )
        if not python_path.is_file():
            error(issue_path, f"Python file not found: {python_path}")
        elif module_type not in _function_names(python_path):
            error(
                f"{issue_path}.params.module_type",
                f"{module_type!r} is not defined in {python_path.name}.",
            )

    import_module = (
        config.get("data_import", {}).get("params", {}).get("module_type")
        if isinstance(config.get("data_import"), dict)
        else None
    )
    transform_module = (
        transform_params.get("module_type")
        if isinstance(transform_params, dict)
        else None
    )
    plotting_module = (
        config.get("plotting", {}).get("params", {}).get("module_type")
        if isinstance(config.get("plotting"), dict)
        else None
    )
    if import_module == "extract_mix_data" and transform_module != "df_transform_mix_data":
        error(
            "df_transform.params.module_type",
            "extract_mix_data requires df_transform_mix_data.",
        )
    if transform_module == "df_transform_mix_data" and import_module != "extract_mix_data":
        error(
            "data_import.params.module_type",
            "df_transform_mix_data requires extract_mix_data.",
        )
    if transform_module == "df_transform_mix_data" and plotting_module != "plot_lum_graph":
        error(
            "plotting.params.module_type",
            "The mixed transform currently requires plot_lum_graph.",
        )
    return tuple(issues)


def build_master_config_preview(
    run: RunRecord | str | Path,
    *,
    data_import: ModuleOption,
    df_transform: ModuleOption,
    data_analysis: Iterable[ModuleOption] = (),
    plotting: ModuleOption,
    plate_format: int | None = None,
) -> ConfigPreview:
    """Build a config without writes, optionally using an unsaved draft's geometry."""
    run_path = (
        run.path if isinstance(run, RunRecord) else Path(run).expanduser().resolve()
    )
    analysis_options = tuple(data_analysis)
    selections = (data_import, df_transform, *analysis_options, plotting)
    expected_steps = (
        ("data_import", data_import),
        ("df_transform", df_transform),
        *(("data_analysis", option) for option in analysis_options),
        ("plotting", plotting),
    )
    for expected, option in expected_steps:
        if option.step != expected:
            raise ValueError(
                f"Expected a {expected} option, received {option.step}:{option.key}."
            )

    existing = _read_mapping(run_path / "master_config.yaml")
    known = {
        "data_file",
        "data_import",
        "df_transform",
        "data_analysis",
        "plotting",
        "reporting",
    }
    config = {
        "data_file": f"{run_path.name}.xlsx",
        "data_import": _section_config(data_import, run_path),
        "df_transform": _section_config(df_transform, run_path),
        "data_analysis": _analysis_config(analysis_options, run_path),
        "plotting": _section_config(plotting, run_path),
    }
    config.update({key: value for key, value in existing.items() if key not in known})
    if plate_format is not None:
        geometry = PLATE_FORMAT_DEFAULTS[plate_format]
        for section in (
            config["data_import"], config["df_transform"],
            *config["data_analysis"]["scripts"], config["plotting"],
        ):
            if "plate_format" in section["params"]:
                section["params"].update(geometry)
    config["reporting"] = copy.deepcopy(
        existing.get("reporting", DEFAULT_REPORTING)
        if isinstance(existing.get("reporting", DEFAULT_REPORTING), dict)
        else DEFAULT_REPORTING
    )
    issues = validate_master_config(
        config,
        selections,
        expected_data_file=f"{run_path.name}.xlsx",
    )
    return ConfigPreview(
        config=config,
        yaml_text=render_master_config(config),
        issues=issues,
        selections=selections,
    )


def parse_master_config_draft(
    yaml_text: str,
    *,
    selections: Iterable[ModuleOption] = (),
    expected_data_file: str | None = None,
) -> ConfigPreview:
    """Parse and validate an editable YAML draft without rewriting its text."""
    if not yaml_text.strip():
        raise ValueError("The YAML draft is empty.")
    try:
        loaded = yaml.load(yaml_text, Loader=_UniqueKeySafeLoader)
    except yaml.YAMLError as exc:
        problem = getattr(exc, "problem", None) or str(exc)
        mark = getattr(exc, "problem_mark", None)
        location = (
            f" at line {mark.line + 1}, column {mark.column + 1}"
            if mark is not None
            else ""
        )
        raise ValueError(f"YAML syntax error{location}: {problem}") from exc
    if not isinstance(loaded, dict):
        raise ValueError("The YAML draft must contain one top-level mapping.")
    selected = tuple(selections)
    return ConfigPreview(
        config=loaded,
        yaml_text=yaml_text,
        issues=validate_master_config(
            loaded,
            selected,
            expected_data_file=expected_data_file,
        ),
        selections=selected,
    )


def write_master_config(
    run: RunRecord | str | Path,
    preview: ConfigPreview,
    *,
    experiment_root: str | Path = EXPERIMENT_ROOT,
) -> ConfigWriteResult:
    """Atomically write a validated preview and retain the previous config."""
    if not preview.valid:
        raise ValueError("Fix the configuration validation errors before writing.")
    run_path = (
        run.path if isinstance(run, RunRecord) else Path(run).expanduser().resolve()
    )
    root = Path(experiment_root).expanduser().resolve()
    if not _is_within(run_path, root):
        raise ValueError(f"Run folder is outside the experiment root: {run_path}")
    if not run_path.is_dir():
        raise FileNotFoundError(f"Run folder not found: {run_path}")

    config_path = run_path / "master_config.yaml"
    current_text = (
        config_path.read_text(encoding="utf-8") if config_path.exists() else None
    )
    if current_text == preview.yaml_text:
        return ConfigWriteResult(config_path.resolve(), None, False)

    backup_path = None
    if current_text is not None:
        backup_path = run_path / "master_config.before-main-hub.yaml"
        backup_path.write_text(current_text, encoding="utf-8")

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".master_config.",
        suffix=".yaml",
        dir=run_path,
        text=True,
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(preview.yaml_text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, config_path)
    finally:
        temporary_path.unlink(missing_ok=True)
    return ConfigWriteResult(
        config_path=config_path.resolve(),
        backup_path=backup_path.resolve() if backup_path else None,
        changed=True,
    )
