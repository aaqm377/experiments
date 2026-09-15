#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 10 15:20:04 2025

@author: andres

Main script for data import, analysis, plotting, and run reporting.
"""

# ====================================================================================================

## Loading an experimental folder
import importlib
import json
import yaml
import os
import pandas as pd
import re
import argparse
import time
from datetime import datetime
from pathlib import Path

from functions.pipeline_stages import (
    PIPELINE_STAGES,
    STAGE_LABELS,
    inspect_pipeline_stages,
    load_pipeline_state,
    load_stage_cache,
    normalize_stages,
    record_stage_success,
    save_stage_cache,
    validate_execution_plan,
)

import sys
# print("Python executable:", sys.executable)
# print("Env prefix:", sys.prefix)

# import qtpy
# print("qtpy version:", qtpy.__version__)

# from qtpy import API_NAME
# print("Qt backend in use:", API_NAME)

# import tkinter as tk
# from tkinter import filedialog

# IMPORTANT: avoid bringing Tk into memory unless we actually need it.
# (We'll import tkinter inside the function if/when we fall back to Tk.)


# --- DO NOT chdir here; let Spyder manage the working directory ---
script_dir = os.path.dirname(os.path.abspath(__file__))

# If you really need your project on the path, APPEND instead of INSERT(0)
if script_dir not in sys.path:
    sys.path.append(script_dir)  # <-- changed from insert(0, ...)

# Pipeline runs write files and do not display figures. Use a headless backend
# by default so Main Hub workers do not try to start a macOS/Qt GUI session.
try:
    import matplotlib
    matplotlib.use(os.environ.get("MPLBACKEND", "Agg"))
except Exception:
    pass

# Preflight: warn if something would shadow site-packages
def _warn_for_shadowing(root_dir, names=("numpy", "pandas", "yaml", "tkinter", "matplotlib")):
    try:
        entries = {name.lower() for name in os.listdir(root_dir)}
    except Exception:
        return
    for n in names:
        if f"{n}.py" in entries or n in entries:
            print(f"⚠️  Possible shadowing: found '{n}' or '{n}.py' in {root_dir}. "
                  "Rename or move it to avoid import errors.")

_warn_for_shadowing(script_dir)

MAIN_HUB_EVENT_PREFIX = "MAIN_HUB_EVENT "


def _emit_pipeline_event(event, **payload):
    """Emit one machine-readable progress line alongside normal console output."""
    print(
        MAIN_HUB_EVENT_PREFIX
        + json.dumps(
            {
                "event": event,
                "timestamp": datetime.now().astimezone().isoformat(
                    timespec="seconds"
                ),
                **payload,
            },
            sort_keys=True,
        ),
        flush=True,
    )


def _register_plot_iteration_baseline(experiment_path):
    """Persist a post-Plotting baseline without blocking legacy plot output."""
    from functions.main_hub.plot_iterations import (
        PlotIterationError,
        register_plot_iteration_baseline,
    )

    try:
        catalog = register_plot_iteration_baseline(experiment_path)
    except PlotIterationError as error:
        # Per-plot editing is optional. A legacy/malformed/no-index plot output
        # must not make an otherwise successful pipeline fail.
        print(f"Plot iteration baseline was not registered: {error}")
        return None
    print(f"Registered plot iteration baseline: {catalog.current_baseline_id}")
    return catalog.current_baseline_id




# Import configuration parameters from .yaml file
def load_config(experiment_path):
    config_file = os.path.join(experiment_path, "master_config.yaml")
    with open(config_file, "r") as f:
        config = yaml.safe_load(f)

    alias_to_canonical = {
        "inducer_1": "parameter_1",
        "inducer_2": "parameter_2",
        "inducer_1_value": "parameter_1_value",
        "inducer_2_value": "parameter_2_value",
        "inducer_1_concentration": "parameter_1_value",
        "inducer_2_concentration": "parameter_2_value",
        "inducer_1_units": "parameter_1_units",
        "inducer_2_units": "parameter_2_units",
    }

    canonical_to_legacy = {
        "parameter_1": "inducer_1",
        "parameter_2": "inducer_2",
        "parameter_1_value": "inducer_1_value",
        "parameter_2_value": "inducer_2_value",
        "parameter_1_concentration": "inducer_1_value",
        "parameter_2_concentration": "inducer_2_value",
        "parameter_1_units": "inducer_1_units",
        "parameter_2_units": "inducer_2_units",
    }

    def _normalize(value):
        if isinstance(value, dict):
            normalized = {k: _normalize(v) for k, v in value.items()}
            for legacy_key, new_key in alias_to_canonical.items():
                if legacy_key in normalized and new_key not in normalized:
                    normalized[new_key] = normalized[legacy_key]
            for new_key, legacy_key in canonical_to_legacy.items():
                if new_key in normalized and legacy_key not in normalized:
                    normalized[legacy_key] = normalized[new_key]
            return normalized
        if isinstance(value, list):
            return [_normalize(item) for item in value]
        if isinstance(value, str):
            return alias_to_canonical.get(value, value)
        return value

    return _normalize(config)





# Import desired function from module according to master_config.yaml
def dynamic_import(module_path, function_name):
    
    # For module: script name should follow {import_type} or {plot_type}
    try:
        module = importlib.import_module(module_path)
    except ModuleNotFoundError as e:
        print("\n❌ ModuleNotFoundError:")
        print(f"  → Tried to import module: '{module_path}'")
        print(f"  → Error message: {e}")
        raise



    # For function: function name IN module should follow "extract_{import_type}_data" or "plot_{plot_type}
    try:
        func = getattr(module, function_name)
    except AttributeError as e:
        print("\n❌ AttributeError:")
        print(f"  → Module '{module_path}' found, but function '{function_name}' does not exist.")
        print(f"  → Error message: {e}")
        raise
                                                                                                                                                                         
    return func


def _safe_sheet_name(name, used_names):
    """Return a unique Excel sheet name that fits Excel's 31-character limit."""
    base = str(name)[:31]
    candidate = base
    suffix = 1
    while candidate in used_names:
        suffix_text = f"_{suffix}"
        candidate = f"{base[:31 - len(suffix_text)]}{suffix_text}"
        suffix += 1
    used_names.add(candidate)
    return candidate


