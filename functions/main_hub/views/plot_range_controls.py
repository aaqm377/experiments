"""Structured range and numeric inputs with atomic editor values."""

from pathlib import Path
import json

import anywidget
import traitlets


class RangeInput(anywidget.AnyWidget):
    """One atomic value for each range editor, including incomplete drafts."""

    _esm = Path(__file__).with_name("plot_range_controls.mjs")
    value = traitlets.Unicode().tag(sync=True)
    kind = traitlets.Enum(["axis", "intervals", "number"], default_value="axis").tag(sync=True)
    axis = traitlets.Unicode("X").tag(sync=True)
    seed = traitlets.Unicode("[0, 1]").tag(sync=True)
    disabled = traitlets.Bool(False).tag(sync=True)
    label = traitlets.Unicode().tag(sync=True)
    minimum = traitlets.Float(0).tag(sync=True)
    maximum = traitlets.Float(1).tag(sync=True)
    step = traitlets.Float(0.01).tag(sync=True)
    empty_label = traitlets.Unicode().tag(sync=True)

    def __deepcopy__(self, memo):
        clone = type(self)(value=self.value, kind=self.kind, axis=self.axis,
                           seed=self.seed, disabled=self.disabled, label=self.label,
                           minimum=self.minimum, maximum=self.maximum, step=self.step,
                           empty_label=self.empty_label)
        memo[id(self)] = clone
        return clone


def axis_limit_input(ui, axis, value, *, fallback=None, disabled=False):
    return ui.ui.anywidget(RangeInput(kind="axis", axis=axis.upper(), value=str(value),
                                     seed=json.dumps(fallback if fallback is not None else [0, 1]),
                                     disabled=disabled))


def interval_input(ui, value, *, disabled=False):
    return ui.ui.anywidget(RangeInput(kind="intervals", value=str(value), disabled=disabled))


def slider_number_input(ui, value, *, label, minimum, maximum, step,
                        fallback=0, empty_label="", disabled=False):
    return ui.ui.anywidget(RangeInput(kind="number", value=json.dumps(value),
                                     label=label, minimum=minimum, maximum=maximum,
                                     step=step, seed=json.dumps(fallback),
                                     empty_label=empty_label, disabled=disabled))


def number_value(state):
    """Decode the live trait without reading a widget or changing its precision."""
    return json.loads(state["value"])
