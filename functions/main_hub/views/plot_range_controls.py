"""Structured range inputs retaining the editor's existing string contract."""

from pathlib import Path
import json

import anywidget
import traitlets


class RangeInput(anywidget.AnyWidget):
    """One atomic value for each range editor, including incomplete drafts."""

    _esm = Path(__file__).with_name("plot_range_controls.mjs")
    value = traitlets.Unicode().tag(sync=True)
    kind = traitlets.Enum(["axis", "intervals"], default_value="axis").tag(sync=True)
    axis = traitlets.Unicode("X").tag(sync=True)
    seed = traitlets.Unicode("[0, 1]").tag(sync=True)
    disabled = traitlets.Bool(False).tag(sync=True)

    def __deepcopy__(self, memo):
        clone = type(self)(value=self.value, kind=self.kind, axis=self.axis,
                           seed=self.seed, disabled=self.disabled)
        memo[id(self)] = clone
        return clone


def axis_limit_input(ui, axis, value, *, fallback=None, disabled=False):
    return ui.ui.anywidget(RangeInput(kind="axis", axis=axis.upper(), value=str(value),
                                     seed=json.dumps(fallback if fallback is not None else [0, 1]),
                                     disabled=disabled))


def interval_input(ui, value, *, disabled=False):
    return ui.ui.anywidget(RangeInput(kind="intervals", value=str(value), disabled=disabled))