def _analysis_result_to_dataframe(result):
    """Normalize an analysis return value to a DataFrame for Excel export."""
    if isinstance(result, pd.DataFrame):
        return result
    if isinstance(result, pd.Series):
        return result.to_frame().T
    if isinstance(result, dict):
        return pd.DataFrame([result])
    if isinstance(result, (list, tuple)):
        return pd.DataFrame(result)
    return pd.DataFrame([{"value": result}])


def _summarize_dataframe_payload(payload):
    """Return JSON-safe row/column summaries for standard or mixed payloads."""
    if isinstance(payload, pd.DataFrame):
        return {
            "rows": int(payload.shape[0]),
            "columns": int(payload.shape[1]),
        }
    if isinstance(payload, dict):
        return {
            str(key): _summarize_dataframe_payload(value)
            for key, value in payload.items()
        }
    return {"type": type(payload).__name__}


def _running_in_terminal():
    """Return True when the script has an interactive terminal attached."""
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except Exception:
        return False


def _extract_run_date(folder_name):
    """Parse the YYMMDD prefix used by experiment run folders."""
    match = re.match(r"^(?P<date>\d{6})_", folder_name)
    if not match:
        return None
    return match.group("date")


def _recent_experiment_folders(experiment_root, limit=10):
    """Return the newest dated experiment folders under experiment_root."""
    dated_folders = []
    try:
        folder_names = os.listdir(experiment_root)
    except Exception:
        return dated_folders

    for folder_name in folder_names:
        folder_path = os.path.join(experiment_root, folder_name)
        if not os.path.isdir(folder_path):
            continue

        run_date = _extract_run_date(folder_name)
        if run_date is None:
            continue

        dated_folders.append((run_date, folder_name, folder_path))

    dated_folders.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return dated_folders[:limit]


