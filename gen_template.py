#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec 11 16:26:50 2025

@author: andres

Main script for generating plate_setup.xlsx and template.xlsx using GUI.


"gen_template.py

GUI tool (PySide6) to define plate layouts and generate:
  - template.xlsx
  - plate_setup.xlsx
  - master_config.yaml (copied from master_config_REF.yaml)
  - raw_data/ (empty)
  - gen_template_info.yaml (for reloading later)

Canonical data model is a pandas DataFrame (layout_df) with one row per (plate, well).
Both Excel files are generated from this single source of truth."


"""

# ====================================================================================================

import os
import sys
import shutil
import argparse
from pathlib import Path

import pandas as pd
import yaml
from openpyxl import load_workbook
from openpyxl.styles import PatternFill

from itertools import combinations

from functions.data_import.plate_mapping import write_plate_map

from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QSpinBox,
    QCheckBox,
    QFormLayout,
    QMessageBox,
    QFileDialog,
    QHeaderView,
)

from functions.experiment_records.research_records import ensure_research_record


# ---------------------------------------------------------------------------
# Paths & constants
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent                # .../Experiments
EXPERIMENTS_ROOT = BASE_DIR / "experiment_data"           # .../Experiments/experiment_data
FUNCTIONS_DIR = BASE_DIR / "functions"                    # .../functions
GEN_TEMPLATE_REF_DIR = FUNCTIONS_DIR / "gen_template"     # .../functions/gen_template

TEMPLATE_REF_PATH = GEN_TEMPLATE_REF_DIR / "template_REF.xlsx"
PLATE_SETUP_REF_PATH = GEN_TEMPLATE_REF_DIR / "plate_setup_REF.xlsx"
MASTER_CONFIG_REF_PATH = GEN_TEMPLATE_REF_DIR / "master_config_REF.yaml"

GEN_TEMPLATE_INFO_NAME = "gen_template_info.yaml"

# plate_format -> (row_letters, n_columns)
PLATE_GEOMETRIES = {
    6:   (["A", "B"], 3),
    12:  (["A", "B", "C"], 4),
    24:  (["A", "B", "C", "D"], 6),
    48:  (["A", "B", "C", "D", "E", "F"], 8),
    96:  (["A", "B", "C", "D", "E", "F", "G", "H"], 12),
}

# Order and names must match template_REF.xlsx header row
TEMPLATE_COLUMNS = [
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
]

# Options for dropdown fields
CONTROL_OPTIONS = [
    "",             # empty / None
    "negative",
    "positive",
    "experimental",
    "blank",
]

_SELECTION_BASE = ["cm", "kan", "amp", "spec"]

def build_selection_options():
    """
    Build selection dropdown options:
      - "" (empty)
      - "none"
      - all 1-, 2-, 3-combinations of cm/kan/amp/spec (e.g. 'cm', 'cm/amp', 'cm/kan/amp')
    """
    opts = [""]
    opts.append("none")  # single 'none' option

    # Add combinations of cm/kan/amp/spec with length 1, 2, 3
    for r in (1, 2, 3):
        for combo in combinations(_SELECTION_BASE, r):
            opts.append("/".join(combo))

    return opts

# Base selection colors (single antibiotics)
BASE_SELECTION_COLORS = {
    "cm":   "#99ccff",  # light blue
    "kan":  "#fade57",  # yellow
    "amp":  "#fa5570",  # pink/red
    "spec": "#99fb86",  # green
    "none": "#ffffff",  # white (if you want to explicitly color blanks)
}


def _hex_to_rgb(hex_color: str):
    """Convert '#RRGGBB' or 'RRGGBB' to (R, G, B)."""
    hex_color = hex_color.lstrip("#")
    if len(hex_color) != 6:
        raise ValueError(f"Invalid hex color: {hex_color}")
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return r, g, b


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    """Convert (R, G, B) to '#RRGGBB'."""
    return f"#{r:02x}{g:02x}{b:02x}"


def _blend_hex_colors(hex_colors):
    """
    Blend a list of '#RRGGBB' colors by averaging channels.
    Returns '#RRGGBB'.
    """
    if not hex_colors:
        return None
    rgbs = [_hex_to_rgb(c) for c in hex_colors]
    n = len(rgbs)
    avg_r = int(round(sum(c[0] for c in rgbs) / n))
    avg_g = int(round(sum(c[1] for c in rgbs) / n))
    avg_b = int(round(sum(c[2] for c in rgbs) / n))
    return _rgb_to_hex(avg_r, avg_g, avg_b)


def _hex_to_argb(hex_color: str) -> str:
    """
    Convert '#RRGGBB' or 'RRGGBB' to 'AARRGGBB' for openpyxl (alpha=FF).
    """
    hex_color = hex_color.lstrip("#")
    if len(hex_color) != 6:
        raise ValueError(f"Invalid hex color: {hex_color}")
    return "FF" + hex_color.upper()


SELECTION_OPTIONS = build_selection_options()


def get_selection_color(selection: str | None) -> str | None:
    """
    Map a selection string (e.g. 'cm', 'cm/amp', 'none') to a hex color '#RRGGBB'.
    Uses BASE_SELECTION_COLORS for singles and averages RGB for combos.
    Returns None if no color should be applied.
    """
    if selection is None:
        return None

    selection = selection.strip().lower()
    if not selection:
        # empty string => no color
        return None

    if selection == "none":
        # You can either return white or None; here we explicitly color blanks white
        return BASE_SELECTION_COLORS.get("none", "#ffffff")

    # Split combos like "cm/amp/spec"
    parts = [p.strip() for p in selection.split("/") if p.strip()]

    # Find base colors for each part (ignore unknown tokens)
    base_colors = []
    for p in parts:
        if p in BASE_SELECTION_COLORS:
            base_colors.append(BASE_SELECTION_COLORS[p])

    if not base_colors:
        # No known antibiotic in this selection string
        return None

    if len(base_colors) == 1:
        return base_colors[0]

    # Blend multiple base colors
    return _blend_hex_colors(base_colors)

REFERENCE_OPTIONS = [
    "",      # empty / None
    "fold",
    "ref",
]


def _well_to_grid_indices(plate_format: int, well: str) -> tuple[int, int]:
    """Convert a well ID like A1 into zero-based row/column indices."""
    rows, n_cols = PLATE_GEOMETRIES[plate_format]
    well = str(well).strip().upper()
    row_letter = "".join(ch for ch in well if ch.isalpha())
    col_text = "".join(ch for ch in well if ch.isdigit())
    if row_letter not in rows or not col_text:
        raise ValueError(f"Invalid well ID for {plate_format}-well plate: {well}")
    col_idx = int(col_text) - 1
    if col_idx < 0 or col_idx >= n_cols:
        raise ValueError(f"Invalid well ID for {plate_format}-well plate: {well}")
    return rows.index(row_letter), col_idx


def _grid_indices_to_well(plate_format: int, row_idx: int, col_idx: int) -> str:
    """Convert zero-based row/column indices into a well ID like A1."""
    rows, n_cols = PLATE_GEOMETRIES[plate_format]
    if row_idx < 0 or row_idx >= len(rows) or col_idx < 0 or col_idx >= n_cols:
        raise ValueError("Grid indices are outside the plate bounds.")
    return f"{rows[row_idx]}{col_idx + 1}"


def _row_values_for_well(layout_df: pd.DataFrame, plate: int, well: str) -> dict:
    """Return template-column values for one well from layout_df."""
    mask = (layout_df["plate"] == plate) & (layout_df["well"] == well)
    rows = layout_df[mask]
    if rows.empty:
        return {col: None for col in TEMPLATE_COLUMNS}
    row = rows.iloc[0]
    return {col: row.get(col, None) for col in TEMPLATE_COLUMNS}


def build_well_clipboard(layout_df: pd.DataFrame, plate_format: int, wells: list[tuple[int, str]]) -> dict | None:
    """Build an internal clipboard from one or more selected wells."""
    if layout_df is None or layout_df.empty or not wells:
        return None

    if len(wells) == 1:
        plate, well = wells[0]
        return {
            "mode": "single",
            "source_plate": plate,
            "source_well": well,
            "values": _row_values_for_well(layout_df, plate, well),
        }

    indexed_wells = []
    for plate, well in wells:
        row_idx, col_idx = _well_to_grid_indices(plate_format, well)
        indexed_wells.append((plate, well, row_idx, col_idx))

    source_plate = indexed_wells[0][0]
    if any(plate != source_plate for plate, _, _, _ in indexed_wells):
        raise ValueError("Block copy only supports wells from one plate at a time.")

    min_row = min(row_idx for _, _, row_idx, _ in indexed_wells)
    min_col = min(col_idx for _, _, _, col_idx in indexed_wells)
    cells = []
    for plate, well, row_idx, col_idx in sorted(indexed_wells, key=lambda item: (item[2], item[3])):
        cells.append(
            {
                "row_offset": row_idx - min_row,
                "col_offset": col_idx - min_col,
                "source_well": well,
                "values": _row_values_for_well(layout_df, plate, well),
            }
        )

    return {
        "mode": "block",
        "source_plate": source_plate,
        "source_anchor": _grid_indices_to_well(plate_format, min_row, min_col),
        "cells": cells,
    }


def resolve_block_paste_values(
    plate_format: int,
    destination_plate: int,
    destination_anchor_well: str,
    clipboard: dict,
) -> dict[tuple[int, str], dict]:
    """Map a block clipboard onto destination wells using one selected anchor well."""
    if clipboard.get("mode") != "block":
        raise ValueError("Clipboard is not a block clipboard.")

    anchor_row, anchor_col = _well_to_grid_indices(plate_format, destination_anchor_well)
    paste_values = {}
    for cell in clipboard.get("cells", []):
        target_row = anchor_row + int(cell.get("row_offset", 0))
        target_col = anchor_col + int(cell.get("col_offset", 0))
        target_well = _grid_indices_to_well(plate_format, target_row, target_col)
        paste_values[(destination_plate, target_well)] = dict(cell.get("values", {}))
    return paste_values


_LAYOUT_ALIAS_PAIRS = (
    ("parameter_1", "inducer_1"),
    ("parameter_2", "inducer_2"),
)


def _normalize_layout_alias_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Canonicalize saved layout columns to parameter_* naming in memory."""
    normalized = df.copy()
    for primary_col, legacy_col in _LAYOUT_ALIAS_PAIRS:
        for suffix in ("", "_units"):
            primary_name = f"{primary_col}{suffix}"
            legacy_name = f"{legacy_col}{suffix}"
            if primary_name not in normalized.columns and legacy_name in normalized.columns:
                normalized[primary_name] = normalized[legacy_name]

        primary_value_name = f"{primary_col}_value"
        for legacy_value_name in (
            f"{legacy_col}_value",
            f"{legacy_col}_concentration",
            f"{primary_col}_concentration",
        ):
            if primary_value_name not in normalized.columns and legacy_value_name in normalized.columns:
                normalized[primary_value_name] = normalized[legacy_value_name]
                break

    drop_columns = []
    for _, legacy_col in _LAYOUT_ALIAS_PAIRS:
        drop_columns.extend(
            [
                legacy_col,
                f"{legacy_col}_value",
                f"{legacy_col}_units",
                f"{legacy_col}_concentration",
            ]
        )
    drop_columns.extend(["parameter_1_concentration", "parameter_2_concentration"])
    normalized = normalized.drop(columns=[col for col in drop_columns if col in normalized.columns], errors="ignore")
    return normalized


