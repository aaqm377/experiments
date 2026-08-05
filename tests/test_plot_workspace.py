from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import yaml

from functions.main_hub.plot_workspace import (
    build_plot_config_draft,
    compare_plot_version,
    generate_plot_svg,
    list_plot_versions,
    list_svg_plot_downloads,
    plotting_params_yaml,
    plot_versions_revision,
    prepare_embedded_report,
    remove_recorded_plot_artifacts,
    restore_plot_version,
    snapshot_plot_version,
)
# Preload the lazy helper before tests mock ``importlib.import_module``.
from functions.plotting.plotting_functions import targeted_svg_export as _targeted_svg_export


class PlotWorkspaceTests(unittest.TestCase):
    def _create_run(self, root: Path) -> Path:
        run = root / "260724_plot_workspace_r1"
        results = run / "results"
        plot_folder = results / "svg" / "lum_graphs"
        plot_folder.mkdir(parents=True)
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
                    "plotting_label": {"condition": True},
                },
            },
            "data_analysis": {"enabled": False, "scripts": []},
            "plotting": {
                "file": "lum_graph",
                "params": {
                    "module_type": "plot_lum_graph",
                    "line_plot": {"ylim": [0, 1000]},
                    "output_stem": "lum_graphs",
                },
            },
            "reporting": {"enabled": True},
        }
        (run / "master_config.yaml").write_text(
            yaml.safe_dump(config, sort_keys=False),
            encoding="utf-8",
        )
        (plot_folder / "01_mean_intensity_linear_y.svg").write_text(
            "<svg>original</svg>",
            encoding="utf-8",
        )
        (results / "lum_graphs.pdf").write_bytes(b"original pdf")
        (results / "run_manifest.json").write_text(
            '{"status":"completed"}\n',
            encoding="utf-8",
        )
        (results / "experiment_hub.html").write_text(
            (
                '<img src="svg/lum_graphs/01_mean_intensity_linear_y.svg">'
                '<a href="svg/lum_graphs/01_mean_intensity_linear_y.svg">'
                "Open</a>"
                '<a href="../master_config.yaml">Config</a>'
            ),
            encoding="utf-8",
        )
        return run

    def test_plot_versions_revision_tracks_report_and_metadata(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = self._create_run(Path(temp_dir))
            version_metadata = (
                run
                / "results"
                / ".plot_versions"
                / "version-1"
                / "metadata.json"
            )
            version_metadata.parent.mkdir(parents=True)
            version_metadata.write_text("{}", encoding="utf-8")

            report_revision, metadata_revision = plot_versions_revision(run)

            self.assertEqual(report_revision[0], run.name)
            self.assertEqual(metadata_revision[0][0], "version-1")

    def _write_plot_index(self, run: Path) -> Path:
        index_path = run / "results" / "svg" / "lum_graphs" / "plot_index.json"
        index_path.write_text(
            json.dumps(
                {
                    "version": 1,
                    "output_stem": "lum_graphs",
                    "pdf_relative_path": "lum_graphs.pdf",
                    "plots": [
                        {
                            "key": "01_mean_intensity_linear_y",
                            "page": 1,
                            "title": "Mean Intensity - Linear Y",
                            "svg_filename": "01_mean_intensity_linear_y.svg",
                            "svg_relative_path": (
                                "svg/lum_graphs/01_mean_intensity_linear_y.svg"
                            ),
                        }
                    ],
                }
            )
            + "\n",
            encoding="utf-8",
        )
        return index_path

    def test_plotting_draft_changes_only_plotting_section(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            params = yaml.safe_load(plotting_params_yaml(run))
            params["line_plot"]["ylim"] = [0, 5000]

            draft = build_plot_config_draft(
                run,
                yaml.safe_dump(params, sort_keys=False),
            )

            self.assertTrue(draft.valid)
            self.assertTrue(draft.changed)
            self.assertIn("ylim:", draft.diff_text)
            updated = yaml.safe_load(draft.config_text)
            current = yaml.safe_load(
                (run / "master_config.yaml").read_text(encoding="utf-8")
            )
            self.assertEqual(updated["data_import"], current["data_import"])
            self.assertEqual(
                updated["plotting"]["params"]["line_plot"]["ylim"],
                [0, 5000],
            )

    def test_snapshot_compare_and_restore_plot_set(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run = self._create_run(root)
            original_config = (run / "master_config.yaml").read_text(
                encoding="utf-8"
            )
            original_plot = (
                run
                / "results"
                / "svg"
                / "lum_graphs"
                / "01_mean_intensity_linear_y.svg"
            )
            version = snapshot_plot_version(
                run,
                "before-test",
                reason="Before test",
                experiment_root=root,
            )

            original_plot.write_text("<svg>changed</svg>", encoding="utf-8")
            (run / "master_config.yaml").write_text(
                original_config.replace("[0, 1000]", "[0, 9000]"),
                encoding="utf-8",
            )
            comparison = compare_plot_version(run, version.id)

            self.assertEqual(comparison[0].status, "Changed")
            restored = restore_plot_version(
                run,
                version.id,
                experiment_root=root,
            )

            self.assertEqual(restored.id, version.id)
            self.assertEqual(
                original_plot.read_text(encoding="utf-8"),
                "<svg>original</svg>",
            )
            self.assertEqual(
                (run / "master_config.yaml").read_text(encoding="utf-8"),
                original_config,
            )
            self.assertEqual(list_plot_versions(run)[0].id, version.id)

    def test_embedded_report_rewrites_only_supported_image_assets(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))

            embedded = prepare_embedded_report(
                run,
                lambda path: f"/virtual/{path.name}",
            )

            self.assertEqual(
                embedded.count(
                    "/virtual/01_mean_intensity_linear_y.svg"
                ),
                2,
            )
            self.assertIn('href="../master_config.yaml"', embedded)

    def test_embedded_report_uses_root_relative_marimo_asset_urls(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))

            embedded = prepare_embedded_report(
                run,
                lambda path: f"./@file/{path.name}",
            )

            filename = "01_mean_intensity_linear_y.svg"
            self.assertIn(f'src="/@file/{filename}"', embedded)
            self.assertIn(f'href="/@file/{filename}"', embedded)
            self.assertNotIn(f'src="./@file/{filename}"', embedded)

    def test_embedded_report_rewrites_indexed_pdf_page_fragments(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            (run / "results" / "experiment_hub.html").write_text(
                '<object data="lum_graphs.pdf#page=3"></object>',
                encoding="utf-8",
            )

            embedded = prepare_embedded_report(
                run,
                lambda path: f"./@file/{path.name}",
            )

            self.assertIn('data="/@file/lum_graphs.pdf#page=3"', embedded)

    def test_embedded_report_numbers_an_older_unnumbered_plot_card(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            (run / "results" / "experiment_hub.html").write_text(
                (
                    '<figure class="plot-card" data-plot-card '
                    'data-plot-key="01_od600_per_condition_linear_y">'
                    '<span class="plot-title">'
                    'OD600 per Condition - Linear Y</span></figure>'
                ),
                encoding="utf-8",
            )

            embedded = prepare_embedded_report(run, lambda path: str(path))

            self.assertIn(
                '<span class="plot-title">'
                '(1) OD600 per Condition - Linear Y</span>',
                embedded,
            )

    def test_indexed_svg_download_generates_only_the_selected_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            self._write_plot_index(run)
            (
                run
                / "results"
                / "svg"
                / "lum_graphs"
                / "01_mean_intensity_linear_y.svg"
            ).unlink()
            downloads = list_svg_plot_downloads(run)

            self.assertEqual(len(downloads), 1)
            self.assertEqual(downloads[0].key, "01_mean_intensity_linear_y")
            self.assertTrue(
                downloads[0].label.startswith("(1) Mean Intensity - Linear Y")
            )

            def _exporter(*args):
                plot_key = args[-1]
                output = (
                    run
                    / "results"
                    / "svg"
                    / "lum_graphs"
                    / f"{plot_key}.svg"
                )
                output.write_text("<svg>generated</svg>", encoding="utf-8")
                return output.resolve()

            payload = {
                "grouped": object(),
                "df": object(),
                "wavelength_payload": ["Luminescence"],
                "norm_string": [],
            }
            module = SimpleNamespace(export_plot_svg=_exporter)
            with (
                patch(
                    "functions.main_hub.plot_workspace.load_stage_cache",
                    return_value=payload,
                ),
                patch(
                    "functions.main_hub.plot_workspace.importlib.import_module",
                    return_value=module,
                ),
            ):
                generated = generate_plot_svg(run, downloads[0].id)

            self.assertEqual(generated, downloads[0].svg_path)
            self.assertEqual(
                generated.read_text(encoding="utf-8"),
                "<svg>generated</svg>",
            )

    def test_indexed_analysis_svg_uses_its_on_demand_exporter(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            config_path = run / "master_config.yaml"
            config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
            config["data_analysis"] = {
                "enabled": True,
                "scripts": [
                    {
                        "file": "curve_fit",
                        "params": {
                            "module_type": "analyze_curve_fit",
                            "fit_plot": {"output_stem": "curve_fit_plots"},
                        },
                    }
                ],
            }
            config_path.write_text(
                yaml.safe_dump(config, sort_keys=False),
                encoding="utf-8",
            )
            index_path = (
                run
                / "results"
                / "analysis"
                / "svg"
                / "curve_fit_plots"
                / "plot_index.json"
            )
            index_path.parent.mkdir(parents=True)
            index_path.write_text(
                json.dumps(
                    {
                        "version": 1,
                        "output_stem": "curve_fit_plots",
                        "pdf_relative_path": "analysis/curve_fit_plots.pdf",
                        "producer": {
                            "stage": "data_analysis",
                            "module": "curve_fit",
                        },
                        "plots": [
                            {
                                "key": "01_sample_curve_fit",
                                "page": 1,
                                "title": "Sample Curve Fit",
                                "svg_filename": "01_sample_curve_fit.svg",
                                "svg_relative_path": (
                                    "analysis/svg/curve_fit_plots/"
                                    "01_sample_curve_fit.svg"
                                ),
                            }
                        ],
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            (run / "results" / "analysis" / "curve_fit_plots.pdf").write_bytes(
                b"indexed pdf"
            )
            selected = next(
                download
                for download in list_svg_plot_downloads(run)
                if download.output_stem == "curve_fit_plots"
            )

            def _exporter(results_folder, params, plot_key):
                self.assertEqual(params["module_type"], "analyze_curve_fit")
                self.assertEqual(Path(results_folder).resolve(), (run / "results").resolve())
                output = selected.svg_path
                output.write_text(f"<svg>{plot_key}</svg>", encoding="utf-8")
                return output.resolve()

            module = SimpleNamespace(export_plot_svg=_exporter)
            with patch(
                "functions.main_hub.plot_workspace.importlib.import_module",
                return_value=module,
            ) as import_module:
                generated = generate_plot_svg(run, selected.id)

            self.assertEqual(generated, selected.svg_path)
            import_module.assert_called_once_with(
                "functions.data_analysis.curve_fit"
            )

    def test_shared_index_reruns_without_pdf_and_saves_only_selected_svg(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            index_path = self._write_plot_index(run)
            index_payload = json.loads(index_path.read_text(encoding="utf-8"))
            index_payload["producer"] = {
                "stage": "plotting",
                "module": "shared_pdf_bundle",
            }
            index_path.write_text(
                json.dumps(index_payload) + "\n",
                encoding="utf-8",
            )
            expected_svg = (
                run
                / "results"
                / "svg"
                / "lum_graphs"
                / "01_mean_intensity_linear_y.svg"
            )
            expected_svg.unlink()
            pdf_path = run / "results" / "lum_graphs.pdf"
            pdf_mtime = pdf_path.stat().st_mtime_ns

            def _plotter(grouped, df, experiment_path, wavelengths, norms, params):
                self.assertFalse(params["_export_pdf"])
                expected_svg.write_text("<svg>selected</svg>", encoding="utf-8")

            payload = {
                "grouped": object(),
                "df": object(),
                "wavelength_payload": ["Luminescence"],
                "norm_string": [],
            }
            module = SimpleNamespace(plot_lum_graph=_plotter)
            with (
                patch(
                    "functions.main_hub.plot_workspace.load_stage_cache",
                    return_value=payload,
                ),
                patch(
                    "functions.main_hub.plot_workspace.importlib.import_module",
                    return_value=module,
                ),
            ):
                generated = generate_plot_svg(
                    run,
                    "lum_graphs:01_mean_intensity_linear_y",
                )

            self.assertEqual(generated, expected_svg.resolve())
            self.assertEqual(pdf_path.stat().st_mtime_ns, pdf_mtime)
            self.assertEqual(
                len(list(expected_svg.parent.glob("*.svg"))),
                1,
            )

    def test_legacy_svg_downloads_work_without_a_plot_index(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))

            downloads = list_svg_plot_downloads(run)

            self.assertEqual(len(downloads), 1)
            self.assertIsNone(downloads[0].index_path)
            self.assertEqual(downloads[0].page, 1)
            self.assertEqual(
                generate_plot_svg(run, downloads[0].id),
                downloads[0].svg_path,
            )
            self.assertTrue(downloads[0].label.startswith("(1) "))

    def test_unnumbered_legacy_svg_receives_next_browse_number(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            unnumbered = (
                run / "results" / "svg" / "lum_graphs" / "quality_control.svg"
            )
            unnumbered.write_text("<svg>quality</svg>", encoding="utf-8")

            downloads = list_svg_plot_downloads(run)

            self.assertEqual([download.page for download in downloads], [1, 2])
            self.assertTrue(downloads[1].label.startswith("(2) Quality Control"))

    def test_analysis_svg_outside_plotting_svg_root_is_downloadable(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            analysis_svg = (
                run
                / "results"
                / "analysis"
                / "svg"
                / "curve_fit_plots"
                / "01_sample_curve_fit.svg"
            )
            analysis_svg.parent.mkdir(parents=True)
            analysis_svg.write_text("<svg>fit</svg>", encoding="utf-8")

            downloads = list_svg_plot_downloads(run)
            selected = next(
                download
                for download in downloads
                if download.svg_path == analysis_svg.resolve()
            )

            self.assertEqual(selected.id, "curve_fit_plots:01_sample_curve_fit")
            self.assertEqual(generate_plot_svg(run, selected.id), analysis_svg.resolve())

    def test_cleanup_removes_only_recorded_plotting_artifacts(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            results = run / "results"
            owned_svg = (
                results
                / "svg"
                / "lum_graphs"
                / "01_mean_intensity_linear_y.svg"
            )
            owned_pdf = results / "lum_graphs.pdf"
            analysis_plot = results / "curve_fit_plots.pdf"
            analysis_plot.write_bytes(b"analysis")
            (results / ".pipeline_state.json").write_text(
                (
                    '{"stages":{"plotting":{"artifacts":['
                    '"results/lum_graphs.pdf",'
                    '"results/svg/lum_graphs/plot_index.json",'
                    '"results/svg/lum_graphs/'
                    '01_mean_intensity_linear_y.svg"]}}}\n'
                ),
                encoding="utf-8",
            )
            plot_index = self._write_plot_index(run)

            removed = remove_recorded_plot_artifacts(run)

            self.assertEqual(
                set(removed),
                {owned_svg.resolve(), owned_pdf.resolve(), plot_index.resolve()},
            )
            self.assertFalse(owned_svg.exists())
            self.assertFalse(owned_pdf.exists())
            self.assertFalse(plot_index.exists())
            self.assertTrue(analysis_plot.exists())


if __name__ == "__main__":
    unittest.main()