def _prompt_for_recent_experiment_folder(experiment_root):
    """Prompt for a folder by index using the 10 newest dated experiment runs."""
    recent_folders = _recent_experiment_folders(experiment_root, limit=10)
    if not recent_folders:
        print(f"❌ No dated experiment folders found in '{experiment_root}'.")
        return ""

    print("\nSelect Experiment Folder")
    for index, (run_date, folder_name, _) in enumerate(recent_folders):
        print(f"[{index}] {folder_name}")

    while True:
        choice = input("Choose 0-9 (Enter to cancel): ").strip()
        if choice == "":
            return ""
        if choice.isdigit():
            selected_index = int(choice)
            if 0 <= selected_index < len(recent_folders):
                return recent_folders[selected_index][2]
        print("Invalid choice. Enter a number from 0 to 9.")


def run_data_analysis(
    analysis_config,
    grouped,
    df,
    results_folder,
    wavelength_payload,
    norm_string_payload,
    transform_config,
):
    """Run configured analysis scripts in order and export their outputs."""
    if not analysis_config or not analysis_config.get("enabled", False):
        return {}

    scripts = analysis_config.get("scripts", [])
    analysis_outputs = {}
    if not scripts:
        print("Data analysis is enabled, but no scripts were configured. Writing placeholder workbook.")
        analysis_outputs["analysis"] = pd.DataFrame([{"status": "no analysis scripts configured"}])
    else:
        for script_config in scripts:
            analysis_type = script_config["file"]
            analysis_module = script_config["params"]["module_type"]
            analysis_func = dynamic_import(
                f"functions.data_analysis.{analysis_type}",
                analysis_module,
            )

            analysis_params = script_config.get("params", {})
            merged_params = transform_config | analysis_params

            print(f"Running data analysis: {analysis_type}.{analysis_module}")
            analysis_result = analysis_func(
                grouped,
                df,
                results_folder,
                wavelength_payload,
                norm_string_payload,
                merged_params,
            )
            analysis_outputs[analysis_type] = analysis_result

    analysis_output_path = os.path.join(results_folder, "analysis.xlsx")
    used_sheet_names = set()
    with pd.ExcelWriter(analysis_output_path, engine="openpyxl") as writer:
        for analysis_name, analysis_result in analysis_outputs.items():
            sheet_name = _safe_sheet_name(analysis_name, used_sheet_names)
            output_df = _analysis_result_to_dataframe(analysis_result)
            output_df.to_excel(writer, sheet_name=sheet_name, index=False)

    print(f"Saved analysis workbook to '{analysis_output_path}'.")
    return analysis_outputs






# # Select main experimental folder that contains raw_data folder with raw_data.xlsx, template.xlsx, and plate_setup.xlsx
# def select_experiment_folder():
#     root = tk.Tk()
#     root.withdraw()  # Hide the root window
    
#     initial_dir = os.path.dirname(os.path.abspath(__file__))
#     folder = filedialog.askdirectory(title="Select Experiment Folder", initialdir=f'{initial_dir}/Experiments/experiment_data')
#     return folder


# ---- SAFE FOLDER PICKER ----
# def select_experiment_folder():
#     """Use Qt's native file dialog, fallback to Tk only if Qt fails."""
#     import os
#     script_dir = os.path.dirname(os.path.abspath(__file__))
#     initial_dir = os.path.join(script_dir, "experiment_data")

#     # 1) Qt path
#     try:
#         from qtpy import QtWidgets
#         print("✅ Using Qt file dialog (starting in:", initial_dir, ")")
#         app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
#         path = QtWidgets.QFileDialog.getExistingDirectory(
#             None,
#             "Select Experiment Folder",
#             directory=initial_dir   # <-- important fix
#         )
#         return path or ""
#     except Exception as e:
#         print("⚠️ Qt failed, falling back to Tk:", e)

