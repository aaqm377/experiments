from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import yaml
from bs4 import BeautifulSoup
from openpyxl import Workbook
from openpyxl.styles import PatternFill

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.reporting.html_report import (
    generate_experiment_hub,
    resolve_experiment_folder,
)


class HtmlReportTests(unittest.TestCase):
    def _create_run(self, root: Path, name: str = "260723_report_test_r1") -> Path:
        run = root / name
        raw = run / "raw_data"
        results = run / "results"
        analysis = results / "analysis"
        svg_folder = results / "svg" / "line_graphs"
        raw.mkdir(parents=True)
        analysis.mkdir(parents=True)
        svg_folder.mkdir(parents=True)

        config = {
            "data_file": f"{name}.xlsx",
            "data_import": {
                "file": "platereader_timeseries",
                "params": {"module_type": "extract_2_wavelengths_timeseries_data"},
            },
            "df_transform": {
                "file": "data_transform",
                "params": {"module_type": "df_transform_data"},
            },
            "data_analysis": {
                "enabled": True,
                "scripts": [
                    {
                        "file": "curve_fit",
                        "params": {"module_type": "analyze_curve_fit"},
                    }
                ],
            },
            "plotting": {
                "file": "line_graph",
                "params": {
                    "module_type": "plot_line_graph",
                    "bar_plot": {"xlim": None},
                },
            },
        }
        (run / "master_config.yaml").write_text(
            yaml.safe_dump(config, sort_keys=False),
            encoding="utf-8",
        )
        (run / "gen_template_info.yaml").write_text("metadata: {}\n", encoding="utf-8")

        plate_workbook = Workbook()
        plate_sheet = plate_workbook.active
        plate_sheet.title = "Exposure #1"
        plate_sheet["B1"] = "Exposure Plate #1"
        for column, header in enumerate((1, 2, 3), start=2):
            plate_sheet.cell(2, column, header)
        for row, label in enumerate(("A", "B"), start=3):
            plate_sheet.cell(row, 1, label)
        plate_sheet["B3"] = "sample\nRFP\nFFz (20 µM)\nexperimental"
        plate_sheet["B3"].fill = PatternFill(
            fill_type="solid",
            fgColor="FA9A64",
        )
        plate_sheet["C3"] = "blank\nnone"
        plate_workbook.save(run / "plate_setup.xlsx")

        raw_df = pd.DataFrame([["Instrument", "Value"], ["A1", 1.2], ["A2", 1.4]])
        raw_df.to_excel(raw / f"{name}.xlsx", sheet_name="Plate 1", index=False, header=False)

        grouped = pd.DataFrame(
            {
                "time": [0.0, 1.0],
                "unique_label": ["sample", "sample"],
                "mean_RFP": [100.0, 150.0],
            }
        )
        final = pd.DataFrame(
            {
                "position": ["A1", "A1"],
                "time": [0.0, 1.0],
                "RFP": [100.0, 150.0],
                "condition_reporter": ["sample", "sample"],
                "control": ["experimental", "experimental"],
            }
        )
        with pd.ExcelWriter(results / "final_data.xlsx") as writer:
            grouped.to_excel(writer, sheet_name="grouped_df", index=False)
            final.to_excel(writer, sheet_name="final_combined_df", index=False)

        analysis_df = pd.DataFrame({"group": ["sample"], "r_squared": [0.99]})
        analysis_df.to_excel(results / "analysis.xlsx", sheet_name="curve_fit", index=False)
        with pd.ExcelWriter(analysis / "curve_fit_results.xlsx") as writer:
            analysis_df.to_excel(writer, sheet_name="fit_results", index=False)

        # A stale root-level copy should not duplicate the canonical analysis workbook.
        analysis_df.to_excel(results / "curve_fit_results.xlsx", index=False)
        analysis_df.to_excel(results / "~$temporary.xlsx", index=False)

        (svg_folder / "01_rfp_per_condition_linear_y.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 10">'
            '<title>RFP per condition</title><rect width="20" height="10"/></svg>',
            encoding="utf-8",
        )
        (svg_folder / "02_sample_initial_normalized_intensity_per_condition_log_y.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 10">'
            '<title>Sample normalized intensity</title><rect width="20" height="10"/></svg>',
            encoding="utf-8",
        )
        (svg_folder / "03_rfp_control_conditions_linear_y.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 10">'
            '<title>RFP control conditions</title><rect width="20" height="10"/></svg>',
            encoding="utf-8",
        )
        (svg_folder / "04_sample_peak_normalized_intensity_per_condition_linear_y.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 10">'
            '<title>Sample peak normalized intensity</title><rect width="20" height="10"/></svg>',
            encoding="utf-8",
        )
        (
            svg_folder
            / "05_sample_peak_normalized_intensity_per_condition_per_replicate_log_y.svg"
        ).write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 10">'
            '<title>Sample peak normalized intensity per replicate</title>'
            '<rect width="20" height="10"/></svg>',
            encoding="utf-8",
        )
        (results / "line_graphs.pdf").write_bytes(b"%PDF-1.4\n%%EOF\n")
        return run

    def test_generate_experiment_hub_discovers_tables_plots_and_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))

            output = generate_experiment_hub(
                run,
                {"rows_per_page": 25},
                {"timings_seconds": {"plotting": 1.25}},
            )

            self.assertEqual(output, (run / "results" / "experiment_hub.html").resolve())
            self.assertTrue(output.exists())
            self.assertTrue((run / "results" / "run_manifest.json").exists())

            soup = BeautifulSoup(output.read_text(encoding="utf-8"), "html.parser")
            self.assertEqual(
                [section.get("id") for section in soup.select("main > section")],
                [
                    "overview",
                    "plate-setup",
                    "plots",
                    "raw-data",
                    "final-data",
                    "analysis",
                    "run-details",
                    "files",
                ],
            )
            self.assertEqual(len(soup.select("[data-plot-card]")), 5)
            self.assertEqual(
                soup.select_one("[data-plot-card] img").get("src"),
                "svg/line_graphs/01_rfp_per_condition_linear_y.svg",
            )
            plot_details = soup.select_one("#plots > details[data-collapsible-section]")
            self.assertIsNotNone(plot_details)
            self.assertFalse(plot_details.has_attr("open"))
            self.assertIs(soup.select_one("[data-plot-card]").find_parent("details"), plot_details)

            plate_section = soup.select_one("#plate-setup")
            self.assertIsNotNone(plate_section)
            plate_details = plate_section.select_one(
                ":scope > details[data-collapsible-section]"
            )
            self.assertIsNotNone(plate_details)
            self.assertFalse(plate_details.has_attr("open"))
            self.assertEqual(
                plate_details.select_one(".count-chip").get_text(strip=True),
                "1 plate",
            )
            self.assertEqual(
                [header.get_text(strip=True) for header in plate_section.select("thead th")[1:]],
                ["1", "2", "3"],
            )
            self.assertEqual(
                [header.get_text(strip=True) for header in plate_section.select("tbody th")],
                ["A", "B"],
            )
            sample_well = plate_section.select_one('[data-well="A1"]')
            self.assertIn("sample", sample_well.get_text())
            self.assertIn("background-color: #FA9A64", sample_well.get("style"))
            self.assertTrue(
                plate_section.select_one('a[href="../plate_setup.xlsx"]')
                .get_text(strip=True)
                .startswith("Open plate_setup.xlsx")
            )

            density_options = soup.select("#plot-density option")
            self.assertEqual(
                [option.get("value") for option in density_options],
                ["1", "2", "3"],
            )
            self.assertEqual(
                soup.select_one("#plot-density option[selected]").get("value"),
                "2",
            )
            self.assertNotIn(
                "aspect-ratio: 16 / 9",
                soup.select_one("style").get_text(),
            )

            condition_options = {
                option.get("value")
                for option in soup.select("#plot-condition-filter option")
            }
            self.assertTrue(
                {"", "All conditions", "Experimental conditions", "Controls"}
                <= condition_options
            )
            plot_type_options = {
                option.get("value")
                for option in soup.select("#plot-type-filter option")
            }
            self.assertTrue(
                {"", "Wavelength", "Normalized intensity"} <= plot_type_options
            )
            data_display_options = {
                option.get("value")
                for option in soup.select("#plot-data-display-filter option")
            }
            self.assertTrue({"", "Mean", "Per replicate"} <= data_display_options)
            axis_options = {
                option.get("value")
                for option in soup.select("#plot-axis-filter option")
            }
            self.assertTrue({"", "Linear Y", "Log Y"} <= axis_options)
            normalization_options = {
                option.get("value")
                for option in soup.select("#plot-normalization-filter option")
            }
            self.assertTrue({"", "Initial", "Peak", "None"} <= normalization_options)
            classified_plots = {
                card.select_one(".plot-title").get_text(strip=True): (
                    card.get("data-condition-scope"),
                    card.get("data-plot-type"),
                    card.get("data-data-display"),
                    card.get("data-axis-scale"),
                    card.get("data-normalization-basis"),
                )
                for card in soup.select("[data-plot-card]")
            }
            self.assertEqual(
                classified_plots["(1) RFP Per Condition Linear Y"],
                ("All conditions", "Wavelength", "Mean", "Linear Y", "None"),
            )
            self.assertEqual(
                classified_plots[
                    "(2) Sample Initial Normalized Intensity Per Condition Log Y"
                ],
                (
                    "Experimental conditions",
                    "Normalized intensity",
                    "Mean",
                    "Log Y",
                    "Initial",
                ),
            )
            self.assertEqual(
                classified_plots["(3) RFP Control Conditions Linear Y"],
                ("Controls", "Wavelength", "Mean", "Linear Y", "None"),
            )
            self.assertEqual(
                classified_plots[
                    "(4) Sample Peak Normalized Intensity Per Condition Linear Y"
                ],
                (
                    "Experimental conditions",
                    "Normalized intensity",
                    "Mean",
                    "Linear Y",
                    "Peak",
                ),
            )
            self.assertEqual(
                classified_plots[
                    "(5) Sample Peak Normalized Intensity Per Condition Per Replicate Log Y"
                ],
                (
                    "Experimental conditions",
                    "Normalized intensity",
                    "Per replicate",
                    "Log Y",
                    "Peak",
                ),
            )

            for section_id in ("raw-data", "final-data", "analysis"):
                details = soup.select_one(f"#{section_id} > details[data-collapsible-section]")
                self.assertIsNotNone(details)
                self.assertFalse(details.has_attr("open"))
            self.assertTrue(soup.select("[data-explorer] [data-drag-scroll]"))

            config_table = soup.select_one(
                "#run-details .run-detail:first-of-type table"
            )
            manifest_table = soup.select_one(
                "#run-details .run-detail:nth-of-type(2) table"
            )
            self.assertEqual(
                [
                    header.get_text(strip=True)
                    for header in config_table.select("thead th")[:4]
                ],
                [
                    "Category",
                    "Group",
                    "Component",
                    "Setting",
                ],
            )
            xlim_row = config_table.select_one(
                'tr[data-setting-path="plotting.params.bar_plot.xlim"]'
            )
            self.assertIsNotNone(xlim_row)
            self.assertEqual(
                [
                    cell.get_text(strip=True)
                    for cell in xlim_row.select("td.setting-level")[:4]
                ],
                ["plotting", "params", "bar_plot", "xlim"],
            )
            self.assertEqual(
                xlim_row.select_one(".setting-path").get_text(strip=True),
                "plotting.params.bar_plot.xlim",
            )
            config_filters = config_table.select(
                "thead [data-settings-filter]"
            )
            manifest_filters = manifest_table.select(
                "thead [data-settings-filter]"
            )
            self.assertEqual(
                len(config_filters),
                len(config_table.select("thead tr:first-of-type th")),
            )
            self.assertEqual(
                len(manifest_filters),
                len(manifest_table.select("thead tr:first-of-type th")),
            )
            self.assertEqual(
                [field.get("data-column-index") for field in config_filters],
                [str(index) for index in range(len(config_filters))],
            )
            self.assertEqual(
                config_filters[0].get("aria-label"),
                "Filter Master configuration Category",
            )
            self.assertIsNotNone(
                config_table.select_one("[data-settings-no-results]")
            )
            self.assertIsNotNone(
                manifest_table.select_one(
                    'tr[data-setting-path="artifacts.plots"]'
                )
            )
            self.assertIn(
                "initializeSettingsTable",
                soup.find_all("script")[-1].get_text(),
            )

            datasets = json.loads(soup.select_one("#experiment-datasets").string)
            sections = [dataset["section"] for dataset in datasets]
            self.assertEqual(sections.count("raw"), 1)
            self.assertEqual(sections.count("final"), 2)
            self.assertEqual(sections.count("analysis"), 2)
            raw_dataset = next(dataset for dataset in datasets if dataset["section"] == "raw")
            self.assertEqual(raw_dataset["columns"], ["Column 1", "Column 2"])
            self.assertEqual(raw_dataset["row_count"], 3)
            self.assertFalse(any(dataset["workbook"].startswith("~$") for dataset in datasets))
            self.assertEqual(
                sum(dataset["workbook"] == "curve_fit_results.xlsx" for dataset in datasets),
                1,
            )

            manifest = json.loads(
                (run / "results" / "run_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["experiment"], run.name)
            self.assertEqual(manifest["pipeline"]["plotting"], "line_graph.plot_line_graph")
            self.assertEqual(manifest["timings_seconds"]["plotting"], 1.25)
            self.assertEqual(manifest["artifacts"]["plate_setup_sheets"], 1)
            self.assertEqual(manifest["artifacts"]["plots"], 5)

            file_labels = [link.get_text(strip=True) for link in soup.select(".files-table a")]
            self.assertFalse(any("~$temporary" in label for label in file_labels))

    def test_generate_experiment_hub_handles_missing_plate_setup(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            (run / "plate_setup.xlsx").unlink()

            output = generate_experiment_hub(run)
            soup = BeautifulSoup(output.read_text(encoding="utf-8"), "html.parser")
            self.assertEqual(
                soup.select_one("#plate-setup .empty-state").get_text(strip=True),
                "No plate setup workbook was found for this run.",
            )
            manifest = json.loads(
                (run / "results" / "run_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["artifacts"]["plate_setup_sheets"], 0)

    def test_generate_experiment_hub_prefixes_analysis_plot_captions(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            results = run / "results"
            indexed_svg = results / "svg" / "diagnostics" / "02_sample.svg"
            legacy_svg = results / "analysis" / "svg" / "legacy" / "03_summary.svg"
            for path in (indexed_svg, legacy_svg):
                path.parent.mkdir(parents=True)
                path.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8")
            (results / "analysis" / "diagnostics.pdf").write_bytes(b"%PDF-1.4\n%%EOF\n")
            (indexed_svg.parent / "plot_index.json").write_text(
                json.dumps(
                    {
                        "output_stem": "diagnostics",
                        "pdf_relative_path": "analysis/diagnostics.pdf",
                        "producer": {"stage": "data_analysis", "module": "curve_fit"},
                        "plots": [
                            {
                                "key": indexed_svg.stem,
                                "title": "(2) Sample Fit",
                                "page": 2,
                                "svg_relative_path": indexed_svg.relative_to(results).as_posix(),
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            output = generate_experiment_hub(run)
            soup = BeautifulSoup(output.read_text(encoding="utf-8"), "html.parser")
            captions = {
                card["data-plot-key"]: card.select_one(".plot-title").get_text(strip=True)
                for card in soup.select("[data-plot-card]")
            }
            self.assertEqual(captions[indexed_svg.stem], "(A2) Sample Fit")
            self.assertEqual(captions[legacy_svg.stem], "(A3) Summary")
            self.assertEqual(
                captions["01_rfp_per_condition_linear_y"], "(1) RFP Per Condition Linear Y"
            )

    def test_generate_experiment_hub_uses_plot_index_for_pdf_page_previews(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            svg_folder = run / "results" / "svg" / "line_graphs"
            for svg_path in svg_folder.glob("*.svg"):
                svg_path.unlink()
            (svg_folder / "plot_index.json").write_text(
                json.dumps(
                    {
                        "version": 1,
                        "output_stem": "line_graphs",
                        "pdf_relative_path": "line_graphs.pdf",
                        "plots": [
                            {
                                "key": "01_rfp_per_condition_linear_y",
                                "page": 1,
                                "title": "RFP per Condition - Linear Y",
                                "svg_relative_path": (
                                    "svg/line_graphs/"
                                    "01_rfp_per_condition_linear_y.svg"
                                ),
                            },
                            {
                                "key": "02_sample_per_condition_linear_y",
                                "page": 2,
                                "title": "Sample per Condition - Linear Y",
                                "svg_relative_path": (
                                    "svg/line_graphs/"
                                    "02_sample_per_condition_linear_y.svg"
                                ),
                            },
                        ],
                    }
                )
                + "\n",
                encoding="utf-8",
            )

            preview_folder = svg_folder / ".plot_previews" / "line_graphs"
            preview_folder.mkdir(parents=True)
            previews = {
                page: (preview_folder / f"{page:04d}.jpg").resolve()
                for page in (1, 2)
            }
            for path in previews.values():
                path.write_bytes(b"preview")

            with patch(
                "functions.reporting.html_report._render_pdf_page_previews",
                return_value=previews,
            ):
                output = generate_experiment_hub(run)
            soup = BeautifulSoup(output.read_text(encoding="utf-8"), "html.parser")

            cards = soup.select("[data-plot-card]")
            self.assertEqual(len(cards), 2)
            self.assertEqual(
                cards[0].get("data-plot-key"),
                "01_rfp_per_condition_linear_y",
            )
            self.assertEqual(
                cards[0].get("data-svg-download-id"),
                "line_graphs:01_rfp_per_condition_linear_y",
            )
            self.assertEqual(
                cards[0].select_one("img").get("src"),
                "svg/line_graphs/.plot_previews/line_graphs/0001.jpg",
            )
            self.assertEqual(
                cards[0].select_one(".plot-actions").get("href"),
                "svg/line_graphs/.plot_previews/line_graphs/0001.jpg",
            )
            self.assertIsNone(cards[0].select_one("object"))
            self.assertEqual(
                cards[0].select_one(".plot-actions").get_text(strip=True),
                "Open full size",
            )
            self.assertEqual(
                [
                    card.select_one(".plot-title").get_text(strip=True)
                    for card in cards
                ],
                [
                    "(1) RFP per Condition - Linear Y",
                    "(2) Sample per Condition - Linear Y",
                ],
            )
            self.assertEqual(soup.select(".pdf-card"), [])
            manifest = json.loads(
                (run / "results" / "run_manifest.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(manifest["artifacts"]["plots"], 2)

            with patch(
                "functions.reporting.html_report._render_pdf_page_previews",
                return_value={},
            ):
                fallback_output = generate_experiment_hub(run)
            fallback_soup = BeautifulSoup(
                fallback_output.read_text(encoding="utf-8"),
                "html.parser",
            )
            fallback_card = fallback_soup.select_one("[data-plot-card]")
            self.assertIsNotNone(
                fallback_card.select_one(".plot-preview-unavailable")
            )
            self.assertIsNone(fallback_card.select_one("object"))
            self.assertEqual(
                fallback_card.select_one(".plot-actions").get("href"),
                "line_graphs.pdf#page=1",
            )

    def test_generate_experiment_hub_is_repeatable(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))

            first = generate_experiment_hub(run)
            first_html = first.read_text(encoding="utf-8")
            second = generate_experiment_hub(run)
            second_html = second.read_text(encoding="utf-8")

            self.assertEqual(first, second)
            self.assertIn("260723_report_test_r1", first_html)
            self.assertIn("260723_report_test_r1", second_html)
            second_soup = BeautifulSoup(second_html, "html.parser")
            self.assertEqual(len(second_soup.select("[data-plot-card]")), 5)

    def test_custom_output_and_page_size_are_reflected_without_self_link(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))

            output = generate_experiment_hub(
                run,
                {"output_file": "custom_hub.html", "rows_per_page": 75},
            )

            soup = BeautifulSoup(output.read_text(encoding="utf-8"), "html.parser")
            selected = soup.select_one('[data-page-size-select] option[selected]')
            self.assertEqual(selected.get("value"), "75")
            file_labels = [link.get_text(strip=True) for link in soup.select(".files-table a")]
            self.assertFalse(any(label.endswith("custom_hub.html") for label in file_labels))

    def test_resolve_experiment_folder_accepts_exact_name_and_unique_prefix(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            experiment_root = Path(tmpdir)
            run = self._create_run(experiment_root)

            self.assertEqual(
                resolve_experiment_folder(run.name, experiment_root),
                run.resolve(),
            )
            self.assertEqual(
                resolve_experiment_folder("260723", experiment_root),
                run.resolve(),
            )

    def test_resolve_experiment_folder_rejects_ambiguous_prefix(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            experiment_root = Path(tmpdir)
            self._create_run(experiment_root, "260723_report_test_r1")
            self._create_run(experiment_root, "260723_report_test_r2")

            with self.assertRaisesRegex(ValueError, "Multiple experiment folders"):
                resolve_experiment_folder("260723", experiment_root)


if __name__ == "__main__":
    unittest.main()