# ---------------------------------------------------------------------------
# Experiment model (data + serialization)
# ---------------------------------------------------------------------------

class ExperimentModel:
    """
    Holds metadata and the canonical plate layout DataFrame.

    layout_df columns:
      - plate (int)
      - well (str, e.g. "A1")
      - row (str)
      - col (int)
      - TEMPLATE_COLUMNS...
    """

    def __init__(self):
        self.metadata = {
            "experiment_name": "",
            "plate_format": 96,
            "num_plates": 1,
            # per-plate types: {plate_index: "Exposure"/"Readout", ...}
            "plate_types": {},
        }
        self.layout_df: pd.DataFrame | None = None

    # --- layout creation ---------------------------------------------------

    def init_new_layout(self, plate_format: int, num_plates: int):
        """Create a fresh layout_df with given plate geometry."""
        rows, n_cols = PLATE_GEOMETRIES[plate_format]
        records = []
        for plate in range(1, num_plates + 1):
            for row_letter in rows:
                for col in range(1, n_cols + 1):
                    rec = {
                        "plate": plate,
                        "well": f"{row_letter}{col}",
                        "row": row_letter,
                        "col": col,
                    }
                    # initialize template columns
                    for col_name in TEMPLATE_COLUMNS:
                        rec[col_name] = None
                    records.append(rec)

        self.layout_df = pd.DataFrame(records)

    # --- update helper -----------------------------------------------------

    def set_values_for_wells(self, wells, values_dict):
        """
        wells: list of (plate, well_str)
        values_dict: {column_name -> value} (subset of TEMPLATE_COLUMNS)
        """
        if self.layout_df is None:
            return
        values_dict = dict(values_dict)
        for primary_col, legacy_col in _LAYOUT_ALIAS_PAIRS:
            for suffix in ("", "_units"):
                primary_name = f"{primary_col}{suffix}"
                legacy_name = f"{legacy_col}{suffix}"
                if legacy_name in values_dict and primary_name not in values_dict:
                    values_dict[primary_name] = values_dict[legacy_name]
                    values_dict.pop(legacy_name, None)
            primary_value_name = f"{primary_col}_value"
            for legacy_value_name in (
                f"{legacy_col}_value",
                f"{legacy_col}_concentration",
                f"{primary_col}_concentration",
            ):
                if legacy_value_name in values_dict and primary_value_name not in values_dict:
                    values_dict[primary_value_name] = values_dict[legacy_value_name]
                values_dict.pop(legacy_value_name, None)
        for plate, well in wells:
            mask = (self.layout_df["plate"] == plate) & (self.layout_df["well"] == well)
            for col_name, value in values_dict.items():
                if col_name in self.layout_df.columns:
                    self.layout_df.loc[mask, col_name] = value

    # --- serialization -----------------------------------------------------

    def to_dict(self):
        """Convert to a plain dict for YAML serialization."""
        if self.layout_df is None:
            records = []
            cols = []
        else:
            normalized_layout = _normalize_layout_alias_columns(self.layout_df)
            records = normalized_layout.to_dict(orient="records")
            cols = list(normalized_layout.columns)

        return {
            "metadata": self.metadata,
            "layout_columns": cols,
            "layout_records": records,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ExperimentModel":
        model = cls()
        model.metadata = data.get("metadata", model.metadata)
    
        cols = data.get("layout_columns", [])
        records = data.get("layout_records", [])
        if records and cols:
            df = pd.DataFrame(records)
            df = _normalize_layout_alias_columns(df)
            canonical_cols = []
            for col in cols:
                mapped = col
                if col == "inducer_1":
                    mapped = "parameter_1"
                elif col == "inducer_2":
                    mapped = "parameter_2"
                elif col == "inducer_1_value" or col == "inducer_1_concentration":
                    mapped = "parameter_1_value"
                elif col == "inducer_2_value" or col == "inducer_2_concentration":
                    mapped = "parameter_2_value"
                elif col == "inducer_1_units":
                    mapped = "parameter_1_units"
                elif col == "inducer_2_units":
                    mapped = "parameter_2_units"
                if mapped not in canonical_cols:
                    canonical_cols.append(mapped)
            df = df[[col for col in canonical_cols if col in df.columns]]
            model.layout_df = df
        else:
            model.layout_df = None
    
        # Backwards compatibility: if old 'plate_type' exists but 'plate_types' does not,
        # create per-plate mapping using the single type.
        meta = model.metadata
        if "plate_types" not in meta:
            default_type = meta.get("plate_type", "Exposure")
            plate_types = {}
            if model.layout_df is not None and "plate" in model.layout_df.columns:
                plates = sorted(model.layout_df["plate"].unique())
                for p in plates:
                    plate_types[int(p)] = default_type
            else:
                plate_types = {1: default_type}
            meta["plate_types"] = plate_types
    
        return model

    # --- updating plates ---------------------------------------------------
    
    def add_plate(self, plate_type: str = "Exposure"):
        """
        Add one new plate at the end (non-destructive).
        Appends rows to layout_df and updates metadata.
        """
        plate_format = self.metadata.get("plate_format", 96)
        rows, n_cols = PLATE_GEOMETRIES[plate_format]
    
        if self.layout_df is None:
            # If no layout yet, initialize with 1 plate
            self.metadata["num_plates"] = 1
            self.metadata.setdefault("plate_types", {1: plate_type})
            self.init_new_layout(plate_format, 1)
            return
    
        num_plates = int(self.metadata.get("num_plates", 1))
        new_plate = num_plates + 1
    
        records = []
        for row_letter in rows:
            for col in range(1, n_cols + 1):
                rec = {
                    "plate": new_plate,
                    "well": f"{row_letter}{col}",
                    "row": row_letter,
                    "col": col,
                }
                for col_name in TEMPLATE_COLUMNS:
                    rec[col_name] = None
                records.append(rec)
    
        self.layout_df = pd.concat([self.layout_df, pd.DataFrame(records)], ignore_index=True)
    
        self.metadata["num_plates"] = new_plate
        self.metadata.setdefault("plate_types", {})
        self.metadata["plate_types"][new_plate] = plate_type
    
    
    def remove_plate(self, plate_to_remove: int):
        """
        Remove a plate (non-destructive to other plates).
        Removes that plate's rows, then reindexes plates above it down by 1
        so plates remain contiguous 1..num_plates.
        """
        if self.layout_df is None or self.layout_df.empty:
            return
    
        num_plates = int(self.metadata.get("num_plates", 1))
        if num_plates <= 1:
            # Keep at least one plate
            return
    
        plate_to_remove = int(plate_to_remove)
        if plate_to_remove < 1 or plate_to_remove > num_plates:
            return
    
        df = self.layout_df
    
        # Drop the removed plate
        df = df[df["plate"] != plate_to_remove].copy()
    
        # Reindex plates above removed one down by 1
        df.loc[df["plate"] > plate_to_remove, "plate"] = df.loc[df["plate"] > plate_to_remove, "plate"] - 1
        self.layout_df = df.reset_index(drop=True)
    
        # Update metadata
        self.metadata["num_plates"] = num_plates - 1
    
        plate_types = self.metadata.get("plate_types", {})
        # Remove the plate entry and shift higher keys down by 1
        new_plate_types = {}
        for p, t in plate_types.items():
            p = int(p)
            if p == plate_to_remove:
                continue
            if p > plate_to_remove:
                new_plate_types[p - 1] = t
            else:
                new_plate_types[p] = t
        self.metadata["plate_types"] = new_plate_types


# ---------------------------------------------------------------------------
# Filesystem helpers
# ---------------------------------------------------------------------------

def ensure_base_dirs():
    EXPERIMENTS_ROOT.mkdir(parents=True, exist_ok=True)


def create_experiment_folder(experiment_name: str) -> Path:
    ensure_base_dirs()
    exp_path = EXPERIMENTS_ROOT / experiment_name
    (exp_path / "raw_data").mkdir(parents=True, exist_ok=True)
    return exp_path


def copy_reference_files(exp_path: Path):
    """Copy template_REF, plate_setup_REF, and master_config_REF into exp_path."""
    if not TEMPLATE_REF_PATH.exists():
        raise FileNotFoundError(f"Missing {TEMPLATE_REF_PATH}")
    if not PLATE_SETUP_REF_PATH.exists():
        raise FileNotFoundError(f"Missing {PLATE_SETUP_REF_PATH}")
    if not MASTER_CONFIG_REF_PATH.exists():
        raise FileNotFoundError(f"Missing {MASTER_CONFIG_REF_PATH}")

    shutil.copyfile(TEMPLATE_REF_PATH, exp_path / "template.xlsx")
    shutil.copyfile(PLATE_SETUP_REF_PATH, exp_path / "plate_setup.xlsx")
    shutil.copyfile(MASTER_CONFIG_REF_PATH, exp_path / "master_config.yaml")


def save_experiment_spec(exp_path: Path, model: ExperimentModel):
    info_path = exp_path / GEN_TEMPLATE_INFO_NAME
    data = model.to_dict()
    with info_path.open("w") as f:
        yaml.dump(data, f, sort_keys=False)


def load_experiment_spec(info_path: Path) -> ExperimentModel:
    with info_path.open("r") as f:
        data = yaml.safe_load(f)
    return ExperimentModel.from_dict(data)


def build_blank_model_from_metadata(model: ExperimentModel) -> ExperimentModel:
    """
    If a seed file only carries metadata, build a blank layout so the GUI can open
    with the experiment name prefilled and a usable plate grid.
    """
    if model.layout_df is not None and not model.layout_df.empty:
        return model

    plate_format = int(model.metadata.get("plate_format", 96))
    num_plates = int(model.metadata.get("num_plates", 1))
    model.init_new_layout(plate_format, num_plates)

    plate_types = model.metadata.get("plate_types") or {}
    if not plate_types:
        default_type = "Readout"
        model.metadata["plate_types"] = {plate: default_type for plate in range(1, num_plates + 1)}

    return model

def _is_blank(v) -> bool:
    """True if v is None/NaN/empty-string."""
    if v is None:
        return True
    try:
        if pd.isna(v):
            return True
    except Exception:
        pass
    if isinstance(v, str) and not v.strip():
        return True
    return False


def _template_parameter_defaults(col_name: str, value):
    """
    Only used for template.xlsx writing:
      - parameter_n -> '[parameter]'
      - parameter_n_value -> '0'
      - parameter_n_units -> '[unit]'
    """
    if not _is_blank(value):
        return value

    if col_name in ("parameter_1", "parameter_2"):
        return "[parameter]"
    if col_name in ("parameter_1_value", "parameter_2_value"):
        return "0"
    if col_name in ("parameter_1_units", "parameter_2_units"):
        return "[unit]"

    return value

# ---------------------------------------------------------------------------
# Excel writers
# ---------------------------------------------------------------------------

def write_template_from_layout(exp_path: Path, model: ExperimentModel):
    """
    Populate template.xlsx based on model.layout_df.

    For each plate (1..num_plates), write its wells into a sheet named
    'Sheet1', 'Sheet2', etc.

    If additional sheets do not exist yet (e.g. the REF file only has Sheet1),
    they are created by copying Sheet1, preserving formatting.
    """
    template_path = exp_path / "template.xlsx"
    if not template_path.exists():
        raise FileNotFoundError(f"{template_path} not found")

    if model.layout_df is None or model.layout_df.empty:
        return

    wb = load_workbook(template_path)
    num_plates = model.metadata.get("num_plates", 1)

    # We assume the reference file has at least "Sheet1"
    base_sheet_name = "Sheet1"
    if base_sheet_name not in wb.sheetnames:
        raise KeyError(f"Expected a sheet named '{base_sheet_name}' in {template_path}")

    base_ws = wb[base_sheet_name]

    # Ensure we have one sheet per plate: Sheet1, Sheet2, ..., SheetN
    # If missing, create by copying Sheet1 (preserves formatting & structure)
    for plate in range(2, num_plates + 1):
        sheet_name = f"Sheet{plate}"
        if sheet_name not in wb.sheetnames:
            new_ws = wb.copy_worksheet(base_ws)
            new_ws.title = sheet_name

    # Now write each plate's layout into its corresponding sheet
    for plate in range(1, num_plates + 1):
        sheet_name = f"Sheet{plate}"
        if sheet_name not in wb.sheetnames:
            # Shouldn't happen due to the above, but be safe
            continue

        ws = wb[sheet_name]

        # Subset layout_df for this plate
        df_plate = model.layout_df[model.layout_df["plate"] == plate]

        # Map well -> row data for quick lookup
        well_to_row = {row["well"]: row for _, row in df_plate.iterrows()}

        # Header row is row 1; data starts at row 2
        # Col1: position; next columns follow TEMPLATE_COLUMNS order
        for r in range(2, ws.max_row + 1):
            pos = ws.cell(row=r, column=1).value  # "position" column (e.g. "A1")
            if pos is None:
                continue

            if pos not in well_to_row:
                # Leave row unchanged if this well isn't in the layout_df
                continue

            row_data = well_to_row[pos]
            # Write columns in order
            for i, col_name in enumerate(TEMPLATE_COLUMNS, start=2):
                val = row_data.get(col_name, None)
            
                # Only modify parameter fields when writing template.xlsx
                if col_name.startswith("parameter_"):
                    val = _template_parameter_defaults(col_name, val)
            
                ws.cell(row=r, column=i).value = val


    plate_types = model.metadata.get("plate_types", {})
    write_plate_map(wb, (plate_types.get(plate, "Readout") for plate in range(1, num_plates + 1)))
    wb.save(template_path)
    wb.close()



def build_plate_setup_cell_text(row_data: pd.Series) -> str:
    """
    Build the text shown in plate_setup 'Use' sheet for a given well.

    You can customize this formatting pattern to match your preferred visual style.
    """
    lines = []

    condition = row_data.get("condition")
    if pd.notna(condition) and condition:
        lines.append(str(condition))

    # Example: show reporter/selection
    reporter = row_data.get("reporter")
    selection = row_data.get("selection")
    rs_parts = []
    if pd.notna(reporter) and reporter:
        rs_parts.append(str(reporter))
    if pd.notna(selection) and selection:
        rs_parts.append(str(selection))
    if rs_parts:
        lines.append(", ".join(rs_parts))

    # Parameters
    ind1 = row_data.get("parameter_1")
    conc1 = row_data.get("parameter_1_value")
    unit1 = row_data.get("parameter_1_units")
    
    if pd.notna(ind1) and ind1:
        if (pd.notna(conc1) and conc1 not in ("", None)) or (pd.notna(unit1) and unit1 not in ("", None)):
            # Build "10 µM" or "10" or "µM" depending on what's available
            parts = []
            if pd.notna(conc1) and conc1 not in ("", None):
                parts.append(str(conc1))
            if pd.notna(unit1) and unit1 not in ("", None):
                parts.append(str(unit1))
            conc_unit = " ".join(parts)
            lines.append(f"{ind1} ({conc_unit})")
        else:
            lines.append(str(ind1))
    
    ind2 = row_data.get("parameter_2")
    conc2 = row_data.get("parameter_2_value")
    unit2 = row_data.get("parameter_2_units")
    
    if pd.notna(ind2) and ind2:
        if (pd.notna(conc2) and conc2 not in ("", None)) or (pd.notna(unit2) and unit2 not in ("", None)):
            parts = []
            if pd.notna(conc2) and conc2 not in ("", None):
                parts.append(str(conc2))
            if pd.notna(unit2) and unit2 not in ("", None):
                parts.append(str(unit2))
            conc_unit = " ".join(parts)
            lines.append(f"{ind2} ({conc_unit})")
        else:
            lines.append(str(ind2))
            
    # You can add control/reference info if desired
    control = row_data.get("control")
    if pd.notna(control) and control:
        lines.append(str(control))

    return "\n".join(lines) if lines else None


def write_plate_setup_from_layout(exp_path: Path, model: ExperimentModel):
    """
    Populate plate_setup.xlsx based on model.layout_df.

    For each plate (1..num_plates), create a new sheet based on the 'Use'
    sheet in plate_setup.xlsx and fill it with that plate's layout.

    Sheet names are like 'Exposure #1', 'Exposure #2', 'Readout #1', etc.,
    with numbering per plate type.
    """
    setup_path = exp_path / "plate_setup.xlsx"
    if not setup_path.exists():
        raise FileNotFoundError(f"{setup_path} not found")

    if model.layout_df is None or model.layout_df.empty:
        return

    wb = load_workbook(setup_path)

    base_sheet_name = "Use"
    if base_sheet_name not in wb.sheetnames:
        wb.save(setup_path)
        return

    base_ws = wb[base_sheet_name]

    plate_format = model.metadata.get("plate_format", 96)
    rows, n_cols = PLATE_GEOMETRIES[plate_format]

    num_plates = model.metadata.get("num_plates", 1)
    plate_types = model.metadata.get("plate_types", {})

    # Track how many of each type we've created to number them (#1, #2, ...)
    type_counters: dict[str, int] = {}

    created_sheets = []

    for plate in range(1, num_plates + 1):
        plate_type = plate_types.get(plate, "Exposure")

        # Increment counter for this type
        type_counters.setdefault(plate_type, 0)
        type_counters[plate_type] += 1
        plate_index_for_type = type_counters[plate_type]

        sheet_name = f"{plate_type} #{plate_index_for_type}"

        # Create a new sheet by copying the 'Use' sheet so formatting is preserved
        new_ws = wb.copy_worksheet(base_ws)
        new_ws.title = sheet_name
        created_sheets.append(new_ws)

        # Set plate type label in top-left (adjust cell if your template differs)
        # e.g., "Exposure Plate #1", "Readout Plate #1"
        new_ws.cell(row=1, column=2).value = f"{plate_type} Plate #{plate_index_for_type}"

        # Subset layout_df to this plate
        df_plate = model.layout_df[model.layout_df["plate"] == plate].copy()
        if df_plate.empty:
            continue

        df_plate = df_plate.set_index("well")

        # Build mapping from row letter to Excel row index in this sheet
        row_index_for_letter = {}
        for r in range(1, new_ws.max_row + 1):
            val = new_ws.cell(row=r, column=1).value
            if isinstance(val, str):
                letter = val.strip().upper()
                if letter in rows:
                    row_index_for_letter[letter] = r

        # Fill each well cell with text based on this plate's layout
        for row_letter in rows:
            if row_letter not in row_index_for_letter:
                continue
            r_index = row_index_for_letter[row_letter]
        
            for col in range(1, n_cols + 1):
                c_index = col + 1  # column 1 is row label ('A','B',...)
                well_id = f"{row_letter}{col}"
        
                cell = new_ws.cell(row=r_index, column=c_index)
        
                if well_id in df_plate.index:
                    row_data = df_plate.loc[well_id]
                    text = build_plate_setup_cell_text(row_data)
                    selection_value = row_data.get("selection", None)
                else:
                    text = None
                    selection_value = None
        
                # Set the text
                cell.value = text
        
                # Set the fill color based on selection
                color_hex = get_selection_color(selection_value)
                if color_hex is not None:
                    argb = _hex_to_argb(color_hex)
                    cell.fill = PatternFill(fill_type="solid",
                                            start_color=argb,
                                            end_color=argb)
                else:
                    # Optionally: leave the existing fill from the template
                    # or explicitly clear it; for now we leave it unchanged
                    pass


    # Optionally remove the original 'Use' sheet to avoid confusion
    # (only if we actually created at least one new sheet)
    if created_sheets:
        wb.remove(base_ws)

    wb.save(setup_path)



# ---------------------------------------------------------------------------
# GUI widgets
# ---------------------------------------------------------------------------

class PlateViewWidget(QWidget):
    """
    Left side: shows a tab per plate, each with a grid representing wells.
    """

    def __init__(self, model: ExperimentModel, parent=None):
        super().__init__(parent)
        self.model = model
        self.current_plate_format = 96

        layout = QVBoxLayout(self)
        self.tabs = QTabWidget(self)
        layout.addWidget(self.tabs)

    def build_tabs(self):
        """Build QTableWidgets for each plate based on model.layout_df."""
        self.tabs.clear()

        if self.model.layout_df is None or self.model.layout_df.empty:
            return

        plate_format = self.model.metadata.get("plate_format", 96)
        rows, n_cols = PLATE_GEOMETRIES[plate_format]
        num_plates = self.model.metadata.get("num_plates", 1)

        for plate in range(1, num_plates + 1):
            table = QTableWidget(self)
            table.setRowCount(len(rows))
            table.setColumnCount(n_cols)
            table.setSelectionMode(QTableWidget.ExtendedSelection)
            table.setSelectionBehavior(QTableWidget.SelectItems)
        
            # --- Make the whole plate visible horizontally & wrap text ---
            table.setWordWrap(True)
            table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
            # Columns: stretch evenly to fill available width
            h_header = table.horizontalHeader()
            h_header.setSectionResizeMode(QHeaderView.Stretch)
        
            # Rows: resize based on content
            v_header = table.verticalHeader()
            v_header.setSectionResizeMode(QHeaderView.ResizeToContents)
        
            # headers
            table.setVerticalHeaderLabels(rows)
            table.setHorizontalHeaderLabels([str(c) for c in range(1, n_cols + 1)])
        
            # cells labelled with well ID (A1, A2, ...)
            for r_idx, row_letter in enumerate(rows):
                for c_idx in range(n_cols):
                    well_id = f"{row_letter}{c_idx + 1}"
                    item = QTableWidgetItem(well_id)
                    item.setTextAlignment(Qt.AlignCenter)
                    table.setItem(r_idx, c_idx, item)
        
            # After initial content, size rows
            table.resizeRowsToContents()
        
            self.tabs.addTab(table, f"Plate {plate}")
        
        # After creating all tables, update cell texts based on layout_df
        self.refresh_cells()


    def refresh_cells(self):
        """
        Update the text in each well cell based on the current layout_df,
        using the same formatting as plate_setup.xlsx (via build_plate_setup_cell_text).

        If no info is set for a well, show the well ID (e.g. 'A1').
        """
        if self.model.layout_df is None or self.model.layout_df.empty:
            return

        plate_format = self.model.metadata.get("plate_format", 96)
        rows, n_cols = PLATE_GEOMETRIES[plate_format]
        num_plates = self.model.metadata.get("num_plates", 1)

        df = self.model.layout_df

        for plate in range(1, num_plates + 1):
            tab_index = plate - 1
            if tab_index >= self.tabs.count():
                break

            table = self.tabs.widget(tab_index)
            if table is None:
                continue

            df_plate = df[df["plate"] == plate]
            if df_plate.empty:
                # No info yet for this plate; just ensure cells show well IDs
                for r_idx, row_letter in enumerate(rows):
                    for c_idx in range(n_cols):
                        well_id = f"{row_letter}{c_idx + 1}"
                        item = table.item(r_idx, c_idx)
                        if item is None:
                            item = QTableWidgetItem()
                            table.setItem(r_idx, c_idx, item)
                        if not item.text():
                            item.setText(well_id)
                            
                # after filling the plate's cells
                table.resizeRowsToContents()
                            
                continue

            df_plate = df_plate.set_index("well")

            for r_idx, row_letter in enumerate(rows):
                for c_idx in range(n_cols):
                    well_id = f"{row_letter}{c_idx + 1}"
                    item = table.item(r_idx, c_idx)
                    if item is None:
                        item = QTableWidgetItem()
                        table.setItem(r_idx, c_idx, item)

                    if well_id in df_plate.index:
                        row_data = df_plate.loc[well_id]
                        text = build_plate_setup_cell_text(row_data)
                    else:
                        text = None

                    # If there's formatted text, show it; otherwise show well ID
                    if text:
                        item.setText(str(text))
                    else:
                        item.setText(well_id)

                    item.setTextAlignment(Qt.AlignCenter)
                    # Optional: tooltip with well ID + text
                    tooltip = well_id
                    if text:
                        tooltip += f"\n\n{text}"
                    item.setToolTip(tooltip)

    def get_selected_wells(self):
        """
        Return list of (plate, well_id) for currently selected cells.
        """
        result = []
        current_widget = self.tabs.currentWidget()
        if current_widget is None:
            return result

        plate = self.tabs.currentIndex() + 1

        plate_format = self.model.metadata.get("plate_format", 96)
        rows, n_cols = PLATE_GEOMETRIES[plate_format]

        for idx in current_widget.selectedIndexes():
            row_letter = rows[idx.row()]
            col_number = idx.column() + 1
            well_id = f"{row_letter}{col_number}"
            result.append((plate, well_id))

        # unique while preserving order
        seen = set()
        unique = []
        for p, w in result:
            key = (p, w)
            if key not in seen:
                seen.add(key)
                unique.append(key)
        return unique


class WellEditorWidget(QWidget):
    """
    Right side: form to edit fields for selected wells.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)

        # Label showing which wells are selected
        self.selected_label = QLabel("Selected wells: (none)")
        self.selected_label.setVisible(False)
        layout.addWidget(self.selected_label)

        # Form layout for input fields
        form = QFormLayout()
        layout.addLayout(form)
        form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form.setFormAlignment(Qt.AlignTop)
        form.setVerticalSpacing(14)
        form.setHorizontalSpacing(18)


        def _row_with_checkbox(label: str, widget: QWidget):
            cb = QCheckBox()
        
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(8)
            row.setAlignment(Qt.AlignVCenter)
        
            row.addWidget(cb, 0, Qt.AlignVCenter)
            row.addWidget(widget, 1)
        
            container = QWidget()
            container.setLayout(row)
            container.setContentsMargins(0, 0, 0, 0)
        
            form.addRow(label, container)
            return cb


        # --- Define widgets ---

        self.apply_checks = {}  # column_name -> QCheckBox

        # Text fields
        self.condition_edit = QLineEdit()
        self.reporter_edit = QLineEdit()

        # Selection dropdown
        self.selection_combo = QComboBox()
        self.selection_combo.addItems(SELECTION_OPTIONS)

        # Parameter 1 fields
        self.ind1_edit = QLineEdit()
        self.ind1_conc_edit = QLineEdit()
        self.ind1_units_edit = QLineEdit()
        self.ind1_conc_edit.setPlaceholderText("Value")
        self.ind1_units_edit.setPlaceholderText("Units (e.g. µM)")

        # Parameter 2 fields
        self.ind2_edit = QLineEdit()
        self.ind2_conc_edit = QLineEdit()
        self.ind2_units_edit = QLineEdit()
        self.ind2_conc_edit.setPlaceholderText("Value")
        self.ind2_units_edit.setPlaceholderText("Units (e.g. µM)")

        # Replicate
        self.replicate_spin = QSpinBox()
        self.replicate_spin.setMinimum(1)

        # Control dropdown
        self.control_combo = QComboBox()
        self.control_combo.addItems(CONTROL_OPTIONS)

        # Reference dropdown
        self.reference_combo = QComboBox()
        self.reference_combo.addItems(REFERENCE_OPTIONS)

        # --- Add fields to the form (vertically stacked) ---
        
        self.apply_checks["condition"] = _row_with_checkbox("Condition", self.condition_edit)
        self.apply_checks["reporter"] = _row_with_checkbox("Reporter", self.reporter_edit)
        self.apply_checks["selection"] = _row_with_checkbox("Selection", self.selection_combo)
        
        self.apply_checks["parameter_1"] = _row_with_checkbox("Parameter 1", self.ind1_edit)
        self.apply_checks["parameter_1_value"] = _row_with_checkbox("Parameter 1 value", self.ind1_conc_edit)
        self.apply_checks["parameter_1_units"] = _row_with_checkbox("Parameter 1 units", self.ind1_units_edit)
        
        self.apply_checks["parameter_2"] = _row_with_checkbox("Parameter 2", self.ind2_edit)
        self.apply_checks["parameter_2_value"] = _row_with_checkbox("Parameter 2 value", self.ind2_conc_edit)
        self.apply_checks["parameter_2_units"] = _row_with_checkbox("Parameter 2 units", self.ind2_units_edit)
        
        self.apply_checks["replicate"] = _row_with_checkbox("Replicate", self.replicate_spin)
        self.apply_checks["control"] = _row_with_checkbox("Control", self.control_combo)
        self.apply_checks["reference"] = _row_with_checkbox("Reference", self.reference_combo)


        # --- Buttons ---

        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(8)
        btn_layout.setContentsMargins(0, 10, 0, 0)

        layout.addLayout(btn_layout)
        
        self.apply_button = QPushButton("Apply to Selected")
        self.apply_button.setDefault(True)

        self.blank_button = QPushButton("Blank")
        
        self.clear_button = QPushButton("Clear Selected Fields")
        self.check_all_button = QPushButton("Check All")
        self.uncheck_all_button = QPushButton("Uncheck All")
        
        btn_layout.addWidget(self.apply_button)
        btn_layout.addWidget(self.blank_button)
        btn_layout.addWidget(self.clear_button)
        btn_layout.addWidget(self.check_all_button)
        btn_layout.addWidget(self.uncheck_all_button)

        self.blank_button.clicked.connect(self.fill_blank_preset)
        self.check_all_button.clicked.connect(self.check_all_fields)
        self.uncheck_all_button.clicked.connect(self.uncheck_all_fields)


        btn_layout2 = QHBoxLayout()
        layout.addLayout(btn_layout2)
        self.clear_in_df_button = QPushButton("Clear Values in Selected Wells")
        btn_layout2.addWidget(self.clear_in_df_button)

        layout.addStretch(1)

    def get_checked_form_values(self):
        """
        Return a dict of only the fields whose checkboxes are checked.
        Values come from the form widgets (same conversions as get_form_values()).
        """
        full = self.get_form_values()
        out = {}
        for key, cb in self.apply_checks.items():
            if cb.isChecked():
                out[key] = full.get(key, None)
        return out

    def check_all_fields(self):
        for cb in self.apply_checks.values():
            cb.setChecked(True)
    
    def uncheck_all_fields(self):
        for cb in self.apply_checks.values():
            cb.setChecked(False)


    # --- Update selected wells display ---
    def set_selected_wells_text(self, wells):
        if not wells:
            self.selected_label.setText("Selected wells: (none)")
        else:
            text = ", ".join([f"P{p}:{w}" for p, w in wells])
            self.selected_label.setText(f"Selected wells: {text}")

    # --- Convert form fields into dict for model ---
    def get_form_values(self):
        def _empty_to_none(s):
            if s is None:
                return None
            s = s.strip()
            return s if s else None

        return {
            "condition": _empty_to_none(self.condition_edit.text()),
            "reporter": _empty_to_none(self.reporter_edit.text()),
            "selection": _empty_to_none(self.selection_combo.currentText()),
            "parameter_1": _empty_to_none(self.ind1_edit.text()),
            "parameter_1_value": _empty_to_none(self.ind1_conc_edit.text()),
            "parameter_1_units": _empty_to_none(self.ind1_units_edit.text()),
            "parameter_2": _empty_to_none(self.ind2_edit.text()),
            "parameter_2_value": _empty_to_none(self.ind2_conc_edit.text()),
            "parameter_2_units": _empty_to_none(self.ind2_units_edit.text()),
            "replicate": self.replicate_spin.value(),
            "control": _empty_to_none(self.control_combo.currentText()),
            "reference": _empty_to_none(self.reference_combo.currentText()),
        }

    # --- Clear all fields in GUI --- 
    def clear_form_fields(self):
        self.condition_edit.clear()
        self.reporter_edit.clear()

        # Reset dropdowns to first (empty) option
        self.selection_combo.setCurrentIndex(0)
        self.control_combo.setCurrentIndex(0)
        self.reference_combo.setCurrentIndex(0)

        self.ind1_edit.clear()
        self.ind1_conc_edit.clear()
        self.ind1_units_edit.clear()

        self.ind2_edit.clear()
        self.ind2_conc_edit.clear()
        self.ind2_units_edit.clear()

        self.replicate_spin.setValue(1)

    def fill_blank_preset(self):
        """
        Populate the form with a standard 'Blank' preset (does NOT apply to wells by itself).
        User can then hit Apply (with checkboxes controlling what gets written).
        """
        # ---- Values you requested ----
        self.condition_edit.setText("blank")
    
        # Reporter: leave untouched (you didn't specify), or clear if you want:
        # self.reporter_edit.clear()
    
        # Selection -> "none"
        idx = self.selection_combo.findText("none")
        self.selection_combo.setCurrentIndex(idx if idx >= 0 else 0)
    
        # Parameters
        self.ind1_edit.setText("[parameter]")
        self.ind1_conc_edit.setText("0")
        self.ind1_units_edit.setText("[unit]")

        self.ind2_edit.setText("[parameter]")
        self.ind2_conc_edit.setText("0")
        self.ind2_units_edit.setText("[unit]")
    
        # Control -> blank (your CONTROL_OPTIONS uses "" for empty)
        self.control_combo.setCurrentIndex(0)
    
        # Reference -> "fold"
        idx = self.reference_combo.findText("fold")
        self.reference_combo.setCurrentIndex(idx if idx >= 0 else 0)
    
        # Replicate: you didn't specify; leave as-is (or set to 1 if you prefer)
        # self.replicate_spin.setValue(1)
    
        # ---- Optional: auto-check the fields that this preset is meant to control ----
        keys_to_check = [
            "condition",
            "selection",
            "parameter_1", "parameter_1_value", "parameter_1_units",
            "parameter_2", "parameter_2_value", "parameter_2_units",
            "control",
            "reference",
        ]
        for k in keys_to_check:
            cb = self.apply_checks.get(k)
            if cb is not None:
                cb.setChecked(True)



# ---------------------------------------------------------------------------
# MainWindow
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self, startup_info_path: Path | None = None):
        super().__init__()

        self.setWindowTitle("Plate Template Generator (PySide6)")

        self.model = ExperimentModel()
        self._dirty = False  # True when there are unsaved changes since last Generate/Load/New


        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)

        # Top: metadata controls (new/load, experiment info)
        meta_layout = QHBoxLayout()
        main_layout.addLayout(meta_layout)

        self.new_button = QPushButton("New Experiment")
        self.load_button = QPushButton("Load...")
        meta_layout.addWidget(self.new_button)
        meta_layout.addWidget(self.load_button)

        meta_layout.addWidget(QLabel("Experiment name"))
        self.exp_name_edit = QLineEdit()
        self.exp_name_edit.textChanged.connect(self._on_exp_name_changed)
        meta_layout.addWidget(self.exp_name_edit)

        meta_layout.addWidget(QLabel("Plate format"))
        self.plate_format_combo = QComboBox()
        for fmt in [6, 12, 24, 48, 96]:
            self.plate_format_combo.addItem(str(fmt), fmt)
        self.plate_format_combo.setCurrentText("96")
        meta_layout.addWidget(self.plate_format_combo)

        meta_layout.addWidget(QLabel("# plates (template.xlsx)"))
        self.num_plates_spin = QSpinBox()
        self.num_plates_spin.setMinimum(1)
        self.num_plates_spin.setMaximum(8)  # arbitrary
        self.num_plates_spin.setValue(1)
        meta_layout.addWidget(self.num_plates_spin)

        self.add_plate_button = QPushButton("+ Plate")
        self.remove_plate_button = QPushButton("- Plate")
        meta_layout.addWidget(self.add_plate_button)
        meta_layout.addWidget(self.remove_plate_button)

        self.add_plate_button.clicked.connect(self.on_add_plate)
        self.remove_plate_button.clicked.connect(self.on_remove_current_plate)
    
        meta_layout.addWidget(QLabel("Current plate type"))
        self.plate_type_combo = QComboBox()
        self.plate_type_combo.addItems(["Readout", "Exposure"])
        meta_layout.addWidget(self.plate_type_combo)

        meta_layout.addStretch(1)

        # Middle: splitter with plate view and well editor
        splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter, 1)

        self.plate_view = PlateViewWidget(self.model)
        self.well_editor = WellEditorWidget()

        splitter.addWidget(self.plate_view)
        splitter.addWidget(self.well_editor)
        splitter.setStretchFactor(0, 60)
        splitter.setStretchFactor(1, 2)

        # Bottom: generate button + status
        bottom_layout = QHBoxLayout()
        main_layout.addLayout(bottom_layout)

        self.generate_button = QPushButton("Generate Files")
        bottom_layout.addWidget(self.generate_button)

        self.status_label = QLabel("")
        bottom_layout.addWidget(self.status_label)
        bottom_layout.addStretch(1)

        # Connections
        self.new_button.clicked.connect(self.on_new_experiment)
        self.load_button.clicked.connect(self.on_load_experiment)
        self.generate_button.clicked.connect(self.on_generate_files)
        
                # After creating plate_view and plate_type_combo, near other connections:
        self.plate_view.tabs.currentChanged.connect(self.on_current_plate_changed)
        self.plate_type_combo.currentTextChanged.connect(self.on_plate_type_changed)

        self.well_editor.apply_button.clicked.connect(self.on_apply_to_selected)
        self.well_editor.clear_button.clicked.connect(self.well_editor.clear_form_fields)
        self.well_editor.clear_in_df_button.clicked.connect(self.on_clear_values_in_df)

        # Update selected wells label when selection changes
        # (connect after tabs are built; for now we rebuild connections on each build)
        self._connect_table_selection_signals()

        # --- Internal clipboard for well configs (for keyboard copy/paste) ---
        self._well_clipboard = None

        # Keyboard shortcuts: Copy from current well, paste to selected wells
        self.copy_shortcut = QShortcut(QKeySequence("Ctrl+Shift+C"), self)
        self.copy_shortcut.activated.connect(self.copy_current_well_to_clipboard)

        self.paste_shortcut = QShortcut(QKeySequence("Ctrl+Shift+V"), self)
        self.paste_shortcut.activated.connect(self.paste_clipboard_to_selected_wells)

        if startup_info_path is not None:
            try:
                self.load_experiment_spec_from_path(Path(startup_info_path), lock_controls=False)
            except Exception as e:
                QMessageBox.warning(self, "Startup load failed", f"Could not load seed info:\n{e}")


    # --- helpers -----------------------------------------------------------

    def load_experiment_spec_from_path(self, info_path: Path, lock_controls: bool = True):
        """Load a seed or existing gen_template_info.yaml into the GUI."""
        model = load_experiment_spec(info_path)
        model = build_blank_model_from_metadata(model)

        self.model = model
        self.plate_view.model = self.model

        meta = self.model.metadata
        self.exp_name_edit.setText(meta.get("experiment_name", ""))

        fmt = meta.get("plate_format", 96)
        idx = self.plate_format_combo.findData(fmt)
        if idx >= 0:
            self.plate_format_combo.setCurrentIndex(idx)

        self.num_plates_spin.setValue(meta.get("num_plates", 1))

        plate_types = meta.get("plate_types", {})
        pt = plate_types.get(1, "Readout")
        idx = self.plate_type_combo.findText(pt)
        if idx >= 0:
            self.plate_type_combo.setCurrentIndex(idx)

        self.refresh_plate_view()
        self.num_plates_spin.setEnabled(not lock_controls)
        self.status_label.setText(f"Loaded experiment seed from {info_path}")

    def _on_exp_name_changed(self, text: str):
        self.model.metadata["experiment_name"] = text.strip()
    
    def _connect_table_selection_signals(self):
        # Called after building tabs to connect selectionChanged signals
        # Here we just connect when needed; for this skeleton, we re-connect after building tabs
        pass

    def refresh_plate_view(self):
        self.plate_view.build_tabs()
        self._wire_selection_signals()
        # Sync combo to current plate
        self.on_current_plate_changed(self.plate_view.tabs.currentIndex())
        # Initialize tab labels
        self.update_tab_labels()

    # def _wire_selection_signals(self):
    #     # Connect selection changed signals for each table
    #     for i in range(self.plate_view.tabs.count()):
    #         table = self.plate_view.tabs.widget(i)
    #         if table is None:
    #             continue
    #         # Use lambda with default arg to capture table
    #         sel_model = table.selectionModel()
    #         if sel_model is not None:
    #             sel_model.selectionChanged.connect(self.on_selection_changed)
    
    def _wire_selection_signals(self):
        for i in range(self.plate_view.tabs.count()):
            table = self.plate_view.tabs.widget(i)
            if table is not None and table.selectionModel() is not None:
                table.selectionModel().selectionChanged.connect(self.on_selection_changed)

    
    
    def get_current_plate_index(self) -> int:
        """Return 1-based index of the currently selected plate tab."""
        return self.plate_view.tabs.currentIndex() + 1
    
    
    def on_current_plate_changed(self, index: int):
        """When the user switches tabs, update the plate type combo to match that plate."""
        plate = index + 1
        plate_types = self.model.metadata.get("plate_types", {})
        # Fallback to plate 1's type or 'Exposure'
        pt = plate_types.get(plate, plate_types.get(1, "Exposure"))
        idx = self.plate_type_combo.findText(pt)
        if idx >= 0:
            # This will trigger on_plate_type_changed as well, which is fine
            self.plate_type_combo.setCurrentIndex(idx)
    
    
    def on_plate_type_changed(self, text: str):
        """When the combo changes, set the type for the current plate and update tab label."""
        plate = self.get_current_plate_index()
    
        # Update metadata
        if "plate_types" not in self.model.metadata:
            self.model.metadata["plate_types"] = {}
        self.model.metadata["plate_types"][plate] = text
    
        # Update the current tab label immediately
        idx = self.plate_view.tabs.currentIndex()  # 0-based
        if idx != -1:
            self.plate_view.tabs.setTabText(idx, f"Plate {plate} [{text}]")

    def update_tab_labels(self):
        """Update tab text to include plate index and type, e.g. 'Plate 1 [Exposure]'."""
        if self.model.layout_df is None:
            return
    
        meta = self.model.metadata
        num_plates = meta.get("num_plates", 1)
        plate_types = meta.get("plate_types", {})
    
        for plate in range(1, num_plates + 1):
            pt = plate_types.get(plate, "Exposure")
            label = f"Plate {plate} [{pt}]"
            idx = plate - 1
            if 0 <= idx < self.plate_view.tabs.count():
                self.plate_view.tabs.setTabText(idx, label)
    
    def populate_form_from_well(self, plate: int, well_id: str):
        """
        Load the values for (plate, well_id) from layout_df into the WellEditorWidget form.
        Only works if exactly one matching row exists.
        """
        if self.model.layout_df is None or self.model.layout_df.empty:
            return
    
        df = self.model.layout_df
        mask = (df["plate"] == plate) & (df["well"] == well_id)
        rows = df[mask]
    
        if rows.empty:
            return
    
        # Take the first matching row
        row = rows.iloc[0]
    
        # Convenience function: turn NaN/None into ""
        def _val(name):
            v = row.get(name, None)
            if pd.isna(v):
                return ""
            return str(v)
    
        # --- Fill text fields ---
        self.well_editor.condition_edit.setText(_val("condition"))
        self.well_editor.reporter_edit.setText(_val("reporter"))
    
        # Selection combo
        selection_text = _val("selection")
        idx = self.well_editor.selection_combo.findText(selection_text)
        if idx >= 0:
            self.well_editor.selection_combo.setCurrentIndex(idx)
        else:
            # If not found (e.g., outdated option), fall back to blank
            self.well_editor.selection_combo.setCurrentIndex(0)
    
        # Parameter 1
        self.well_editor.ind1_edit.setText(_val("parameter_1"))
        self.well_editor.ind1_conc_edit.setText(_val("parameter_1_value"))
        self.well_editor.ind1_units_edit.setText(_val("parameter_1_units"))
    
        # Parameter 2
        self.well_editor.ind2_edit.setText(_val("parameter_2"))
        self.well_editor.ind2_conc_edit.setText(_val("parameter_2_value"))
        self.well_editor.ind2_units_edit.setText(_val("parameter_2_units"))
    
        # Replicate (handle numeric safely)
        rep = row.get("replicate", 1)
        try:
            rep_int = int(rep)
        except Exception:
            rep_int = 1
        self.well_editor.replicate_spin.setValue(rep_int)
    
        # Control combo
        control_text = _val("control")
        idx = self.well_editor.control_combo.findText(control_text)
        if idx >= 0:
            self.well_editor.control_combo.setCurrentIndex(idx)
        else:
            self.well_editor.control_combo.setCurrentIndex(0)
    
        # Reference combo
        ref_text = _val("reference")
        idx = self.well_editor.reference_combo.findText(ref_text)
        if idx >= 0:
            self.well_editor.reference_combo.setCurrentIndex(idx)
        else:
            self.well_editor.reference_combo.setCurrentIndex(0)

    def get_single_selected_well(self):
        """
        Return (plate, well_id) if exactly one well is selected in the plate view.
        If multiple or none selected, return None.
        """
        wells = self.plate_view.get_selected_wells()
        if len(wells) == 1:
            return wells[0]
        return None
    
    def copy_current_well_to_clipboard(self):
        """
        Copy the configuration of the selected well or selected block.
        Triggered by Ctrl+Shift+C (Cmd+Shift+C on macOS).
        """
        if self.model.layout_df is None or self.model.layout_df.empty:
            return

        wells = self.plate_view.get_selected_wells()
        if not wells:
            self.status_label.setText("Copy: select one or more wells.")
            return

        plate_format = self.model.metadata.get("plate_format", 96)
        try:
            clipboard = build_well_clipboard(self.model.layout_df, plate_format, wells)
        except ValueError as exc:
            self.status_label.setText(f"Copy: {exc}")
            return

        if clipboard is None:
            self.status_label.setText("Copy: selected wells could not be copied.")
            return

        self._well_clipboard = clipboard
        if clipboard.get("mode") == "single":
            self.status_label.setText(f"Copied config from P{clipboard['source_plate']}:{clipboard['source_well']}.")
        else:
            self.status_label.setText(
                f"Copied {len(clipboard.get('cells', []))} wells as a block from "
                f"P{clipboard['source_plate']}:{clipboard['source_anchor']}."
            )

    def paste_clipboard_to_selected_wells(self):
        """
        Paste the internal well clipboard.

        Single-well clipboards paste into all selected wells. Block clipboards
        paste from exactly one selected destination anchor well.
        """
        if self._well_clipboard is None:
            self.status_label.setText("Paste: clipboard is empty (use Ctrl+Shift+C first).")
            return

        wells = self.plate_view.get_selected_wells()
        if not wells:
            self.status_label.setText("Paste: select one or more wells in the plate grid.")
            return

        mode = self._well_clipboard.get("mode") if isinstance(self._well_clipboard, dict) else None
        if mode == "block":
            if len(wells) != 1:
                self.status_label.setText("Paste block: select exactly one destination anchor well.")
                return
            destination_plate, destination_anchor = wells[0]
            plate_format = self.model.metadata.get("plate_format", 96)
            try:
                paste_values = resolve_block_paste_values(
                    plate_format,
                    destination_plate,
                    destination_anchor,
                    self._well_clipboard,
                )
            except ValueError as exc:
                self.status_label.setText(f"Paste block: {exc}")
                return

            for target, values in paste_values.items():
                self.model.set_values_for_wells([target], values)
            self.set_dirty(True)
            self.plate_view.refresh_cells()
            self.status_label.setText(
                f"Pasted {len(paste_values)} wells from block into P{destination_plate}:{destination_anchor}."
            )
            return

        if mode == "single":
            values = self._well_clipboard.get("values", {})
        else:
            # Backwards compatibility for clipboards created before block mode.
            values = self._well_clipboard

        self.model.set_values_for_wells(wells, values)
        self.set_dirty(True)
        self.plate_view.refresh_cells()
        self.status_label.setText(f"Pasted config into {len(wells)} wells.")

    def _sync_metadata_from_gui(self):
        """
        Ensure model.metadata matches what's currently shown in the GUI controls.
        This is critical after loading + editing fields (like experiment name).
        """
        exp_name = self.exp_name_edit.text().strip()
        if exp_name:
            self.model.metadata["experiment_name"] = exp_name
    
        plate_format = self.plate_format_combo.currentData()
        if plate_format:
            self.model.metadata["plate_format"] = plate_format
    
        num_plates = self.num_plates_spin.value()
        self.model.metadata["num_plates"] = num_plates
    
    
    def _resolve_experiment_folder(self, exp_name: str) -> Path | None:
        """
        Decide what folder to write into.
        - If folder doesn't exist: use it.
        - If it exists: ask whether to overwrite. If not overwriting, auto-create a unique name.
        Returns the chosen Path, or None if user cancels.
        """
        ensure_base_dirs()
        target = EXPERIMENTS_ROOT / exp_name
    
        if not target.exists():
            return target
    
        # Folder exists -> ask user
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Warning)
        msg.setWindowTitle("Folder already exists")
        msg.setText(
            f"The experiment folder already exists:\n\n{target}\n\n"
            "Do you want to overwrite it?"
        )
        overwrite_btn = msg.addButton("Overwrite", QMessageBox.AcceptRole)
        new_btn = msg.addButton("Create New Folder", QMessageBox.ActionRole)
        cancel_btn = msg.addButton("Cancel", QMessageBox.RejectRole)
        msg.setDefaultButton(cancel_btn)
    
        msg.exec()
        clicked = msg.clickedButton()
    
        if clicked == cancel_btn:
            return None
    
        if clicked == overwrite_btn:
            return target
    
        # Create New Folder: generate a unique suffix
        i = 2
        while True:
            candidate = EXPERIMENTS_ROOT / f"{exp_name}_v{i}"
            if not candidate.exists():
                # Also update GUI + metadata so user sees what happened
                self.exp_name_edit.setText(candidate.name)
                self.model.metadata["experiment_name"] = candidate.name
                return candidate
            i += 1

    def set_dirty(self, dirty: bool = True):
        self._dirty = dirty
        # Optional: show an asterisk in the window title when there are unsaved changes
        title = "Plate Template Generator (PySide6)"
        if self._dirty:
            title += " *"
        self.setWindowTitle(title)

    



    # --- slots -------------------------------------------------------------

    def on_new_experiment(self):
        """Initialize a new experiment and create layout_df."""
        self.set_dirty(False)
        
        exp_name = self.exp_name_edit.text().strip()
        if not exp_name:
            QMessageBox.warning(self, "Missing name", "Please enter an experiment name.")
            return
    
        plate_format = self.plate_format_combo.currentData()
        num_plates = self.num_plates_spin.value()
        default_plate_type = self.plate_type_combo.currentText()

        self.model.metadata["experiment_name"] = exp_name
        self.model.metadata["plate_format"] = plate_format
        self.model.metadata["num_plates"] = num_plates
       
        # Each plate gets its type; all default to whatever is currently selected
        self.model.metadata["plate_types"] = {
            plate: default_plate_type for plate in range(1, num_plates + 1)
        }
    
        self.model.init_new_layout(plate_format, num_plates)
        self.refresh_plate_view()
        self.num_plates_spin.setEnabled(False)
        self.status_label.setText(f"New experiment '{exp_name}' initialized.")

    def on_load_experiment(self):
        """Load existing gen_template_info.yaml and rebuild GUI."""
        
        self.set_dirty(False)
        
        # Start Finder in EXPERIMENTS_ROOT
        dialog = QFileDialog(self, "Select gen_template_info.yaml")
        dialog.setDirectory(str(EXPERIMENTS_ROOT))
    
        dialog.setFileMode(QFileDialog.ExistingFile)
    
        # Filter: show only gen_template_info.yaml files
        dialog.setNameFilter("gen_template_info.yaml (gen_template_info.yaml)")
        # Optionally, allow all YAML files too:
        # dialog.setNameFilter("Template info (gen_template_info.yaml);;YAML files (*.yaml *.yml)")
    
        if dialog.exec():
            files = dialog.selectedFiles()
            if not files:
                return

            info_path = Path(files[0])
            try:
                self.load_experiment_spec_from_path(info_path)
            except Exception as e:
                QMessageBox.critical(self, "Error",
                                     f"Failed to load experiment info:\n{e}")
                return


    def on_selection_changed(self, *args, **kwargs):
        """
        Called when the selection changes in any plate table.
        If exactly one well is selected, populate the form with that well's values.
        """
        wells = self.plate_view.get_selected_wells()
    
        # If you kept set_selected_wells_text as a no-op or removed the label, you can skip this.
        # If it's still there, you can leave this call:
        # self.well_editor.set_selected_wells_text(wells)
    
        # Only auto-populate when a single well is selected
        if len(wells) == 1:
            plate, well_id = wells[0]
            self.populate_form_from_well(plate, well_id)
        else:
            # For multiple selection or no selection, we leave the form unchanged
            # (you might prefer to clear it, but this is usually nicer for copying)
            pass

    def on_apply_to_selected(self):
        selected_wells = self.plate_view.get_selected_wells()
        if not selected_wells:
            QMessageBox.information(self, "No selection", "Select wells in the plate grid first.")
            return
    
        values = self.well_editor.get_checked_form_values()
        if not values:
            QMessageBox.information(self, "Nothing to apply", "Check one or more fields to apply.")
            return
    
        self.model.set_values_for_wells(selected_wells, values)
        self.set_dirty(True)
        self.plate_view.refresh_cells()


        self.status_label.setText(f"Applied {len(values)} field(s) to {len(selected_wells)} wells.")


    def on_clear_values_in_df(self):
        selected_wells = self.plate_view.get_selected_wells()
        if not selected_wells:
            QMessageBox.information(self, "No selection", "Select wells in the plate grid first.")
            return

        clear_values = {col: None for col in TEMPLATE_COLUMNS}
        self.model.set_values_for_wells(selected_wells, clear_values)
        self.set_dirty(True)

        self.plate_view.refresh_cells()
        self.status_label.setText(f"Cleared values in {len(selected_wells)} wells.")

    def on_generate_files(self):
        """Create experiment folder, copy refs, write Excel files, and save YAML."""
        if self.model.layout_df is None or self.model.layout_df.empty:
            QMessageBox.warning(self, "No layout", "Initialize a new experiment and set layout first.")
            return
    
        # 1) Sync GUI -> model (this fixes the 'changed name but overwrote old folder' issue)
        self._sync_metadata_from_gui()
    
        exp_name = self.model.metadata.get("experiment_name", "").strip()
        if not exp_name:
            QMessageBox.warning(self, "Missing name", "Please enter an experiment name.")
            return
    
        # 2) Decide where to write (handles existing folder)
        exp_path = self._resolve_experiment_folder(exp_name)
        if exp_path is None:
            self.status_label.setText("Generation canceled.")
            return
    
        try:
            # 3) Update setup artifacts in place. Existing raw data, results,
            # evidence, and the user-authored research record are preserved.
            exp_path = create_experiment_folder(exp_path.name)
    
            copy_reference_files(exp_path)
            write_template_from_layout(exp_path, self.model)
            write_plate_setup_from_layout(exp_path, self.model)
            save_experiment_spec(exp_path, self.model)
            ensure_research_record(exp_path)
    
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate files:\n{e}")
            return
    
        self.status_label.setText(f"Generated files in {exp_path}")
        QMessageBox.information(self, "Done", f"Files generated in:\n{exp_path}")

        self.set_dirty(False)

    def on_add_plate(self):
        if self.model.layout_df is None:
            QMessageBox.information(self, "No experiment", "Create or load an experiment first.")
            return
    
        # New plate takes current combo selection as its default type
        new_type = self.plate_type_combo.currentText()
        self.model.add_plate(plate_type=new_type)
        self.set_dirty(True)

        self.refresh_plate_view()
        # jump to the new plate tab
        self.plate_view.tabs.setCurrentIndex(self.model.metadata["num_plates"] - 1)
        self.status_label.setText("Added a new plate.")
    
    
    def on_remove_current_plate(self):
        if self.model.layout_df is None or self.model.layout_df.empty:
            return
    
        num_plates = int(self.model.metadata.get("num_plates", 1))
        if num_plates <= 1:
            QMessageBox.information(self, "Cannot remove", "At least one plate is required.")
            return
    
        plate = self.get_current_plate_index()
    
        # Confirm
        resp = QMessageBox.question(
            self,
            "Remove plate",
            f"Remove Plate {plate}? This will delete only that plate's wells.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if resp != QMessageBox.Yes:
            return
    
        self.model.remove_plate(plate)
        self.refresh_plate_view()
        self.set_dirty(True)

        # keep a valid tab selected
        new_num = int(self.model.metadata.get("num_plates", 1))
        new_index = min(plate - 1, new_num - 1)
        self.plate_view.tabs.setCurrentIndex(max(0, new_index))
    
        self.status_label.setText(f"Removed Plate {plate}.")

    def closeEvent(self, event):
        """
        Prompt user to save if there are unsaved changes.
        """
        # If nothing changed, just close
        if not getattr(self, "_dirty", False):
            event.accept()
            return
    
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Warning)
        msg.setWindowTitle("Unsaved changes")
        msg.setText("You have unsaved changes. Do you want to save before closing?")
        msg.setInformativeText("Saving will generate/update the experiment folder files (template.xlsx, plate_setup.xlsx, etc.).")
    
        save_btn = msg.addButton("Save", QMessageBox.AcceptRole)
        dont_btn = msg.addButton("Don't Save", QMessageBox.DestructiveRole)
        cancel_btn = msg.addButton("Cancel", QMessageBox.RejectRole)
        msg.setDefaultButton(save_btn)
    
        msg.exec()
        clicked = msg.clickedButton()
    
        if clicked == cancel_btn:
            event.ignore()
            return
    
        if clicked == dont_btn:
            event.accept()
            return
    
        # Save
        try:
            # Reuse your existing generate logic (which also handles overwrite checks, etc.)
            self.on_generate_files()
    
            # If saving succeeded, your on_generate_files() should call self.set_dirty(False)
            # But if it failed and didn't clear dirty, don't close.
            if getattr(self, "_dirty", False):
                event.ignore()
            else:
                event.accept()
    
        except Exception:
            # If anything unexpected happens, don't close
            event.ignore()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument(
        "--load-info",
        dest="load_info",
        default=os.environ.get("GEN_TEMPLATE_INFO_PATH", ""),
        help="Path to a gen_template_info.yaml seed file to prefill the GUI.",
    )
    args = parser.parse_args()

    app = QApplication(sys.argv)
    load_info_path = Path(args.load_info).expanduser() if args.load_info else None
    window = MainWindow(startup_info_path=load_info_path)
    window.resize(1200, 700)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