#     # 2) Tk fallback
#     try:
#         import tkinter as tk
#         from tkinter import filedialog
#         print("⚠️ Using Tk file dialog (starting in:", initial_dir, ")")
#         root = tk.Tk()
#         root.withdraw()
#         root.attributes("-topmost", True)
#         try:
#             folder = filedialog.askdirectory(title="Select Experiment Folder", initialdir=initial_dir)
#             return folder or ""
#         finally:
#             root.update_idletasks()
#             root.destroy()
#     except Exception as e:
#         print("❌ Failed to open folder dialog:", e)
#         return ""

def select_experiment_folder():
    """Robust folder picker:
       - In an interactive terminal: show the 10 newest dated experiment folders
         and prompt for a 0-9 selection.
       - Else: use Qt dialog, with Spyder on macOS using AppleScript first.
       - Final fallback: Tk dialog if Qt cannot open.
    """
    import os, sys, subprocess#, shlex

    script_dir  = os.path.dirname(os.path.abspath(__file__))
    initial_dir = os.path.join(script_dir, "experiment_data")
    if not os.path.isdir(initial_dir):
        initial_dir = script_dir  # graceful fallback

    if _running_in_terminal():
        print("✅ Using terminal folder picker (recent experiment folders)")
        return _prompt_for_recent_experiment_folder(initial_dir)

    # Helper: detect Spyder
    def _running_in_spyder():
        try:
            from IPython import get_ipython
            ip = get_ipython()
            return bool(ip) and "spyder" in str(type(ip)).lower()
        except Exception:
            return False

    # 1) macOS + Spyder → AppleScript native dialog (no dead zone)
    if sys.platform == "darwin" and _running_in_spyder():
        try:
            # Build an AppleScript that opens a folder chooser starting in initial_dir
            # and returns the POSIX path.
            # Note: we must escape quotes for osascript.
            prompt = "Select Experiment Folder"
            osa = (
                'POSIX path of (choose folder '
                f'with prompt "{prompt}" '
                f'default location POSIX file "{initial_dir}"'
                ')'
            )
            # Run osascript
            result = subprocess.run(
                ["osascript", "-e", osa],
                capture_output=True,
                text=True,
                check=False,
            )
            path = result.stdout.strip()
            if path:
                return path.rstrip("/")  # normalize
            else:
                return ""
        except Exception as e:
            print("⚠️ AppleScript picker failed, trying Qt:", e)

    # 2) Qt path (works well outside Spyder; okay inside on many setups)
    try:
        from qtpy import QtWidgets
        print("✅ Using Qt file dialog (starting in:", initial_dir, ")")
        # app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        path = QtWidgets.QFileDialog.getExistingDirectory(
            None,
            "Select Experiment Folder",
            directory=initial_dir  # correct keyword for starting directory
        )
        return path or ""
    except Exception as e:
        print("⚠️ Qt failed, falling back to Tk:", e)

    # 3) Tk fallback (destroy the root to avoid ghosts)
    try:
        import tkinter as tk
        from tkinter import filedialog
        print("⚠️ Using Tk file dialog (starting in:", initial_dir, ")")
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        try:
            folder = filedialog.askdirectory(
                title="Select Experiment Folder",
                initialdir=initial_dir
            )
            return folder or ""
        finally:
            root.update_idletasks()
            root.destroy()
    except Exception as e:
        print("❌ Failed to open folder dialog:", e)
        return ""


def _resolve_experiment_path(explicit_folder):
    """Resolve an explicit folder argument to an existing experiment path."""
    if not explicit_folder:
        return ""

    candidate = os.path.expanduser(explicit_folder)
    if not os.path.isabs(candidate):
        candidate = os.path.abspath(os.path.join(script_dir, candidate))

    if os.path.isdir(candidate):
        return candidate

    experiment_data_candidate = os.path.abspath(os.path.join(script_dir, "experiment_data", explicit_folder))
    if os.path.isdir(experiment_data_candidate):
        return experiment_data_candidate

    print(f"❌ Folder not found: '{explicit_folder}'")
    return ""


