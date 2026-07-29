from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from functions.main_hub.pipeline_submission import prepare_pipeline_submission


def _run(*, requires_two_sources: bool = False):
    return SimpleNamespace(
        import_module="two_source_import",
        requires_two_sources=requires_two_sources,
    )


def _plan(*stages: str, ready: bool = True):
    return SimpleNamespace(
        stages=stages,
        ready=ready,
        reason="Plan is not ready.",
    )


class PipelineSubmissionTests(unittest.TestCase):
    def test_non_import_plan_ignores_source_values(self):
        request = prepare_pipeline_submission(
            selected_run=_run(),
            pipeline_plan=_plan("plotting", "reporting"),
            confirmed=True,
            primary_source="/does/not/matter.xlsx",
            secondary_source=None,
            drive_source_files=(),
        )

        self.assertEqual(request.stages, ("plotting", "reporting"))
        self.assertEqual(request.source_files, ())
        self.assertFalse(request.copy_sources)

    def test_import_plan_distinguishes_drive_and_existing_raw_sources(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            drive_primary = root / "drive-primary.xlsx"
            drive_secondary = root / "drive-secondary.xlsx"
            raw_primary = root / "raw-primary.xlsx"
            drive_primary.touch()
            drive_secondary.touch()
            raw_primary.touch()

            drive_request = prepare_pipeline_submission(
                selected_run=_run(requires_two_sources=True),
                pipeline_plan=_plan("data_import", "df_transform"),
                confirmed=True,
                primary_source=str(drive_primary),
                secondary_source=str(drive_secondary),
                drive_source_files=(drive_primary, drive_secondary),
            )
            raw_request = prepare_pipeline_submission(
                selected_run=_run(),
                pipeline_plan=_plan("data_import"),
                confirmed=True,
                primary_source=str(raw_primary),
                secondary_source=None,
                drive_source_files=(drive_primary, drive_secondary),
            )

        self.assertTrue(drive_request.copy_sources)
        self.assertEqual(len(drive_request.source_files), 2)
        self.assertFalse(raw_request.copy_sources)
        self.assertEqual(raw_request.source_files[0].name, "raw-primary.xlsx")

    def test_submission_validation_preserves_error_priority(self):
        with self.assertRaisesRegex(ValueError, "Select an experiment"):
            prepare_pipeline_submission(
                selected_run=None,
                pipeline_plan=None,
                confirmed=False,
                primary_source=None,
                secondary_source=None,
                drive_source_files=(),
            )
        with self.assertRaisesRegex(ValueError, "Confirm the run"):
            prepare_pipeline_submission(
                selected_run=_run(),
                pipeline_plan=_plan("plotting"),
                confirmed=False,
                primary_source=None,
                secondary_source=None,
                drive_source_files=(),
            )
        with self.assertRaisesRegex(ValueError, "Plan is not ready"):
            prepare_pipeline_submission(
                selected_run=_run(),
                pipeline_plan=_plan("plotting", ready=False),
                confirmed=True,
                primary_source=None,
                secondary_source=None,
                drive_source_files=(),
            )

    def test_two_source_and_mixed_source_validation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            drive = root / "drive.xlsx"
            raw = root / "raw.xlsx"
            drive.touch()
            raw.touch()

            with self.assertRaisesRegex(ValueError, "needs both source roles"):
                prepare_pipeline_submission(
                    selected_run=_run(requires_two_sources=True),
                    pipeline_plan=_plan("data_import"),
                    confirmed=True,
                    primary_source=str(drive),
                    secondary_source=None,
                    drive_source_files=(drive,),
                )
            with self.assertRaisesRegex(ValueError, "either Drive sources"):
                prepare_pipeline_submission(
                    selected_run=_run(requires_two_sources=True),
                    pipeline_plan=_plan("data_import"),
                    confirmed=True,
                    primary_source=str(drive),
                    secondary_source=str(raw),
                    drive_source_files=(drive,),
                )


if __name__ == "__main__":
    unittest.main()
