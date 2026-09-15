#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mixed plate-reader importer for experiments that use:
  - one snapshot workbook for OD600
  - one timeseries workbook for luminescence

The two sources are selected independently from raw_data/ and parsed in
parallel. The outputs remain separate so downstream transform logic can keep
the datasets independent until plotting or any explicit late-stage mixing.
"""

# ====================================================================================================

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict

from functions.data_import.platereader_snap import extract_2_wavelengths_snap_data
from functions.data_import.platereader_timeseries import extract_2_wavelengths_timeseries_data
from functions.readouts import is_optical_density_readout


def _list_xlsx_files(folder: Path, exclude: set[Path] | None = None) -> list[Path]:
    excluded = exclude or set()
    return sorted(
        path for path in folder.glob("*.xlsx")
        if not path.name.startswith("~$") and path not in excluded
    )


def _choose_from_terminal(
    prompt: str,
    candidates: list[Path],
) -> Path:
    if not candidates:
        raise ValueError("No .xlsx files found for selection.")

    print(prompt)
    for idx, candidate in enumerate(candidates, start=1):
        print(f"  [{idx}] {candidate.name}")

    while True:
        response = input("Select a file by number: ").strip()
        if response.isdigit():
            index = int(response)
            if 1 <= index <= len(candidates):
                return candidates[index - 1]

        print(f"Enter a number between 1 and {len(candidates)}.")


def _resolve_raw_data_dir(file_path: str | Path | None) -> Path:
    if file_path:
        input_path = Path(file_path).expanduser().resolve()
    else:
        input_path = Path.cwd()

    if input_path.is_dir():
        raw_data_dir = input_path if input_path.name == "raw_data" else input_path / "raw_data"
    else:
        raw_data_dir = input_path.parent
        if raw_data_dir.name != "raw_data":
            raw_data_dir = raw_data_dir / "raw_data"

    return raw_data_dir


def _configured_source(
    config: dict[str, Any],
    key: str,
    candidates: list[Path],
) -> Path | None:
    """Resolve an optional, run-configured raw workbook filename."""

    configured = config.get(key)
    if configured in (None, ""):
        return None
    if not isinstance(configured, str):
        raise ValueError(f"{key} must be a workbook filename.")

    resolved = next((path for path in candidates if path.name == configured), None)
    if resolved is None:
        available = ", ".join(path.name for path in candidates)
        raise ValueError(
            f"Configured {key} '{configured}' is not available in raw_data. "
            f"Available files: {available}"
        )
    return resolved


def _package_source_result(
    source_kind: str,
    source_path: Path,
    parsed_result: tuple,
) -> Dict[str, Any]:
    df, wavelength_list = parsed_result

    if len(wavelength_list) != 1:
        raise ValueError(
            f"{source_kind.capitalize()} source '{source_path}' produced {len(wavelength_list)} wavelengths. "
            "This mix workflow expects exactly one wavelength per source file."
        )

    return {
        "source_kind": source_kind,
        "source_file": str(source_path),
        "df": df,
        "wavelength_list": wavelength_list,
    }


def extract_mix_data(
    file_path: str,
    config,
) -> Dict[str, Dict[str, Any]]:
    """
    Prompt for one snapshot source and one timeseries source, then parse both in
    parallel.

    The snapshot source is expected to contain the OD600 workbook with one sheet
    per timepoint. The timeseries source is expected to contain the luminescence
    workbook. The two outputs are intentionally kept separate.
    """

    raw_data_dir = _resolve_raw_data_dir(file_path)
    if not raw_data_dir.is_dir():
        raise ValueError(f"Could not find raw_data directory: {raw_data_dir}")

    raw_data_candidates = _list_xlsx_files(raw_data_dir)
    if not raw_data_candidates:
        raise ValueError(f"No .xlsx files found in raw_data directory: {raw_data_dir}")

    snap_source_path = _configured_source(
        config,
        "snap_source_file",
        raw_data_candidates,
    )
    if snap_source_path is None:
        snap_source_path = _choose_from_terminal(
            "Choose the SNAP/OD600 .xlsx file from raw_data:",
            raw_data_candidates,
        )
    time_source_candidates = _list_xlsx_files(raw_data_dir, exclude={snap_source_path})
    time_source_path = _configured_source(
        config,
        "time_source_file",
        time_source_candidates,
    )
    if time_source_path is None:
        time_source_path = _choose_from_terminal(
            "Choose the TIMESERIES/luminescence .xlsx file from raw_data:",
            time_source_candidates,
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        snap_future = executor.submit(
            extract_2_wavelengths_snap_data,
            str(snap_source_path),
            config,
        )
        time_future = executor.submit(
            extract_2_wavelengths_timeseries_data,
            str(time_source_path),
            config,
        )

        snap_result = snap_future.result()
        time_result = time_future.result()

    snap_bundle = _package_source_result("snap", snap_source_path, snap_result)
    time_bundle = _package_source_result("time", time_source_path, time_result)

    snap_wavelength = snap_bundle["wavelength_list"][0]
    if not is_optical_density_readout(snap_wavelength):
        raise ValueError(
            "The snap source resolved to "
            f"'{snap_wavelength}', not OD600 or OD700. Configure the OD workbook "
            "as snap_source_file."
        )

    if snap_bundle["wavelength_list"] == time_bundle["wavelength_list"]:
        raise ValueError(
            "The snap and timeseries sources resolved to the same wavelength name. "
            "Please verify that the correct source files were selected."
        )

    print(
        f"Prepared mixed import bundle from '{snap_source_path.name}' (snap) "
        f"and '{time_source_path.name}' (timeseries)."
    )

    return {
        "snap": snap_bundle,
        "time": time_bundle,
    }
