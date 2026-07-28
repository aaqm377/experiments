from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

_inserted_pyside_stub = False
try:
    import PySide6  # noqa: F401
except ModuleNotFoundError:
    _inserted_pyside_stub = True
    class _Dummy:
        def __init__(self, *args, **kwargs):
            pass

        def __getattr__(self, name):
            return _Dummy()

        def __call__(self, *args, **kwargs):
            return _Dummy()

    class _DummyQt:
        Horizontal = 1
        AlignCenter = 2
        AlignRight = 4
        AlignVCenter = 8
        ScrollBarAlwaysOff = 16

    qtgui = types.ModuleType("PySide6.QtGui")
    qtgui.QKeySequence = _Dummy
    qtgui.QShortcut = _Dummy

    qtcore = types.ModuleType("PySide6.QtCore")
    qtcore.Qt = _DummyQt

    qtwidgets = types.ModuleType("PySide6.QtWidgets")
    for name in [
        "QApplication",
        "QMainWindow",
        "QWidget",
        "QVBoxLayout",
        "QHBoxLayout",
        "QSplitter",
        "QTableWidget",
        "QTableWidgetItem",
        "QTabWidget",
        "QLabel",
        "QLineEdit",
        "QPushButton",
        "QComboBox",
        "QSpinBox",
        "QCheckBox",
        "QFormLayout",
        "QMessageBox",
        "QFileDialog",
        "QHeaderView",
    ]:
        setattr(qtwidgets, name, _Dummy)

    pyside = types.ModuleType("PySide6")
    sys.modules["PySide6"] = pyside
    sys.modules["PySide6.QtGui"] = qtgui
    sys.modules["PySide6.QtCore"] = qtcore
    sys.modules["PySide6.QtWidgets"] = qtwidgets

from gen_template import (
    ExperimentModel,
    build_well_clipboard,
    resolve_block_paste_values,
)

if _inserted_pyside_stub:
    for module_name in ["PySide6", "PySide6.QtGui", "PySide6.QtCore", "PySide6.QtWidgets"]:
        sys.modules.pop(module_name, None)


class GenTemplateClipboardTests(unittest.TestCase):
    def _model_with_values(self):
        model = ExperimentModel()
        model.init_new_layout(96, 1)
        model.set_values_for_wells(
            [(1, "B2")],
            {"condition": "A", "selection": "kan", "replicate": 1},
        )
        model.set_values_for_wells(
            [(1, "B3")],
            {"condition": "B", "selection": "amp", "replicate": 2},
        )
        model.set_values_for_wells(
            [(1, "C2")],
            {"condition": "C", "selection": "cm", "replicate": 3},
        )
        return model

    def test_block_clipboard_pastes_relative_to_one_destination_anchor(self):
        model = self._model_with_values()
        clipboard = build_well_clipboard(
            model.layout_df,
            96,
            [(1, "B2"), (1, "B3"), (1, "C2")],
        )

        self.assertEqual(clipboard["mode"], "block")
        self.assertEqual(clipboard["source_anchor"], "B2")
        self.assertEqual(len(clipboard["cells"]), 3)

        paste_values = resolve_block_paste_values(96, 1, "E5", clipboard)

        self.assertEqual(set(paste_values), {(1, "E5"), (1, "E6"), (1, "F5")})
        self.assertEqual(paste_values[(1, "E5")]["condition"], "A")
        self.assertEqual(paste_values[(1, "E6")]["condition"], "B")
        self.assertEqual(paste_values[(1, "F5")]["condition"], "C")

    def test_block_clipboard_rejects_paste_outside_plate_bounds(self):
        model = self._model_with_values()
        clipboard = build_well_clipboard(
            model.layout_df,
            96,
            [(1, "B2"), (1, "B3"), (1, "C2")],
        )

        with self.assertRaises(ValueError):
            resolve_block_paste_values(96, 1, "H12", clipboard)

    def test_single_clipboard_keeps_existing_paste_shape(self):
        model = self._model_with_values()
        clipboard = build_well_clipboard(model.layout_df, 96, [(1, "B2")])

        self.assertEqual(clipboard["mode"], "single")
        self.assertEqual(clipboard["values"]["condition"], "A")


if __name__ == "__main__":
    unittest.main()
