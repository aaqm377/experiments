"""Stable parameter-response groups shared by plotting and interactive fitting."""

import json

import pandas as pd


PARAMETER_GROUP_FIELDS = (
    "condition", "reporter", "selection", "parameter_1", "parameter_1_units",
    "parameter_2", "parameter_2_value", "parameter_2_units", "control", "reference", "time",
)


def parameter_series_frame(frame):
    """Group across Parameter 1 values, holding all other metadata fixed."""
    required = {*PARAMETER_GROUP_FIELDS, "parameter_1_value", "unique_label"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError("Parameter 1 fitting requires columns: " + ", ".join(missing))
    result = frame.copy()
    result["_source_condition_id"] = result["unique_label"]
    result["_source_time"] = result["time"]
    def identity(row):
        values = []
        for key in PARAMETER_GROUP_FIELDS:
            value = row[key]
            if pd.isna(value):
                values.append(None)
            elif key in {"time", "parameter_2_value"}:
                try:
                    values.append(format(float(value), ".15g"))
                except (TypeError, ValueError):
                    values.append(str(value))
            else:
                values.append(str(value))
        return "parameter_1:" + json.dumps(values, ensure_ascii=False, separators=(",", ":"))
    result["unique_label"] = result.apply(identity, axis=1)
    # The existing fit engine consumes numeric x values through its historical
    # `time` interface. These are disposable copies; persisted time is unchanged.
    result["time"] = pd.to_numeric(result["parameter_1_value"], errors="coerce")
    return result


def parameter_axis_label(frame):
    names = frame["parameter_1"].dropna().astype(str).unique()
    units = frame["parameter_1_units"].dropna().astype(str).unique()
    name = names[0] if len(names) == 1 else "Parameter 1"
    unit = units[0] if len(units) == 1 else ""
    return f"{name} ({unit})" if unit else name
