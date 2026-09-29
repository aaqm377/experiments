"""Import one readout from a Gen5 endpoint Results plate grid.

Return the position-indexed dataframe and readout list used by data_transform.
An endpoint has time=0 hours; the workbook's clock time is not a time series.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from .template_compat import read_template_metadata


def _text(value):
    return "" if pd.isna(value) else str(value).strip()


def _extract_grid(raw, config):
    """Select a labeled Results grid, never the preceding sample Layout."""
    rows = str(config.get("index_num", "ABCDEFGH"))
    columns = int(config.get("col_num", 12))
    if not rows or len(set(rows)) != len(rows) or columns < 1:
        raise ValueError("Plate row labels must be unique and col_num positive.")
    if int(config.get("row_num", len(rows))) != len(rows):
        raise ValueError("row_num must match the number of index_num labels.")
    results = [i for i in range(len(raw)) if _text(raw.iat[i, 0]) == "Results"]
    if len(results) != 1:
        raise ValueError("Expected exactly one Results section in the endpoint sheet.")
    start = results[0]
    headers = []
    for i in range(start + 1, len(raw)):
        for j in range(1, raw.shape[1] - columns):
            if list(raw.iloc[i, j:j + columns]) == list(range(1, columns + 1)):
                headers.append((i, j))
    if len(headers) != 1:
        raise ValueError("Expected one numbered Results plate grid; check col_num and endpoint format.")
    header, first_col = headers[0]
    available = {}
    for i in range(header + 1, len(raw)):
        row = _text(raw.iat[i, first_col - 1])
        if row not in set(rows):
            continue
        label = _text(raw.iat[i, first_col + columns])
        if not label:
            raise ValueError(f"Missing readout label for plate row {row}.")
        available.setdefault(label, []).append((row, i))
    requested = config.get("wavelength")
    matches = [label for label in available if requested is None or
               label == str(requested) or label.split(":", 1)[0] == str(requested)]
    if len(matches) != 1:
        raise ValueError(f"Select exactly one wavelength; requested {requested!r}, available {list(available)}.")
    label = matches[0]
    readout = label.split(":", 1)[0]
    selected = available[label]
    if sorted(row for row, _ in selected) != sorted(rows):
        raise ValueError(f"Readout {label!r} has missing or duplicate plate rows; expected {rows}.")
    measurements = {}
    for row, i in selected:
        for col in range(1, columns + 1):
            value = raw.iat[i, first_col + col - 1]
            well = f"{row}{col}"
            if pd.isna(value) or _text(value) == "":
                measurements[well] = np.nan
                continue
            try:
                number = float(value)
            except (TypeError, ValueError) as error:
                raise ValueError(f"Non-numeric {label} reading at {well}: {value!r}") from error
            if not np.isfinite(number):
                raise ValueError(f"Non-finite {label} reading at {well}: {value!r}")
            measurements[well] = number
    frame = pd.DataFrame({readout: pd.Series(measurements)})
    frame.index.name = "position"
    frame["time"] = 0.0
    return frame, readout


def extract_single_wavelength_snap_data(file_path, config):
    """Read a single endpoint plate, with optional explicit sheet selection.

    ``wavelength`` accepts e.g. OD600 or the exact Results label OD600:600.
    Omit it only when the Results grid contains exactly one readout.
    Multi-sheet workbooks require ``sheet_name`` to avoid mixing plate wells.
    ``template_sheet`` defaults to Sheet1 in the run's template.xlsx.
    """
    with pd.ExcelFile(file_path) as workbook:
        sheet = config.get("sheet_name")
        if sheet is None:
            if len(workbook.sheet_names) != 1:
                raise ValueError("Multiple workbook sheets: select sheet_name and its template_sheet explicitly.")
            sheet = workbook.sheet_names[0]
        raw = workbook.parse(sheet, header=None)
    frame, readout = _extract_grid(raw, config)
    template_path = Path(file_path).resolve().parent.parent / "template.xlsx"
    template = read_template_metadata(template_path, sheet_name=config.get("template_sheet", "Sheet1"))
    if template.index.has_duplicates:
        raise ValueError("Template contains duplicate well positions.")
    missing = frame.index.difference(template.index)
    if len(missing):
        raise ValueError(f"Measured wells missing from template: {list(missing)}")
    if readout in template.columns or "time" in template.columns:
        raise ValueError("Template metadata collides with measurement or time columns.")
    return frame.join(template, how="left", validate="one_to_one"), [readout]
