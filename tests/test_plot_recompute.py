from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import yaml

from functions.main_hub.plot_recompute import (
    build_plot_recompute_draft,
    list_plot_recompute_targets,
    plot_recompute_params_yaml,
    select_plot_recompute_target,
)


class PlotRecomputeTests(unittest.TestCase):
    def _run(self, root: Path) -> Path:
        run = root / "260818_recompute_r1"
        run.mkdir()
        config = {
            "data_file": "260818_recompute_r1.xlsx",
            "data_import": {"file": "platereader_timeseries", "params": {"module_type": "extract_2_wavelengths_timeseries_data"}},
            "df_transform": {"file": "df_transform", "params": {"module_type": "df_transform_timeseries", "normalization": "init", "aggregate": "mean"}},
            "data_analysis": {"enabled": True, "scripts": [{"file": "curve_fit", "params": {"module_type": "analyze_curve_fit", "fit_family": "linear"}}]},
            "plotting": {"file": "line_graph", "params": {"module_type": "plot_line_graph"}},
            "reporting": {"enabled": True},
        }
        (run / "master_config.yaml").write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        return run

    def test_targets_expose_transform_and_curve_fit_boundaries(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._run(Path(tmpdir))
            targets = list_plot_recompute_targets(run)

            self.assertEqual([target.id for target in targets], ["normalization", "aggregation", "fit_model"])
            self.assertEqual(select_plot_recompute_target(run, "fit_model").stage, "data_analysis")

    def test_transform_draft_replaces_only_transform_params(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._run(Path(tmpdir))
            target = select_plot_recompute_target(run, "normalization")
            params = yaml.safe_load(plot_recompute_params_yaml(run, target))
            params["normalization"] = "max"

            draft = build_plot_recompute_draft(run, target, yaml.safe_dump(params, sort_keys=False))

            self.assertIn("normalization: max", draft.config_text)
            self.assertIn("df_transform", draft.diff_text)
            self.assertNotIn("fit_family: linear\n+fit_family", draft.config_text)
            self.assertEqual(draft.provenance["control"], "normalization")

    def test_fit_model_draft_leaves_transform_params_unchanged(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._run(Path(tmpdir))
            target = select_plot_recompute_target(run, "fit_model")
            params = yaml.safe_load(plot_recompute_params_yaml(run, target))
            params["fit_family"] = "hill"

            draft = build_plot_recompute_draft(run, target, yaml.safe_dump(params, sort_keys=False))

            parsed = yaml.safe_load(draft.config_text)
            self.assertEqual(parsed["data_analysis"]["scripts"][0]["params"]["fit_family"], "hill")
            self.assertEqual(parsed["df_transform"]["params"]["normalization"], "init")
            self.assertEqual(draft.provenance["responsible_stage"], "data_analysis")


if __name__ == "__main__":
    unittest.main()
