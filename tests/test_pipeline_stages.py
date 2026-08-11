from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import yaml

from functions.main_hub.controller import (
    build_selective_pipeline_plan,
    describe_run,
)
from functions.pipeline_stages import (
    inspect_pipeline_stages,
    load_pipeline_state,
    recommended_stages,
    record_stage_success,
    save_stage_cache,
)


class SelectivePipelineStageTests(unittest.TestCase):
    def _create_current_run(self, root: Path) -> tuple[Path, dict]:
        run = root / "260724_selective_r1"
        raw = run / "raw_data"
        results = run / "results"
        raw.mkdir(parents=True)
        results.mkdir()
        config = {
            "data_file": f"{run.name}.xlsx",
            "data_import": {
                "file": "platereader_timeseries",
                "params": {
                    "module_type": "extract_2_wavelengths_timeseries_data"
                },
            },
            "df_transform": {
                "file": "data_transform",
                "params": {
                    "module_type": "df_transform_data",
                    "plotting_label": {},
                },
            },
            "data_analysis": {
                "enabled": True,
                "scripts": [
                    {
                        "file": "stats",
                        "params": {"module_type": "run_stats"},
                    }
                ],
            },
            "plotting": {
                "file": "lum_graph",
                "params": {
                    "module_type": "plot_lum_graph",
                    "font_size": 10,
                },
            },
            "reporting": {"enabled": True},
        }
        (run / "master_config.yaml").write_text(
            yaml.safe_dump(config, sort_keys=False),
            encoding="utf-8",
        )
        (run / "template.xlsx").write_bytes(b"template")
        (run / "plate_setup.xlsx").write_bytes(b"plate")
        (raw / config["data_file"]).write_bytes(b"raw")

        state = load_pipeline_state(run)
        import_cache = save_stage_cache(run, "data_import", {"raw": "payload"})
        state = record_stage_success(
            run,
            config,
            state,
            "data_import",
            artifacts=(import_cache,),
        )
        transform_cache = save_stage_cache(
            run,
            "df_transform",
            {
                "grouped": "grouped",
                "df": "final",
                "norm_string": [],
                "wavelength_payload": [],
            },
        )
        final_data = results / "final_data.xlsx"
        final_data.write_bytes(b"final")
        state = record_stage_success(
            run,
            config,
            state,
            "df_transform",
            artifacts=(transform_cache, final_data),
        )
        analysis = results / "analysis.xlsx"
        analysis.write_bytes(b"analysis")
        state = record_stage_success(
            run,
            config,
            state,
            "data_analysis",
            artifacts=(analysis,),
        )
        plot = results / "plots" / "lum.svg"
        plot.parent.mkdir()
        plot.write_text("<svg/>", encoding="utf-8")
        state = record_stage_success(
            run,
            config,
            state,
            "plotting",
            artifacts=(plot,),
        )
        report = results / "experiment_hub.html"
        report.write_text("<h1>Hub</h1>", encoding="utf-8")
        record_stage_success(
            run,
            config,
            state,
            "reporting",
            artifacts=(report,),
        )
        return run, config

    def test_plotting_change_recommends_only_plotting_and_reporting(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run, config = self._create_current_run(Path(tmpdir))
            current = inspect_pipeline_stages(run, config)
            self.assertTrue(all(not status.stale for status in current))

            config["plotting"]["params"]["font_size"] = 14
            changed = inspect_pipeline_stages(run, config)
            states = {status.name: status for status in changed}

            self.assertFalse(states["data_import"].stale)
            self.assertFalse(states["df_transform"].stale)
            self.assertFalse(states["data_analysis"].stale)
            self.assertTrue(states["plotting"].stale)
            self.assertTrue(states["reporting"].stale)
            self.assertEqual(
                recommended_stages(changed, config),
                ("plotting", "reporting"),
            )
            (run / "master_config.yaml").write_text(
                yaml.safe_dump(config, sort_keys=False),
                encoding="utf-8",
            )
            plan = build_selective_pipeline_plan(
                describe_run(run),
                use_recommendation=True,
            )
            self.assertTrue(plan.ready)
            self.assertEqual(plan.stages, ("plotting", "reporting"))

    def test_transform_change_marks_only_its_real_downstream_consumers(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run, config = self._create_current_run(Path(tmpdir))
            config["df_transform"]["params"]["new_limit"] = 5

            changed = inspect_pipeline_stages(run, config)
            states = {status.name: status for status in changed}

            self.assertFalse(states["data_import"].stale)
            self.assertTrue(states["df_transform"].stale)
            self.assertTrue(states["data_analysis"].stale)
            self.assertTrue(states["plotting"].stale)
            self.assertTrue(states["reporting"].stale)
            self.assertEqual(
                recommended_stages(changed, config),
                (
                    "df_transform",
                    "data_analysis",
                    "plotting",
                    "reporting",
                ),
            )

    def test_missing_transform_cache_blocks_analysis_and_plotting_only(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run, config = self._create_current_run(Path(tmpdir))
            (
                run
                / "results"
                / ".pipeline_cache"
                / "transform_state.pkl"
            ).unlink()

            statuses = inspect_pipeline_stages(run, config)
            states = {status.name: status for status in statuses}

            self.assertFalse(states["data_analysis"].ready)
            self.assertFalse(states["plotting"].ready)
            self.assertIn("cache", states["plotting"].reason.lower())
            report_plan = build_selective_pipeline_plan(
                describe_run(run),
                stage="reporting",
                include_downstream=False,
            )
            self.assertTrue(report_plan.ready)
            plotting_plan = build_selective_pipeline_plan(
                describe_run(run),
                stage="plotting",
                include_downstream=False,
            )
            self.assertFalse(plotting_plan.ready)

    def test_selected_drive_workbook_unblocks_import_preflight(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run, _config = self._create_current_run(Path(tmpdir))
            (run / "raw_data" / f"{run.name}.xlsx").unlink()

            blocked = build_selective_pipeline_plan(
                describe_run(run),
                stage="data_import",
                include_downstream=True,
            )
            queued_drive_source = build_selective_pipeline_plan(
                describe_run(run),
                stage="data_import",
                include_downstream=True,
                pending_import_file_count=1,
            )

            self.assertFalse(blocked.ready)
            self.assertIn("raw workbook", blocked.reason)
            self.assertTrue(queued_drive_source.ready)
            self.assertEqual(
                queued_drive_source.stages,
                (
                    "data_import",
                    "df_transform",
                    "data_analysis",
                    "plotting",
                    "reporting",
                ),
            )


if __name__ == "__main__":
    unittest.main()
