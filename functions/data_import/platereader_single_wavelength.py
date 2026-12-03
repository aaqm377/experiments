"""Import one readout from a Gen5 endpoint Results plate grid.

Return the position-indexed dataframe and readout list used by data_transform.
An endpoint has time=0 hours; the workbook's clock time is not a time series.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from .plate_mapping import PLATE_KEY, PlateMapping, reader_acquisitions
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
    """Read endpoint plates and attach metadata from each matching readout layout.

    Use ``sheet_name`` to restrict extraction to one raw worksheet.
    ``wavelength`` accepts OD600 or an exact Results label such as OD600:600.
    """
    template_path = Path(file_path).resolve().parent.parent / "template.xlsx"
    mapping = PlateMapping(template_path)
    templates = {}
    combined = []
    wavelengths = []
    acquisitions = reader_acquisitions(file_path, config, selected_sheet=config.get("sheet_name"))
    for _, sheet, raw, sole_acquisition in acquisitions:
        template_sheet, plate_number = mapping.resolve(raw, sheet, config, sole_acquisition=sole_acquisition)
        frame, readout = _extract_grid(raw, config)
        if template_sheet not in templates:
            templates[template_sheet] = read_template_metadata(template_path, sheet_name=template_sheet)
        template = templates[template_sheet]
        if template.index.has_duplicates:
            raise ValueError(f"Template sheet {template_sheet!r} contains duplicate well positions.")
        missing = frame.index.difference(template.index)
        if len(missing):
            raise ValueError(f"Measured wells missing from template sheet {template_sheet!r}: {list(missing)}")
        if {readout, "time", PLATE_KEY}.intersection(template.columns):
            raise ValueError("Template metadata collides with measurement, time or plate columns.")
        if plate_number is not None:
            frame[PLATE_KEY] = plate_number
        combined.append(frame.join(template, how="left", validate="one_to_one"))
        if readout not in wavelengths:
            wavelengths.append(readout)
    return pd.concat(combined), wavelengths