# Run extraction, analysis, plotting, and reporting
def main():
    pipeline_started = time.perf_counter()
    stage_durations = {}

    parser = argparse.ArgumentParser(
        description="Run experiment data import, analysis, plotting, and reporting."
    )
    parser.add_argument(
        "--folder",
        help="Explicit experiment folder to process. Accepts an absolute path, a relative path, or a folder name under experiment_data/.",
    )
    parser.add_argument(
        "--stages",
        nargs="+",
        choices=PIPELINE_STAGES,
        help=(
            "Run only the selected ordered stages. Omit this option to run every "
            "enabled stage."
        ),
    )
    args = parser.parse_args()

    experiment_path = _resolve_experiment_path(args.folder) if args.folder else ""
    if not experiment_path:
        experiment_path = select_experiment_folder()
    if not experiment_path:
        print("No folder selected. Exiting.")
        return

    from functions.experiment_records.research_records import ensure_research_record

    record_plan = ensure_research_record(experiment_path)
    if record_plan.action != "unchanged":
        print(
            f"Experiment research record {record_plan.action}d: "
            f"{record_plan.note_path}"
        )

    # Export configuration parameters from config.yaml
    config = load_config(experiment_path)
    with open(
        os.path.join(experiment_path, "master_config.yaml"),
        "r",
        encoding="utf-8",
    ) as config_handle:
        pipeline_config = yaml.safe_load(config_handle)
    if not isinstance(pipeline_config, dict):
        raise TypeError("master_config.yaml must contain one top-level mapping.")
    
    import_type =       f"{config['data_import']['file']}"
    import_module =     f"{config['data_import']['params']['module_type']}"
    
    transform_type =    f"{config['df_transform']['file']}"
    transform_module =  f"{config['df_transform']['params']['module_type']}"

    analysis_config =   config.get('data_analysis', {})
    
    plotting_type =       f"{config['plotting']['file']}"
    plotting_module =  f"{config['plotting']['params']['module_type']}"
    
    data_file = os.path.abspath(os.path.join(experiment_path, 'raw_data', config["data_file"]))


    # Create a results folder for downstream outputs, including PDF and SVG plots
    results_folder = os.path.join(experiment_path, 'results')
    os.makedirs(results_folder, exist_ok=True)

    reporting_config = config.get("reporting", {})
    if reporting_config is None:
        reporting_config = {}
    if not isinstance(reporting_config, dict):
        raise TypeError("reporting configuration must be a mapping.")

    selected_stages = normalize_stages(args.stages, pipeline_config)
    if not selected_stages:
        print("No enabled pipeline stages were selected. Exiting.")
        return
    minimum_raw_files = 2 if import_module in {
        "extract_mix_data",
        "extract_wavelength_2_source_snap_data",
        "extract_wavelength_2_source_timeseries_data",
    } else 1
    stage_statuses = inspect_pipeline_stages(
        experiment_path,
        pipeline_config,
        minimum_raw_files=minimum_raw_files,
    )
    validate_execution_plan(selected_stages, stage_statuses)
    print(
        "Selective pipeline plan: "
        + " → ".join(STAGE_LABELS[stage] for stage in selected_stages)
    )
    _emit_pipeline_event(
        "pipeline_started",
        stages=list(selected_stages),
    )

    state = load_pipeline_state(experiment_path)
    import_result = None
    grouped = None
    df = None
    norm_string = None
    wavelength_payload = None
    analysis_outputs = {}

    if "data_import" in selected_stages:
        _emit_pipeline_event("stage_started", stage="data_import")
        stage_started = time.perf_counter()
        import_func = dynamic_import(
            f"functions.data_import.{import_type}",
            f"{import_module}",
        )
        import_result = import_func(data_file, config['data_import']['params'])
        if import_module == "extract_mix_data":
            if not isinstance(import_result, dict):
                raise TypeError(
                    "extract_mix_data must return a source bundle with 'snap' and 'time' entries."
                )
        else:
            from functions.readouts import order_wavelength_payload

            imported_df, wavelength_payload = import_result
            wavelength_payload = order_wavelength_payload(wavelength_payload)
            import_result = (imported_df, wavelength_payload)
        import_cache = save_stage_cache(
            experiment_path,
            "data_import",
            import_result,
        )
        stage_durations["data_import"] = round(
            time.perf_counter() - stage_started,
            3,
        )
        state = record_stage_success(
            experiment_path,
            pipeline_config,
            state,
            "data_import",
            artifacts=(import_cache,),
        )
        _emit_pipeline_event(
            "stage_completed",
            stage="data_import",
            duration_seconds=stage_durations["data_import"],
        )

    if "df_transform" in selected_stages:
        _emit_pipeline_event("stage_started", stage="df_transform")
        if import_result is None:
            import_result = load_stage_cache(experiment_path, "data_import")
        stage_started = time.perf_counter()
        transform_func = dynamic_import(
            f"functions.df_transform.{transform_type}",
            f"{transform_module}",
        )
        if transform_module == 'df_transform_mix_data':
            grouped, df, norm_string, wavelength_payload = transform_func(
                results_folder,
                import_result,
                config['df_transform']['params'],
            )
        else:
            imported_df, wavelength_payload = import_result
            grouped, df, norm_string = transform_func(
                results_folder,
                imported_df,
                wavelength_payload,
                config['df_transform']['params'],
            )
        transform_cache = save_stage_cache(
            experiment_path,
            "df_transform",
            {
                "grouped": grouped,
                "df": df,
                "norm_string": norm_string,
                "wavelength_payload": wavelength_payload,
            },
        )
        stage_durations["df_transform"] = round(
            time.perf_counter() - stage_started,
            3,
        )
        state = record_stage_success(
            experiment_path,
            pipeline_config,
            state,
            "df_transform",
            artifacts=(
                transform_cache,
                os.path.join(results_folder, "final_data.xlsx"),
            ),
        )
        _emit_pipeline_event(
            "stage_completed",
            stage="df_transform",
            duration_seconds=stage_durations["df_transform"],
        )

    needs_transform_cache = any(
        stage in selected_stages for stage in ("data_analysis", "plotting")
    )
    if needs_transform_cache and grouped is None:
        transform_payload = load_stage_cache(experiment_path, "df_transform")
        grouped = transform_payload["grouped"]
        df = transform_payload["df"]
        norm_string = transform_payload["norm_string"]
        wavelength_payload = transform_payload["wavelength_payload"]

    if "data_analysis" in selected_stages:
        _emit_pipeline_event("stage_started", stage="data_analysis")
        stage_started = time.perf_counter()
        analysis_outputs = run_data_analysis(
            analysis_config,
            grouped,
            df,
            results_folder,
            wavelength_payload,
            norm_string,
            config['df_transform']['params'],
        )
        stage_durations["data_analysis"] = round(
            time.perf_counter() - stage_started,
            3,
        )
        state = record_stage_success(
            experiment_path,
            pipeline_config,
            state,
            "data_analysis",
            artifacts=(os.path.join(results_folder, "analysis.xlsx"),),
        )
        _emit_pipeline_event(
            "stage_completed",
            stage="data_analysis",
            duration_seconds=stage_durations["data_analysis"],
        )

    if "plotting" in selected_stages:
        from functions.plotting.config_compat import normalize_plotting_config

        _emit_pipeline_event("stage_started", stage="plotting")
        before_plots = {
            path: (path.stat().st_mtime_ns, path.stat().st_size)
            for pattern in ("*.pdf", "*.svg", "*.png", "plot_index.json")
            for path in Path(results_folder).rglob(pattern)
            if path.is_file() and not any(part.startswith(".") for part in path.parts)
        }
        stage_started = time.perf_counter()
        plot_func = dynamic_import(
            f"functions.plotting.{plotting_type}",
            f"{plotting_module}",
        )
        plotting_params = normalize_plotting_config(
            config['plotting']['params'] | config['df_transform']['params'],
            plotting_type=plotting_type,
        )
        plot_func(
            grouped,
            df,
            experiment_path,
            wavelength_payload,
            norm_string,
            plotting_params,
        )
        stage_durations["plotting"] = round(
            time.perf_counter() - stage_started,
            3,
        )
        plot_artifacts = []
        for pattern in ("*.pdf", "*.svg", "*.png", "plot_index.json"):
            for path in Path(results_folder).rglob(pattern):
                if not path.is_file() or any(
                    part.startswith(".") for part in path.parts
                ):
                    continue
                signature = (path.stat().st_mtime_ns, path.stat().st_size)
                if before_plots.get(path) != signature:
                    plot_artifacts.append(path)
        state = record_stage_success(
            experiment_path,
            pipeline_config,
            state,
            "plotting",
            artifacts=plot_artifacts,
        )
        # A successful Plotting stage is the only point at which a new canonical
        # per-plot baseline may be registered. The registry retains prior v1+
        # edits and marks them stale when this config/data/index fingerprint
        # changes, while legacy unindexed output remains a valid pipeline result.
        iteration_baseline_id = _register_plot_iteration_baseline(experiment_path)
        _emit_pipeline_event(
            "stage_completed",
            stage="plotting",
            duration_seconds=stage_durations["plotting"],
            plot_iteration_baseline_id=iteration_baseline_id,
        )

    if "reporting" in selected_stages:
        _emit_pipeline_event("stage_started", stage="reporting")
        from functions.reporting.html_report import generate_experiment_hub

        stage_started = time.perf_counter()
        runtime_manifest = {
            "completed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "duration_seconds": round(time.perf_counter() - pipeline_started, 3),
            "timings_seconds": stage_durations,
            "pipeline_execution": {
                "selected_stages": list(selected_stages),
            },
        }
        if grouped is not None and df is not None:
            runtime_manifest["runtime_datasets"] = {
                "grouped": _summarize_dataframe_payload(grouped),
                "final": _summarize_dataframe_payload(df),
                "analysis_outputs": sorted(analysis_outputs),
            }
        report_path = generate_experiment_hub(
            experiment_path,
            reporting_config=reporting_config,
            run_manifest=runtime_manifest,
        )
        stage_durations["reporting"] = round(
            time.perf_counter() - stage_started,
            3,
        )
        state = record_stage_success(
            experiment_path,
            pipeline_config,
            state,
            "reporting",
            artifacts=(report_path,),
        )
        _emit_pipeline_event(
            "stage_completed",
            stage="reporting",
            duration_seconds=stage_durations["reporting"],
        )

    _emit_pipeline_event(
        "pipeline_completed",
        stages=list(selected_stages),
        duration_seconds=round(time.perf_counter() - pipeline_started, 3),
    )
    
    # if config['bar_graph']:
    #     plot_func = dynamic_import(
    #         "functions.plotting.bar_graph",            # Which .py file
    #         "plot_bar_graph")                          # Which function
    #     plot_func(grouped, df, experiment_path, wavelength_list, norm_string, config)

    # if config['line_graph']:
    #     plot_func = dynamic_import(
    #         "functions.plotting.line_graph",            # Which .py file
    #         "plot_line_graph")                          # Which function
    #     plot_func(grouped, df, experiment_path, wavelength_list, norm_string, config)
        
    # if config['MIC_graph']:
    #     plot_func = dynamic_import(
    #         "functions.plotting.MIC_graph",            # Which .py file
    #         "plot_MIC_graph")                          # Which function
    #     plot_func(grouped, df, experiment_path, wavelength_list, norm_string, config)






# Run as main program, not function
if __name__ == "__main__":
    main()
