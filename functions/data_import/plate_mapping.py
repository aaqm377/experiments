"""Associate Gen5 acquisitions with the readout layouts in a run template."""

import re
from pathlib import Path

import pandas as pd
import yaml


MAP_SHEET = "Plate map"
MAP_HEADERS = ("Template sheet", "Plate layout", "Role", "Reader plate")
PLATE_KEY = "readout_plate"


def write_plate_map(workbook, plate_types):
    if MAP_SHEET in workbook.sheetnames:
        del workbook[MAP_SHEET]
    mapping = workbook.create_sheet(MAP_SHEET)
    mapping.append(MAP_HEADERS)
    counts = {"Exposure": 0, "Readout": 0}
    for index, role in enumerate(plate_types, 1):
        counts[role] += 1
        number = counts[role]
        mapping.append((f"Sheet{index}", f"{role} #{number}", role, number if role == "Readout" else None))
    mapping.freeze_panes = "A2"
    for column, width in zip("ABCD", (20, 22, 14, 16)):
        mapping.column_dimensions[column].width = width


def _plate_number(value, *, sheet_title=False):
    pattern = r"(?:plate|readout)\s*#?\s*([1-9]\d*)(?:\s+-\s+.+)?" if sheet_title else (
        r"(?:(?:plate|readout)\s*#?\s*)?([1-9]\d*)(?:\.0)?"
    )
    match = re.fullmatch(pattern, str(value).strip(), re.IGNORECASE)
    return int(match[1]) if match else None


class PlateMapping:
    def __init__(self, template_path):
        path = Path(template_path)
        with pd.ExcelFile(path) as book:
            self.sheets = [name for name in book.sheet_names if name != MAP_SHEET]
            self.readouts = self._read_map(book) if MAP_SHEET in book.sheet_names else None
        if self.readouts is None:
            self.readouts = self._legacy_readouts(path)
        if len(self.sheets) == 1 and self.readouts == {}:
            # Older setups often kept the Exposure default for their only layout.
            self.readouts = {1: self.sheets[0]}

    def _legacy_readouts(self, path):
        expected = [f"Sheet{i}" for i in range(1, len(self.sheets) + 1)]
        if set(self.sheets) != set(expected):
            return None

        layout = path.with_name("gen_template_info.yaml")
        roles = []
        if layout.is_file():
            document = yaml.safe_load(layout.read_text(encoding="utf-8")) or {}
            metadata = document.get("metadata", {}) if isinstance(document, dict) else {}
            plate_types = metadata.get("plate_types", {}) if isinstance(metadata, dict) else {}
            if isinstance(plate_types, dict):
                roles = [plate_types.get(i, plate_types.get(str(i))) for i in range(1, len(expected) + 1)]
        if not roles or not all(role in ("Readout", "Exposure") for role in roles):
            setup = path.with_name("plate_setup.xlsx")
            if not setup.is_file():
                return None
            with pd.ExcelFile(setup) as book:
                names = book.sheet_names
            labels = [re.fullmatch(r"(Readout|Exposure) #[1-9]\d*", name) for name in names]
            if len(labels) != len(expected) or not all(labels):
                return None
            roles = [label[1] for label in labels]
        readouts = [sheet for sheet, role in zip(expected, roles) if role == "Readout"]
        return dict(enumerate(readouts, 1))

    def _read_map(self, book):
        frame = book.parse(MAP_SHEET, keep_default_na=False)
        if tuple(frame.columns) != MAP_HEADERS:
            raise ValueError("template.xlsx has invalid Plate map headers.")
        seen = set()
        result = {}
        for sheet, layout, role, number in frame.itertuples(index=False, name=None):
            if sheet not in self.sheets or sheet in seen or not str(layout).strip():
                raise ValueError(f"Invalid or duplicate template sheet in Plate map: {sheet!r}.")
            seen.add(sheet)
            if role == "Readout":
                number = _plate_number(number)
                if number is None or number in result:
                    raise ValueError("Plate map must assign each readout a unique positive reader plate number.")
                result[number] = sheet
            elif role != "Exposure" or number != "":
                raise ValueError("Exposure layouts cannot have a reader plate number.")
        if seen != set(self.sheets):
            raise ValueError("Plate map must describe every template worksheet.")
        return result

    def resolve(self, block, sheet, config, *, sole_acquisition, legacy_position=None):
        first = block.iloc[:, 0].astype(str).str.strip().str.casefold()
        markers = block.index[first == "plate number"]
        value = block.iloc[markers[0], 1] if len(markers) == 1 and block.shape[1] > 1 else None
        number = _plate_number(value)
        explicit_sheet = config.get("template_sheet")
        overrides = config.get("readout_sheet_map") or {}
        override = overrides.get(sheet)
        if sheet in overrides:
            number = _plate_number(override)
            if number is None:
                raise ValueError(f"Invalid reader plate in readout_sheet_map for {sheet!r}: {override!r}.")
        if self.readouts is not None:
            if not self.readouts:
                raise ValueError("template.xlsx has no Readout layout. Mark the measured layout as Readout in setup.")
            if len(markers) and number is None:
                raise ValueError(f"Sheet {sheet!r} has an invalid Plate Number: {value!r}.")
            if number is None:
                number = _plate_number(sheet, sheet_title=True)
                if number is None and explicit_sheet is not None:
                    number = next((n for n, name in self.readouts.items() if name == explicit_sheet), None)
                if number is None and len(self.readouts) == 1 and (len(self.sheets) == 1 or sole_acquisition):
                    number = next(iter(self.readouts))
            target = self.readouts.get(number)
            if target is None or (explicit_sheet is not None and explicit_sheet != target):
                raise ValueError(f"Sheet {sheet!r} cannot be matched to a Readout layout (reader plate {number!r}). "
                                 "Check the Plate map or set readout_sheet_map.")
            return target, number

        # Legacy workbooks without readout roles retain their original SheetN convention.
        if explicit_sheet is not None:
            if explicit_sheet not in self.sheets:
                raise ValueError(f"Unknown template sheet {explicit_sheet!r}.")
            return explicit_sheet, None
        number = number or _plate_number(sheet, sheet_title=True)
        if len(self.sheets) == 1 and (sole_acquisition or number in (None, 1)):
            return self.sheets[0], None
        number = number or legacy_position
        target = f"Sheet{number}"
        if target not in self.sheets:
            raise ValueError(f"Sheet '{sheet}' has plate number {value!r}, which cannot be matched to a template.xlsx sheet; verify the plate mapping.")
        return target, number


