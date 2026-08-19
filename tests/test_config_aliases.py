from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys
from unittest.mock import patch

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))

from master_main import _register_plot_iteration_baseline, load_config
from functions.main_hub.plot_iterations import PlotIterationError


class ConfigAliasTests(unittest.TestCase):
    def test_load_config_adds_inducer_aliases_for_parameter_keys(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run_dir = Path(tmpdir)
            config_path = run_dir / "master_config.yaml"
            config_path.write_text(
                yaml.safe_dump(
                    {
                        "df_transform": {
                            "plotting_label": {
                                "condition": True,
                                "parameter_1": True,
                                "parameter_1_value": True,
                            }
                        },
                        "plotting": {
                            "params": {
                                "color_mapping": {
                                    "gradient_by": "parameter_1",
                                }
                            }
                        },
                    },
                    sort_keys=False,
                )
            )

            config = load_config(run_dir)

            self.assertIn("parameter_1", config["df_transform"]["plotting_label"])
            self.assertIn("inducer_1", config["df_transform"]["plotting_label"])
            self.assertTrue(config["df_transform"]["plotting_label"]["inducer_1"])
            self.assertIn("parameter_1_value", config["df_transform"]["plotting_label"])
            self.assertIn("inducer_1_value", config["df_transform"]["plotting_label"])
            self.assertEqual(config["plotting"]["params"]["color_mapping"]["gradient_by"], "parameter_1")

    def test_plotting_completion_registers_a_baseline_without_failing_legacy_output(self):
        with patch(
            "functions.main_hub.plot_iterations.register_plot_iteration_baseline",
            return_value=type("Catalog", (), {"current_baseline_id": "b-new"})(),
        ):
            self.assertEqual(_register_plot_iteration_baseline("/tmp/example-run"), "b-new")

        with patch(
            "functions.main_hub.plot_iterations.register_plot_iteration_baseline",
            side_effect=PlotIterationError("has no visible plot_index.json files"),
        ):
            self.assertIsNone(_register_plot_iteration_baseline("/tmp/legacy-run"))


if __name__ == "__main__":
    unittest.main()
