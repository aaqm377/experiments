from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.experiment_records.legacy_replot import (
    audit_legacy_run,
    discover_documented_no_svg_runs,
    run_legacy_replot,
)


class ExperimentRecordLegacyReplotTests(unittest.TestCase):
    def _run(self, root: Path, run_id: str = "250701_test_r1") -> Path:
        run = root / "experiment_data" / run_id
        (run / "raw_data").mkdir(parents=True)
        (run / "results").mkdir()
        (run / f"{run_id}.md").write_text(
            "---\n"
            + yaml.safe_dump({"local_run": run_id}, sort_keys=False)
            + "---\n\n# Test\n",
            encoding="utf-8",
        )
        (run / "plate_setup.xlsx").write_bytes(b"plate")
        (run / "template.xlsx").write_bytes(b"template")
        (run / "raw_data" / f"{run_id}.xlsx").write_bytes(b"raw")
        config = {
            "data_file": f"{run_id}.xlsx",
            "data_import": {
                "file": "platereader_snap",
                "params": {"module_type": "extract_2_wavelengths_snap_data"},
            },
            "df_transform": {
                "file": "data_transform",
                "params": {"module_type": "df_transform_data"},
            },
            "plotting": {
                "file": "bar_graph",
                "params": {
                    "module_type": "plot_bar_graph",
                    "bar_plot": {"yaxis": "linear"},
                },
            },
        }
        (run / "master_config.yaml").write_text(
            yaml.safe_dump(config, sort_keys=False),
            encoding="utf-8",
        )
        return run

    def test_audit_verifies_config_setup_inputs_and_modules(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._run(Path(tmpdir))

            audit = audit_legacy_run(run)

            self.assertTrue(audit.ready)
            self.assertEqual(audit.configured_axis_scale, "linear")
            self.assertEqual(audit.data_file, f"{run.name}.xlsx")
            self.assertEqual(dict(audit.step_files)["plotting"], "bar_graph")
            self.assertEqual(len(audit.raw_files), 1)

    def test_discovery_and_audit_reject_missing_inputs(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run = self._run(root)
            (run / "raw_data" / f"{run.name}.xlsx").unlink()

            discovered = discover_documented_no_svg_runs(
                root / "experiment_data"
            )
            audit = audit_legacy_run(run)

            self.assertEqual(discovered, (run.resolve(),))
            self.assertFalse(audit.ready)
            self.assertTrue(
                any("configured raw data file" in issue for issue in audit.issues)
            )

    def test_successful_replot_copies_only_svg_and_provenance(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            repository = root / "repo"
            repository.mkdir()
            (repository / "master_main.py").write_text(
                "# temporary test entry point\n",
                encoding="utf-8",
            )
            run = self._run(root)
            prior_pdf = run / "results" / "bar_graphs.pdf"
            prior_pdf.write_bytes(b"legacy pdf")
            original_config = (run / "master_config.yaml").read_bytes()
            audit = audit_legacy_run(run)

            def fake_run(command, **kwargs):
                if command[:3] == ["git", "rev-parse", "HEAD"]:
                    return subprocess.CompletedProcess(
                        command,
                        0,
                        stdout="abc123\n",
                        stderr="",
                    )
                temporary_run = Path(command[command.index("--folder") + 1])
                svg = (
                    temporary_run
                    / "results"
                    / "svg"
                    / "bar_plot"
                    / "01_test.svg"
                )
                svg.parent.mkdir(parents=True)
                svg.write_text("<svg>test</svg>", encoding="utf-8")
                return subprocess.CompletedProcess(
                    command,
                    0,
                    stdout="pipeline complete\n",
                    stderr="",
                )

            with patch(
                "functions.experiment_records.legacy_replot.subprocess.run",
                side_effect=fake_run,
            ):
                result = run_legacy_replot(
                    audit,
                    repository_root=repository,
                )

            self.assertEqual(result.svg_count, 1)
            self.assertEqual(prior_pdf.read_bytes(), b"legacy pdf")
            self.assertEqual(
                (run / "master_config.yaml").read_bytes(),
                original_config,
            )
            provenance = yaml.safe_load(
                result.audit_path.read_text(encoding="utf-8")
            )
            self.assertFalse(
                provenance["execution"]["master_config_changed"]
            )
            self.assertFalse(
                provenance["execution"]["prior_results_overwritten"]
            )
            self.assertIn("pipeline complete", result.log_path.read_text())


if __name__ == "__main__":
    unittest.main()
