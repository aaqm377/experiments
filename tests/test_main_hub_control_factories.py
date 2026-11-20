from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from functions.main_hub.integrated_setup import (
    apply_well_values,
    create_setup_draft,
    propose_setup,
)
from functions.main_hub.views.process_controls import (
    build_process_controls,
    build_selected_job_controls,
)
from functions.main_hub.views.setup_plate import (
    build_plate_selector,
    build_setup_plate_widgets,
)
from functions.main_hub.views.setup_review import build_setup_review_widgets, build_setup_save_button
from functions.main_hub.views.setup_start import build_setup_start_widgets


class MainHubControlFactoryTests(unittest.TestCase):
    def test_process_controls_choose_two_drive_sources_when_required(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            first = root / "first_OD600.xlsx"
            second = root / "second.xlsx"
            run = SimpleNamespace(
                raw_files=(),
                requires_two_sources=True,
            )
            controls = build_process_controls((first, second), run)

        self.assertEqual(controls.primary_source.value, str(first))
        self.assertEqual(controls.secondary_source.value, str(second))
        self.assertEqual(controls.execution_mode.value, "recommended")
        self.assertEqual(controls.stage_selector.value, "plotting")

    def test_process_controls_leave_unlabeled_two_source_roles_empty(self):
        run = SimpleNamespace(raw_files=(), requires_two_sources=True)
        controls = build_process_controls((Path("first.xlsx"), Path("second.xlsx")), run)
        self.assertIsNone(controls.primary_source.value)
        self.assertIsNone(controls.secondary_source.value)

    def test_selected_job_controls_retain_active_selection(self):
        jobs = (
            SimpleNamespace(
                id="job-1",
                queued_at="2026-07-28",
                run_name="run",
                status="running",
            ),
            SimpleNamespace(
                id="job-2",
                queued_at="2026-07-28",
                run_name="run",
                status="completed",
            ),
        )

        controls = build_selected_job_controls(
            jobs,
            requested_job_id="job-1",
            on_change=lambda value: None,
        )

        self.assertEqual(controls.selected_job.id, "job-1")
        self.assertEqual(controls.selector.value, "job-1")
        self.assertNotIn("data-disabled='true'", controls.cancel.text)

    def test_setup_start_controls_filter_clone_and_edit_sources(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            clone_only = root / "260728_clone_r1"
            editable = root / "260728_edit_r1"
            clone_only.mkdir()
            editable.mkdir()
            (clone_only / "gen_template_info.yaml").touch()
            (editable / "gen_template_info.yaml").touch()
            (editable / "master_config.yaml").touch()
            records = (
                SimpleNamespace(name=clone_only.name, path=clone_only),
                SimpleNamespace(name=editable.name, path=editable),
            )

            controls = build_setup_start_widgets(
                mode="edit",
                run_records=records,
            )

        self.assertEqual(controls.edit_source.value, str(editable))
        self.assertIn("Load run for editing", controls.initialize.text)
        self.assertIn("data-disabled='true'", controls.family.text)

    def test_setup_plate_controls_retain_only_valid_selection(self):
        proposal = propose_setup(
            mode="new",
            run_date="260728",
            family="plate_controls",
            existing_runs=[],
        )
        draft = create_setup_draft(
            proposal,
            plate_format=6,
            num_plates=1,
        )
        draft = apply_well_values(draft, [(1, "A1")], {"replicate": 2})
        controls = build_setup_plate_widgets(
            draft=draft,
            plate=1,
            selected_wells=("A1", "Z9"),
        )

        self.assertEqual(controls.grid.selected_wells, ["A1"])
        a1 = next(cell for cell in controls.grid.cells if cell["well"] == "A1")
        self.assertEqual(a1["text"].splitlines()[-1], "Rep2")
        self.assertEqual(controls.plate_type.value, "Exposure")
        self.assertIn("Update plate type", controls.apply_plate_type.text)

    def test_plate_selector_bounds_stale_selected_plate(self):
        draft = SimpleNamespace(
            num_plates=2,
            plate_types=("Exposure", "Readout"),
        )

        selector = build_plate_selector(
            draft=draft,
            requested_plate=9,
            on_change=lambda value: None,
        )

        self.assertEqual(selector.value, 2)

    def test_setup_review_controls_require_run_name_only_for_edit(self):
        controls = build_setup_review_widgets(
            SimpleNamespace(mode="edit", experiment_name="260728_edit_r1")
        )

        self.assertIn("authorize overwrite", controls.overwrite_name.text)
        self.assertEqual(build_setup_save_button().value, 0)


if __name__ == "__main__":
    unittest.main()