def acquisition_blocks(frame, sheet, config):
    """Split stacked, independently labeled Gen5 exports within a worksheet."""
    if frame.empty:
        raise ValueError(f"Reader sheet {sheet!r} is empty.")
    labels = frame.iloc[:, 0].astype(str).str.strip().str.casefold().tolist()
    markers = [i for i, label in enumerate(labels) if label == "plate number"]
    if len(markers) <= 1:
        yield frame
        return
    if sheet in (config.get("readout_sheet_map") or {}) or config.get("template_sheet") is not None:
        raise ValueError(f"Sheet {sheet!r} contains several plate acquisitions. Map each by its Plate Number.")
    starts = [0]
    for previous, current in zip(markers, markers[1:]):
        preambles = [i for i in range(previous + 1, current) if labels[i] == "software version"]
        starts.append(preambles[-1] if preambles else current)
    for start, end in zip(starts, starts[1:] + [len(frame)]):
        yield frame.iloc[start:end].reset_index(drop=True)


def reader_acquisitions(file_path, config, *, selected_sheet=None):
    overrides = config.get("readout_sheet_map")
    if overrides is not None and not isinstance(overrides, dict):
        raise ValueError("readout_sheet_map must map worksheet names to reader plate numbers.")
    with pd.ExcelFile(file_path) as workbook:
        if selected_sheet is not None and selected_sheet not in workbook.sheet_names:
            raise ValueError(f"Unknown reader worksheet {selected_sheet!r}.")
        if selected_sheet is None and len(workbook.sheet_names) > 1 and config.get("template_sheet") is not None:
            raise ValueError("Select a raw worksheet with sheet_name when overriding its template_sheet.")
        for ordinal, sheet in enumerate(workbook.sheet_names, 1):
            if selected_sheet is None or selected_sheet == sheet:
                frame = workbook.parse(sheet, header=None)
                blocks = list(acquisition_blocks(frame, sheet, config))
                sole_acquisition = len(workbook.sheet_names) == len(blocks) == 1
                for block in blocks:
                    yield ordinal, sheet, block, sole_acquisition


def source_merge_keys(left, right, keys):
    if (PLATE_KEY in left.columns) != (PLATE_KEY in right.columns):
        raise ValueError("Both reader sources must identify the same readout plates.")
    return [PLATE_KEY, *keys] if PLATE_KEY in left.columns else keys
