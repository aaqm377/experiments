from __future__ import annotations

import unittest

from functions.main_hub.integrated_setup import (
    apply_well_values,
    create_setup_draft,
    propose_setup,
    selected_well_values,
)
from functions.main_hub.setup_actions import (
    ApplyWellValuesAction,
    ChangePlateTypeAction,
    ClearWellValuesAction,
    perform_clipboard_action,
    perform_layout_action,
)


def _draft():
    proposal = propose_setup(
        mode="new",
        run_date="260728",
        family="action_test",
        existing_runs=[],
    )
    return create_setup_draft(
        proposal,
        plate_format=6,
        num_plates=1,
    )


class SetupActionTests(unittest.TestCase):
    def test_apply_action_handles_custom_blank_and_missing_fields(self):
        custom = perform_layout_action(
            _draft(),
            ApplyWellValuesAction(
                plate=1,
                targets=((1, "A1"),),
                preset="custom",
                checked_fields=("condition", "replicate"),
                field_values={"condition": "sample", "replicate": "3"},
            ),
        )
        blank = perform_layout_action(
            _draft(),
            ApplyWellValuesAction(
                plate=1,
                targets=((1, "A1"),),
                preset="blank",
                checked_fields=(),
                field_values={},
            ),
        )

        self.assertEqual(
            selected_well_values(custom.draft, [(1, "A1")])["condition"],
            "sample",
        )
        self.assertEqual(
            selected_well_values(custom.draft, [(1, "A1")])["replicate"],
            3,
        )
        self.assertEqual(
            selected_well_values(blank.draft, [(1, "A1")])["condition"],
            "blank",
        )
        with self.assertRaisesRegex(ValueError, "Check at least one field"):
            perform_layout_action(
                _draft(),
                ApplyWellValuesAction(
                    plate=1,
                    targets=((1, "A1"),),
                    preset="custom",
                    checked_fields=(),
                    field_values={},
                ),
            )

    def test_plate_type_action_updates_draft_and_preserves_selection(self):
        result = perform_layout_action(
            _draft(),
            ChangePlateTypeAction(
                plate=1,
                plate_type="Readout",
                selected_targets=((1, "A1"), (1, "A2")),
            ),
        )

        self.assertEqual(result.draft.plate_types, ("Readout",))
        self.assertEqual(result.selected_wells, ("A1", "A2"))
        self.assertEqual(result.message, "Updated plate 1 to Readout.")

    def test_apply_and_clear_actions_return_updated_drafts(self):
        applied = perform_layout_action(
            _draft(),
            ApplyWellValuesAction(
                plate=1,
                targets=((1, "A1"), (1, "A2")),
                preset="custom",
                checked_fields=("condition",),
                field_values={"condition": "sample"},
            ),
        )
        cleared = perform_layout_action(
            applied.draft,
            ClearWellValuesAction(
                plate=1,
                targets=((1, "A1"),),
            ),
        )

        self.assertEqual(
            selected_well_values(applied.draft, [(1, "A1")])["condition"],
            "sample",
        )
        self.assertIsNone(
            selected_well_values(cleared.draft, [(1, "A1")])["condition"]
        )
        self.assertEqual(
            selected_well_values(cleared.draft, [(1, "A2")])["condition"],
            "sample",
        )
        self.assertIn("Applied values to 2 well(s)", applied.message)
        self.assertIn("Cleared 1 well(s)", cleared.message)

    def test_actions_validate_missing_draft_and_selection(self):
        with self.assertRaisesRegex(ValueError, "Create a setup draft"):
            perform_layout_action(
                None,
                ChangePlateTypeAction(
                    plate=1,
                    plate_type="Readout",
                    selected_targets=(),
                ),
            )
        with self.assertRaisesRegex(ValueError, "Select at least one well"):
            perform_layout_action(
                _draft(),
                ClearWellValuesAction(plate=1, targets=()),
            )

    def test_clipboard_actions_copy_and_paste_selected_wells(self):
        source = apply_well_values(
            _draft(),
            [(1, "A1")],
            {"condition": "copied"},
        )
        copied = perform_clipboard_action(
            source,
            action="copy",
            selected_wells=("A1",),
            plate=1,
            clipboard=None,
        )
        pasted = perform_clipboard_action(
            source,
            action="paste",
            selected_wells=("B2",),
            plate=1,
            clipboard=copied.clipboard,
        )

        self.assertIsNotNone(copied.clipboard)
        self.assertIn("Copied 1 well", copied.message)
        self.assertEqual(pasted.selected_wells, ("B2",))
        self.assertEqual(
            selected_well_values(pasted.draft, [(1, "B2")])["condition"],
            "copied",
        )
        self.assertIn("Pasted values into 1 well", pasted.message)

    def test_clipboard_actions_validate_draft_clipboard_and_targets(self):
        with self.assertRaisesRegex(ValueError, "Create a setup draft"):
            perform_clipboard_action(
                None,
                action="copy",
                selected_wells=("A1",),
                plate=1,
                clipboard=None,
            )
        with self.assertRaisesRegex(ValueError, "before pasting"):
            perform_clipboard_action(
                _draft(),
                action="paste",
                selected_wells=("A1",),
                plate=1,
                clipboard=None,
            )


if __name__ == "__main__":
    unittest.main()
