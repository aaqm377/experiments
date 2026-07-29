from __future__ import annotations

import unittest
from types import SimpleNamespace

from functions.main_hub.integrated_setup import create_setup_draft, propose_setup
from functions.main_hub.setup_session import (
    add_setup_plate,
    initialize_setup,
    prepare_setup_save,
    remove_selected_setup_plate,
)


def _proposal():
    return propose_setup(
        mode="new",
        run_date="260728",
        family="session_test",
        existing_runs=[],
    )


def _draft():
    return create_setup_draft(
        _proposal(),
        plate_format=6,
        num_plates=1,
    )


class SetupSessionTests(unittest.TestCase):
    def test_new_setup_initialization_returns_draft_config_and_message(self):
        result = initialize_setup(
            mode="new",
            edit_source=None,
            proposal=_proposal(),
            plate_format=6,
            plate_count=2,
            default_plate_type="Readout",
        )

        self.assertEqual(result.draft.num_plates, 2)
        self.assertEqual(result.draft.plate_types, ("Readout", "Readout"))
        self.assertEqual(result.config_text, "")
        self.assertIn("for setup", result.message)

    def test_initialization_requires_mode_specific_source(self):
        with self.assertRaisesRegex(ValueError, "Resolve the setup details"):
            initialize_setup(
                mode="new",
                edit_source=None,
                proposal=None,
                plate_format=6,
                plate_count=1,
                default_plate_type="Exposure",
            )
        with self.assertRaisesRegex(ValueError, "Choose a current run"):
            initialize_setup(
                mode="edit",
                edit_source=None,
                proposal=None,
                plate_format=6,
                plate_count=1,
                default_plate_type="Exposure",
            )

    def test_add_and_remove_plate_return_selection_and_messages(self):
        added = add_setup_plate(_draft(), plate_type="Readout")
        removed = remove_selected_setup_plate(added.draft, plate=1)

        self.assertEqual(added.draft.num_plates, 2)
        self.assertEqual(added.selected_plate, 2)
        self.assertIn("Added blank Plate 2", added.message)
        self.assertEqual(removed.draft.num_plates, 1)
        self.assertEqual(removed.selected_plate, 1)
        self.assertIn("later plates were renumbered", removed.message)

    def test_resize_requires_draft_and_retains_one_plate(self):
        with self.assertRaisesRegex(ValueError, "Create or load"):
            add_setup_plate(None, plate_type="Exposure")
        with self.assertRaisesRegex(ValueError, "at least one plate"):
            remove_selected_setup_plate(_draft(), plate=1)

    def test_save_review_validation_and_edit_parameters(self):
        draft = _draft()
        preview = SimpleNamespace(draft_fingerprint=draft.fingerprint)
        create_spec = prepare_setup_save(
            draft=draft,
            workbook_preview=preview,
            confirmed=True,
            overwrite_name="",
            edit_config_draft=None,
            edit_config_text="",
        )
        edit_draft = type(draft)(
            experiment_name=draft.experiment_name,
            mode="edit",
            source_path=draft.source_path,
            plate_format=draft.plate_format,
            plate_types=draft.plate_types,
            records=draft.records,
        )
        edit_preview = SimpleNamespace(
            draft_fingerprint=edit_draft.fingerprint
        )
        edit_spec = prepare_setup_save(
            draft=edit_draft,
            workbook_preview=edit_preview,
            confirmed=True,
            overwrite_name=edit_draft.experiment_name,
            edit_config_draft=SimpleNamespace(valid=True),
            edit_config_text="data_file: test.xlsx\n",
        )

        self.assertFalse(create_spec.overwrite_existing)
        self.assertIsNone(create_spec.master_config_text)
        self.assertTrue(edit_spec.overwrite_existing)
        self.assertIn("data_file", edit_spec.master_config_text)

    def test_save_validation_preserves_preview_confirmation_and_edit_errors(self):
        draft = _draft()
        with self.assertRaisesRegex(ValueError, "Generate and review"):
            prepare_setup_save(
                draft=draft,
                workbook_preview=None,
                confirmed=False,
                overwrite_name="",
                edit_config_draft=None,
                edit_config_text="",
            )
        stale = SimpleNamespace(draft_fingerprint="stale")
        with self.assertRaisesRegex(ValueError, "changed after preview"):
            prepare_setup_save(
                draft=draft,
                workbook_preview=stale,
                confirmed=True,
                overwrite_name="",
                edit_config_draft=None,
                edit_config_text="",
            )


if __name__ == "__main__":
    unittest.main()
