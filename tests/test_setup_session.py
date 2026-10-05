from __future__ import annotations

import unittest
import tempfile
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch

from functions.main_hub.condition_planning import write_condition_plan_to_note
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

    def test_clone_and_edit_initialization_refill_saved_condition_plan(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            source = Path(tmpdir) / "260701_plan_test_r1"
            source.mkdir()
            note = source / f"{source.name}.md"
            note.write_text("# Run\n\n## Plate setup\n", encoding="utf-8")
            write_condition_plan_to_note(
                note,
                [{"Condition": "induced", "Reporter": "RFP"}],
            )
            base = _draft()
            cloned = type(base)(
                experiment_name="260702_plan_test_r2",
                mode="clone",
                source_path=source,
                plate_format=base.plate_format,
                plate_types=base.plate_types,
                records=base.records,
            )
            edited = type(base)(
                experiment_name=source.name,
                mode="edit",
                source_path=source,
                plate_format=base.plate_format,
                plate_types=base.plate_types,
                records=base.records,
            )
            with patch(
                "functions.main_hub.setup_session.create_setup_draft",
                return_value=cloned,
            ):
                clone_result = initialize_setup(
                    mode="clone",
                    edit_source=None,
                    proposal=SimpleNamespace(),
                    plate_format=6,
                    plate_count=1,
                    default_plate_type="Exposure",
                )
            with patch(
                "functions.main_hub.setup_session.load_existing_setup_draft",
                return_value=edited,
            ), patch(
                "functions.main_hub.setup_session.load_existing_master_config",
                return_value="data_file: 260701_plan_test_r1.xlsx\n",
            ):
                edit_result = initialize_setup(
                    mode="edit",
                    edit_source=str(source),
                    proposal=None,
                    plate_format=6,
                    plate_count=1,
                    default_plate_type="Exposure",
                )

            for result in (clone_result, edit_result):
                self.assertEqual(result.condition_plan_rows[0]["Condition"], "induced")
                self.assertEqual(result.condition_plan_rows[0]["Reporter"], "RFP")
                self.assertEqual(len(result.condition_plan_rows), 6)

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
            new_config_draft=SimpleNamespace(valid=True),
            new_config_text="data_file: session.xlsx\n",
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
        self.assertEqual(create_spec.master_config_text, "data_file: session.xlsx\n")
        self.assertTrue(edit_spec.overwrite_existing)
        self.assertIn("data_file", edit_spec.master_config_text)

    def test_new_save_requires_valid_yaml(self):
        draft = _draft()
        for config in (None, SimpleNamespace(valid=False)):
            with self.subTest(config=config):
                with self.assertRaisesRegex(ValueError, "Build and validate"):
                    prepare_setup_save(
                        draft=draft,
                        workbook_preview=SimpleNamespace(draft_fingerprint=draft.fingerprint),
                        confirmed=True,
                        overwrite_name="",
                        edit_config_draft=None,
                        edit_config_text="",
                        new_config_draft=config,
                    )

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
