"""Visual condition inputs with a lossless bridge to saved editor fields."""

from __future__ import annotations

from collections.abc import Mapping
import re

import anywidget
import traitlets


LINE_CHOICES = {"━━ Solid": "-", "┄┄ Dashed": "--", "···· Dotted": ":",
                "━·━ Dash-dot": "-.", "None": "none"}
MARKER_CHOICES = {
    "○ Circle": "o", "□ Square": "s", "△ Triangle up": "^",
    "▽ Triangle down": "v", "◁ Triangle left": "<", "▷ Triangle right": ">",
    "◇ Diamond": "D", "◇ Thin diamond": "d", "☆ Star": "*",
    "+ Plus": "+", "× Cross": "x", "✚ Filled plus": "P", "✕ Filled cross": "X",
    "· Point": ".", "Pixel": ",", "Pentagon": "p", "Octagon": "8", "Hexagon 1": "h",
    "Hexagon 2": "H", "Tri-down": "1", "Tri-up": "2", "Tri-left": "3",
    "Tri-right": "4", "│ Vertical line": "|", "─ Horizontal line": "_", "None": "none",
}


class ColorInput(anywidget.AnyWidget):
    """Native color picker and exact HEX input; commit only completed gestures.

    Invalid text is retained and sent to the editor's existing validation gate.
    The picker keeps its last valid swatch until the HEX becomes valid again.
    """

    value = traitlets.Unicode("#336699").tag(sync=True)
    label = traitlets.Unicode("Color").tag(sync=True)
    disabled = traitlets.Bool(False).tag(sync=True)

    def __deepcopy__(self, memo):
        # Marimo's composite inputs clone children. Each clone needs a distinct
        # widget model, without copying comms or frontend lifecycle state.
        clone = type(self)(value=self.value, label=self.label, disabled=self.disabled)
        memo[id(self)] = clone
        return clone

    _esm = """
    function render({model, el}) {
      const root = document.createElement('label');
      root.style.cssText = 'display:flex;flex-direction:column;gap:.25rem;min-width:0;max-width:100%';
      const title = document.createElement('span');
      const row = document.createElement('span');
      row.style.cssText = 'display:flex;gap:.4rem;align-items:center;min-width:0';
      const picker = document.createElement('input'); picker.type = 'color';
      picker.style.cssText = 'width:2.2rem;height:2rem;flex-shrink:0;cursor:pointer';
      const hex = document.createElement('input'); hex.type = 'text'; hex.placeholder = '#RRGGBB';
      hex.style.cssText = 'min-width:0;width:100%;box-sizing:border-box;border:1px solid #9ca3af;border-radius:.3rem;padding:.3rem;background:var(--background,white);color:inherit';
      function sync() {
        title.textContent = model.get('label');
        hex.setAttribute('aria-label', model.get('label') + ' HEX');
        picker.setAttribute('aria-label', model.get('label') + ' picker');
        const value = model.get('value'); hex.value = value;
        const valid = /^#[0-9a-f]{6}$/i.test(value);
        hex.setAttribute('aria-invalid', String(!valid));
        if (valid) picker.value = value;
        hex.disabled = picker.disabled = model.get('disabled');
      }
      function commit(value) {
        if (value !== model.get('value')) { model.set('value', value); model.save_changes(); }
        sync();
      }
      picker.addEventListener('change', () => commit(picker.value));
      hex.addEventListener('change', () => commit(hex.value.trim()));
      hex.addEventListener('blur', () => commit(hex.value.trim()));
      hex.addEventListener('keydown', event => { if (event.key === 'Enter') hex.blur(); });
      row.append(picker, hex); root.append(title, row); el.append(root);
      model.on('change:value change:disabled change:label', sync); sync();
      return () => model.off('change:value change:disabled change:label', sync);
    }
    export default { render };
    """


def color_input(ui, value: str, *, label: str):
    return ui.ui.anywidget(ColorInput(value=str(value), label=label))


def color_values(values: Mapping) -> dict[str, str]:
    return {identity: item["value"] for identity, item in values.items()}


def _choices(catalog, current):
    # Preserve legacy aliases/custom captured tokens during unrelated edits.
    return catalog if current in catalog.values() else {**catalog, f"Original ({current})": current}


def condition_style_input(ui, text: str, *, has_line: bool):
    color, line, marker = (part.strip() for part in text.split("|", 2))
    lines, markers = _choices(LINE_CHOICES, line), _choices(MARKER_CHOICES, marker)
    return ui.ui.dictionary({
        "color": color_input(ui, color, label="Main color"),
        "linestyle": ui.ui.dropdown(options=lines, value=next(k for k, v in lines.items() if v == line),
                                    label="Line style", full_width=True, disabled=not has_line),
        "marker": ui.ui.dropdown(options=markers, value=next(k for k, v in markers.items() if v == marker),
                                 label="Marker symbol", full_width=True, disabled=not has_line),
    })


def condition_style_texts(values: Mapping) -> dict[str, str]:
    """Keep the existing history/reload/portable JSON contract unchanged."""
    return {identity: " | ".join((item["color"]["value"], item["linestyle"], item["marker"]))
            for identity, item in values.items()}


def style_swatch(text: str) -> str:
    """A safe compact preview of a condition's editable main appearance."""
    color, line, marker = (part.strip() for part in text.split("|", 2))
    color = color if re.fullmatch(r"#[0-9a-fA-F]{6}", color) else "#9ca3af"
    dash = {"--": "6 3", ":": "1 3", "-.": "6 3 1 3"}.get(line, "")
    stroke = "none" if line in {"none", "None", ""} else color
    symbol = next((label.split(" ")[0] for label, token in MARKER_CHOICES.items()
                   if token == marker), "") if marker not in {"none", "None", ""} else ""
    return (f'<svg width="48" height="22" viewBox="0 0 48 22" aria-hidden="true">'
            f'<path d="M2 11H46" stroke="{stroke}" stroke-width="2" stroke-dasharray="{dash}"/>'
            f'<text x="24" y="16" text-anchor="middle" fill="{color}" font-size="17">{symbol}</text></svg>')
