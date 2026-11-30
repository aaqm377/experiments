from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import yaml

from functions.main_hub.plot_iterations import (
    PlotIterationError,
    activate_plot_iteration,
    compare_plot_iterations,
    inspect_plot_iterations,
    mark_canonical_svg_materialized,
    register_plot_iteration_baseline,
    save_plot_iteration,
)


class PlotIterationTests(unittest.TestCase):
    def _create_run(self, root: Path) -> Path:
        run = root / "260817_plot_iterations_r1"
        index_folder = run / "results" / "svg" / "lum_graphs"
        index_folder.mkdir(parents=True)
        (run / "master_config.yaml").write_text(
            yaml.safe_dump({"plotting": {"params": {"output_stem": "lum_graphs"}}}),
            encoding="utf-8",
        )
        (run / "results" / "lum_graphs.pdf").write_bytes(b"pdf")
        (index_folder / "plot_index.json").write_text(
            json.dumps(
                {
                    "version": 1,
                    "output_stem": "lum_graphs",
                    "pdf_relative_path": "lum_graphs.pdf",
                    "producer": {"stage": "plotting", "module": "lum_graph"},
                    "plots": [
                        {
                            "key": "01_intensity_per_condition_linear_y",
                            "page": 1,
                            "title": "Intensity per Condition - Linear Y",
                            "svg_relative_path": "svg/lum_graphs/01_intensity_per_condition_linear_y.svg",
                        }
                    ],
                }
            )
            + "\n",
            encoding="utf-8",
        )
        return run

    @staticmethod
    def _svg(label: str = "iteration") -> str:
        return f'<svg xmlns="http://www.w3.org/2000/svg"><text>{label}</text></svg>'

    def test_existing_index_derives_v0_without_writing_or_bulk_svg(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))

            catalog = inspect_plot_iterations(run)

            self.assertFalse(catalog.persisted)
            self.assertFalse(catalog.index_path.exists())
            plot = catalog.plot("lum_graphs", "01_intensity_per_condition_linear_y")
            self.assertEqual(plot.active_iteration, "v0")
            self.assertEqual(plot.iterations[0].kind, "canonical")
            self.assertEqual(plot.iterations[0].label, "v0 · Intensity per Condition - Linear Y · active")
            self.assertIsNone(plot.iterations[0].svg_path)
            self.assertFalse(list((run / "results" / "svg").rglob("*.svg")))

    def test_register_persists_v0_and_detects_on_demand_svg(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            svg_path = run / "results" / "svg" / "lum_graphs" / "01_intensity_per_condition_linear_y.svg"
            svg_path.write_text(self._svg("canonical"), encoding="utf-8")

            catalog = register_plot_iteration_baseline(run)

            self.assertTrue(catalog.persisted)
            v0 = catalog.plot("lum_graphs", "01_intensity_per_condition_linear_y").iterations[0]
            self.assertEqual(v0.iteration, "v0")
            self.assertEqual(v0.svg_path, svg_path.resolve())

    def test_mark_materialized_rejects_missing_svg_and_updates_registry(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            register_plot_iteration_baseline(run)
            with self.assertRaisesRegex(PlotIterationError, "has not been generated"):
                mark_canonical_svg_materialized(
                    run, "lum_graphs", "01_intensity_per_condition_linear_y"
                )
            svg_path = run / "results" / "svg" / "lum_graphs" / "01_intensity_per_condition_linear_y.svg"
            svg_path.write_text(self._svg("canonical"), encoding="utf-8")

            catalog = mark_canonical_svg_materialized(
                run, "lum_graphs", "01_intensity_per_condition_linear_y"
            )

            self.assertEqual(
                catalog.plot("lum_graphs", "01_intensity_per_condition_linear_y").iterations[0].svg_path,
                svg_path.resolve(),
            )

    def test_saves_immutable_incrementing_iterations_and_sidecars(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            first = save_plot_iteration(
                run,
                "lum_graphs",
                "01_intensity_per_condition_linear_y",
                svg=self._svg("one"),
                overrides={"ylim": "auto"},
                renderer={"name": "matplotlib", "version": "3.x"},
            )
            second = save_plot_iteration(
                run,
                "lum_graphs",
                "01_intensity_per_condition_linear_y",
                svg=self._svg("two"),
                overrides={"title": "Updated"},
                renderer={"name": "matplotlib", "version": "3.x"},
                title="Updated",
            )

            self.assertEqual((first.iteration, second.iteration), ("v1", "v2"))
            self.assertEqual(second.label, "v2 · Updated · active")
            self.assertTrue(first.artifact_path.is_file())
            self.assertTrue(first.sidecar_path.is_file())
            self.assertEqual(first.artifact_path.read_text(encoding="utf-8"), self._svg("one"))
            sidecar = json.loads(first.sidecar_path.read_text(encoding="utf-8"))
            self.assertEqual(sidecar["parent"], "v0")
            self.assertEqual(sidecar["overrides"], {"ylim": "auto"})
            second_sidecar = json.loads(second.sidecar_path.read_text(encoding="utf-8"))
            self.assertEqual(second_sidecar["parent"], "v1")
            catalog = inspect_plot_iterations(run)
            entry = catalog.plot("lum_graphs", "01_intensity_per_condition_linear_y")
            self.assertEqual(entry.active_iteration, "v2")
            self.assertEqual([item.iteration for item in entry.iterations], ["v0", "v1", "v2"])

    def test_active_pointer_can_restore_older_iteration_without_mutating_artifact(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            first = save_plot_iteration(
                run,
                "lum_graphs",
                "01_intensity_per_condition_linear_y",
                svg=self._svg("one"),
                overrides={},
                renderer={"name": "matplotlib"},
            )
            second = save_plot_iteration(
                run,
                "lum_graphs",
                "01_intensity_per_condition_linear_y",
                svg=self._svg("two"),
                overrides={},
                renderer={"name": "matplotlib"},
            )
            before = first.artifact_path.read_bytes()

            catalog = activate_plot_iteration(
                run,
                "lum_graphs",
                "01_intensity_per_condition_linear_y",
                first.baseline_id,
                "v1",
            )
            comparison = compare_plot_iterations(
                run,
                "lum_graphs",
                "01_intensity_per_condition_linear_y",
                second.baseline_id,
                "v2",
            )

            entry = catalog.plot("lum_graphs", "01_intensity_per_condition_linear_y")
            self.assertEqual(entry.active_iteration, "v1")
            self.assertEqual(first.artifact_path.read_bytes(), before)
            self.assertEqual(comparison.active.iteration, "v1")
            self.assertEqual(comparison.selected.iteration, "v2")

    def test_new_baseline_marks_old_iteration_stale_and_resets_active_to_v0(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            old = save_plot_iteration(
                run,
                "lum_graphs",
                "01_intensity_per_condition_linear_y",
                svg=self._svg("old"),
                overrides={},
                renderer={"name": "matplotlib"},
            )
            config_path = run / "master_config.yaml"
            config_path.write_text(
                yaml.safe_dump({"plotting": {"params": {"output_stem": "lum_graphs", "ylim": "auto"}}}),
                encoding="utf-8",
            )

            catalog = register_plot_iteration_baseline(run)

            entry = catalog.plot("lum_graphs", "01_intensity_per_condition_linear_y")
            self.assertNotEqual(catalog.current_baseline_id, old.baseline_id)
            self.assertEqual(entry.active_iteration, "v0")
            self.assertTrue(entry.find(old.baseline_id, "v1").stale)
            self.assertFalse(entry.find(catalog.current_baseline_id, "v0").stale)

    def test_rejects_invalid_svg_and_path_like_plot_key(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            with self.assertRaisesRegex(PlotIterationError, "valid SVG"):
                save_plot_iteration(
                    run,
                    "lum_graphs",
                    "01_intensity_per_condition_linear_y",
                    svg="not svg",
                    overrides={},
                    renderer={"name": "matplotlib"},
                )
            with self.assertRaisesRegex(PlotIterationError, "plot_key"):
                save_plot_iteration(
                    run,
                    "lum_graphs",
                    "../outside",
                    svg=self._svg(),
                    overrides={},
                    renderer={"name": "matplotlib"},
                )


if __name__ == "__main__":
    unittest.main()
