from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import yaml
from openpyxl import Workbook
from openpyxl.styles import PatternFill

from functions.main_hub.run_artifacts import describe_run_artifacts
from functions.main_hub.plot_previews import (
    list_plot_previews,
    prepare_plot_previews,
)
from functions.main_hub.plot_workspace import SvgPlotDownload


class RunArtifactsTests(unittest.TestCase):
    def test_native_artifact_state_preserves_plate_grid_colors_and_contrast(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260819_plate_grid_r1"
            run.mkdir()
            workbook = Workbook()
            worksheet = workbook.active
            worksheet.title = "Readout"
            worksheet.cell(1, 2, "Readout plate")
            worksheet.cell(2, 2, 1)
            worksheet.cell(2, 3, 2)
            worksheet.cell(3, 1, "A")
            worksheet.cell(4, 1, "B")
            worksheet.cell(3, 2, "sample")
            worksheet.cell(3, 2).fill = PatternFill("solid", fgColor="FF112233")
            worksheet.cell(4, 3, "control")
            worksheet.cell(4, 3).fill = PatternFill("solid", fgColor="FFE6F4EA")
            workbook.save(run / "plate_setup.xlsx")

            state = describe_run_artifacts(run)

            plate = state.plate_setup["sheets"][0]
            self.assertEqual(plate["title"], "Readout plate")
            self.assertEqual(plate["rows"][0]["cells"][0]["well"], "A1")
            self.assertEqual(plate["rows"][0]["cells"][0]["fill_color"], "#112233")
            self.assertEqual(plate["rows"][0]["cells"][0]["text_color"], "#FFFFFF")
            self.assertEqual(plate["rows"][1]["cells"][1]["fill_color"], "#E6F4EA")
            self.assertEqual(plate["rows"][1]["cells"][1]["text_color"], "#182124")

    def test_native_artifact_state_reads_persisted_data_without_html_export(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260818_native_hub_r1"
            results = run / "results"
            results.mkdir(parents=True)
            config = {
                "data_import": {
                    "file": "platereader_timeseries",
                    "params": {"module_type": "extract_timeseries"},
                },
                "df_transform": {
                    "file": "data_transform",
                    "params": {"module_type": "transform_data"},
                },
                "data_analysis": {"enabled": False, "scripts": []},
                "plotting": {
                    "file": "lum_graph",
                    "params": {"module_type": "plot_lum_graph"},
                },
            }
            (run / "master_config.yaml").write_text(
                yaml.safe_dump(config, sort_keys=False), encoding="utf-8"
            )
            (results / "run_manifest.json").write_text(
                json.dumps({"status": "completed", "attempt": "attempt-1"}),
                encoding="utf-8",
            )
            pd.DataFrame({"time": [0.0, 1.0], "signal": [10, 12]}).to_excel(
                results / "final_data.xlsx", index=False
            )
            (results / "lum_graphs.pdf").write_bytes(b"%PDF-1.4\n%%EOF\n")

            state = describe_run_artifacts(run, plot_count=3)

            self.assertEqual(state.run.name, run.name)
            self.assertEqual(state.plot_count, 3)
            self.assertEqual(state.pipeline["plotting"], "lum_graph.plot_lum_graph")
            self.assertEqual(len(state.datasets), 1)
            self.assertEqual(state.datasets[0].section, "final")
            self.assertEqual(state.datasets[0].rows[0]["signal"], 10)
            self.assertIn("plotting.params.module_type", [
                row["path"] for row in state.config_table["rows"]
            ])
            self.assertIn("results/lum_graphs.pdf", [
                artifact.label for artifact in state.artifacts
            ])
            self.assertFalse((results / "experiment_hub.html").exists())

    def test_gallery_uses_cached_pdf_preview_without_creating_an_svg(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260818_gallery_r1"
            index_folder = run / "results" / "svg" / "lum_graphs"
            index_folder.mkdir(parents=True)
            index_path = index_folder / "plot_index.json"
            index_path.write_text(
                json.dumps(
                    {
                        "output_stem": "lum_graphs",
                        "pdf_relative_path": "lum_graphs.pdf",
                        "plots": [
                            {
                                "key": "01_signal",
                                "title": "Signal",
                                "page": 1,
                                "svg_relative_path": "svg/lum_graphs/01_signal.svg",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            preview_path = (
                index_folder
                / ".plot_previews"
                / "lum_graphs"
                / "0001.jpg"
            )
            preview_path.parent.mkdir(parents=True)
            preview_path.write_bytes(b"thumbnail")
            plot = SvgPlotDownload(
                id="lum_graphs:01_signal",
                key="01_signal",
                title="Signal",
                page=1,
                output_stem="lum_graphs",
                svg_path=index_folder / "01_signal.svg",
                index_path=index_path,
            )

            preview = list_plot_previews(run, (plot,))[0]

            self.assertTrue(preview.available)
            self.assertEqual(preview.kind, "image")
            self.assertEqual(preview.path, preview_path)
            self.assertFalse(plot.svg_path.exists())

    def test_gallery_classifies_plots_with_the_portable_report_filters(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260818_gallery_filters_r1"
            results = run / "results"
            folder = results / "svg" / "lum_graphs"
            folder.mkdir(parents=True)
            pd.DataFrame(
                {
                    "condition_reporter": ["control A", "experimental B"],
                    "control": ["control", "experimental"],
                }
            ).to_excel(results / "final_data.xlsx", index=False)
            controls = SvgPlotDownload(
                id="lum_graphs:01_control_a_intensity_linear_y",
                key="01_control_a_intensity_linear_y",
                title="Control intensity",
                page=1,
                output_stem="lum_graphs",
                svg_path=folder / "01_control_a_intensity_linear_y.svg",
                index_path=None,
            )
            experimental = SvgPlotDownload(
                id="lum_graphs:02_experimental_b_peak_normalized_intensity_per_replicate_log_y",
                key="02_experimental_b_peak_normalized_intensity_per_replicate_log_y",
                title="Experimental intensity",
                page=2,
                output_stem="lum_graphs",
                svg_path=folder / "02_experimental_b_peak_normalized_intensity_per_replicate_log_y.svg",
                index_path=None,
            )

            previews = list_plot_previews(run, (controls, experimental))

            self.assertEqual(previews[0].plot_set, "Lum Graphs")
            self.assertEqual(previews[0].condition_scope, "Controls")
            self.assertEqual(previews[0].plot_type, "Intensity")
            self.assertEqual(previews[0].data_display, "Mean")
            self.assertEqual(previews[0].axis_scale, "Linear Y")
            self.assertEqual(previews[1].condition_scope, "Experimental conditions")
            self.assertEqual(previews[1].plot_type, "Normalized intensity")
            self.assertEqual(previews[1].data_display, "Per replicate")
            self.assertEqual(previews[1].axis_scale, "Log Y")
            self.assertEqual(previews[1].normalization_basis, "Peak")
            self.assertIn("experimental conditions", previews[1].search_text)

    def test_prepare_gallery_preview_renders_a_hidden_jpeg_not_an_svg(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260818_gallery_r1"
            results = run / "results"
            index_folder = results / "svg" / "lum_graphs"
            index_folder.mkdir(parents=True)
            index_path = index_folder / "plot_index.json"
            index_path.write_text(
                json.dumps(
                    {
                        "output_stem": "lum_graphs",
                        "pdf_relative_path": "lum_graphs.pdf",
                        "plots": [
                            {
                                "key": "01_signal",
                                "title": "Signal",
                                "page": 1,
                                "svg_relative_path": "svg/lum_graphs/01_signal.svg",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (results / "lum_graphs.pdf").write_bytes(b"not-a-real-pdf")

            def fake_ghostscript(command, **_kwargs):
                output_arg = next(
                    value
                    for value in command
                    if value.startswith("-sOutputFile=")
                )
                output = Path(output_arg.split("=", 1)[1])
                (output.parent / "0001.jpg").write_bytes(b"thumbnail")

            with patch(
                "functions.main_hub.plot_previews.shutil.which",
                return_value="gs",
            ), patch(
                "functions.main_hub.plot_previews.subprocess.run",
                side_effect=fake_ghostscript,
            ):
                created = prepare_plot_previews(run)

            preview_path = (
                index_folder
                / ".plot_previews"
                / "lum_graphs"
                / "0001.jpg"
            )
            self.assertEqual(created, 1)
            self.assertTrue(preview_path.is_file())
            self.assertFalse((index_folder / "01_signal.svg").exists())

    def test_prepare_gallery_preview_limits_pdf_rendering_to_selected_pages(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260818_gallery_selected_pages_r1"
            results = run / "results"
            index_folder = results / "svg" / "lum_graphs"
            index_folder.mkdir(parents=True)
            index_path = index_folder / "plot_index.json"
            index_path.write_text(
                json.dumps(
                    {
                        "output_stem": "lum_graphs",
                        "pdf_relative_path": "lum_graphs.pdf",
                        "plots": [
                            {
                                "key": "01_signal",
                                "title": "Signal one",
                                "page": 1,
                                "svg_relative_path": "svg/lum_graphs/01_signal.svg",
                            },
                            {
                                "key": "02_signal",
                                "title": "Signal two",
                                "page": 2,
                                "svg_relative_path": "svg/lum_graphs/02_signal.svg",
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (results / "lum_graphs.pdf").write_bytes(b"not-a-real-pdf")

            def fake_ghostscript(command, **_kwargs):
                output_arg = next(value for value in command if value.startswith("-sOutputFile="))
                output = Path(output_arg.split("=", 1)[1])
                output.write_bytes(b"thumbnail")

            with patch("functions.main_hub.plot_previews.shutil.which", return_value="gs"), patch(
                "functions.main_hub.plot_previews.subprocess.run",
                side_effect=fake_ghostscript,
            ) as ghostscript:
                created = prepare_plot_previews(run, ("lum_graphs:02_signal",))

            folder = index_folder / ".plot_previews" / "lum_graphs"
            self.assertEqual(created, 1)
            self.assertFalse((folder / "0001.jpg").exists())
            self.assertTrue((folder / "0002.jpg").is_file())
            self.assertIn("-dFirstPage=2", ghostscript.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
