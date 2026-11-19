from __future__ import annotations

import ast
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.main_hub.config_builder import (
    build_master_config_preview,
    discover_config_modules,
    module_catalog_by_key,
    parse_master_config_draft,
    write_master_config,
)
from functions.main_hub.controller import (
    build_pipeline_command,
    build_pipeline_stdin,
    build_report_command,
    build_template_command,
    copy_source_files,
    describe_run,
    discover_runs,
    matching_source_files,
    run_command,
    write_template_seed,
)


class MainHubControllerTests(unittest.TestCase):
    def _create_run(
        self,
        root: Path,
        name: str,
        *,
        import_module: str = "extract_2_wavelengths_timeseries_data",
        raw_file_count: int = 0,
        completed: bool = False,
    ) -> Path:
        run = root / name
        raw_folder = run / "raw_data"
        results_folder = run / "results"
        raw_folder.mkdir(parents=True)
        config = {
            "data_file": f"{name}.xlsx",
            "data_import": {
                "file": "platereader_timeseries",
                "params": {"module_type": import_module},
            },
        }
        (run / "master_config.yaml").write_text(
            yaml.safe_dump(config, sort_keys=False),
            encoding="utf-8",
        )
        (run / "template.xlsx").write_bytes(b"template")
        (run / "plate_setup.xlsx").write_bytes(b"plate")
        for index in range(raw_file_count):
            (raw_folder / f"source_{index + 1}.xlsx").write_bytes(
                f"raw-{index}".encode()
            )
        if completed:
            results_folder.mkdir()
            (results_folder / "experiment_hub.html").write_text(
                "<h1>Hub</h1>",
                encoding="utf-8",
            )
            (results_folder / "run_manifest.json").write_text(
                '{"status":"completed"}',
                encoding="utf-8",
            )
        return run

    def test_discover_runs_reports_status_and_newest_first(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            older = self._create_run(
                root,
                "260701_alpha_r1",
                raw_file_count=1,
            )
            newest = self._create_run(
                root,
                "260721_beta_r1",
                raw_file_count=1,
                completed=True,
            )
            incomplete = root / "notes"
            incomplete.mkdir()

            records = discover_runs(root)

            self.assertEqual(
                [record.name for record in records],
                [newest.name, older.name, incomplete.name],
            )
            self.assertEqual(records[0].status, "Completed")
            self.assertEqual(records[1].status, "Ready to process")
            self.assertEqual(records[2].status, "Setup incomplete")
            self.assertEqual(records[0].table_row()["Hub"], "Yes")

    def test_two_source_run_needs_two_raw_workbooks(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(
                Path(tmpdir),
                "260703_mix_r1",
                import_module="extract_mix_data",
                raw_file_count=1,
            )
            record = describe_run(run)

            self.assertTrue(record.requires_two_sources)
            self.assertEqual(record.minimum_raw_files, 2)
            self.assertEqual(record.status, "Needs raw data")

    def test_matching_and_copying_sources_preserve_source_filenames(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            experiment_root = root / "experiment_data"
            source_root = root / "source"
            source_root.mkdir()
            run = self._create_run(
                experiment_root,
                "260721_copy_test_r1",
            )
            primary = source_root / "260721 reader export.xlsx"
            secondary = source_root / "260721 luminescence.xlsx"
            ignored = source_root / "260720 old.xlsx"
            lock_file = source_root / "~$260721 lock.xlsx"
            primary.write_bytes(b"primary")
            secondary.write_bytes(b"secondary")
            ignored.write_bytes(b"ignored")
            lock_file.write_bytes(b"lock")

            matches = matching_source_files(run, source_root)
            copied = copy_source_files(
                run,
                matches,
                experiment_root=experiment_root,
            )

            self.assertEqual(matches, (secondary.resolve(), primary.resolve()))
            self.assertEqual(copied[0].name, secondary.name)
            self.assertEqual(copied[0].read_bytes(), b"secondary")
            self.assertEqual(copied[1].name, primary.name)
            self.assertEqual(copied[1].read_bytes(), b"primary")

    def test_two_source_prompt_answers_follow_sorted_raw_candidates(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(
                Path(tmpdir),
                "260703_prompt_test_r1",
                import_module="extract_mix_data",
            )
            raw_folder = run / "raw_data"
            first = raw_folder / "a.xlsx"
            primary = raw_folder / "b.xlsx"
            secondary = raw_folder / "c.xlsx"
            for path in (first, primary, secondary):
                path.write_bytes(path.name.encode())

            answers = build_pipeline_stdin(
                describe_run(run),
                primary,
                secondary,
            )

            self.assertEqual(answers, "2\n2\n")

    def test_command_builders_use_argument_vectors(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run = self._create_run(root, "260721_commands_r1")
            python = root / "python with spaces"
            project = root / "project with spaces"

            pipeline = build_pipeline_command(
                run,
                python_executable=python,
                project_root=project,
            )
            report = build_report_command(run, python_executable=python)

            self.assertEqual(pipeline[0], str(python))
            self.assertEqual(
                pipeline[1],
                str(project.resolve() / "master_main.py"),
            )
            self.assertEqual(pipeline[2], "--folder")
            self.assertEqual(pipeline[3], str(run.resolve()))
            selective = build_pipeline_command(
                run,
                stages=("plotting", "reporting"),
                python_executable=python,
                project_root=project,
            )
            self.assertEqual(
                selective[4:],
                ("--stages", "plotting", "reporting"),
            )
            self.assertEqual(
                report,
                (
                    str(python),
                    "-m",
                    "functions.reporting.html_report",
                    str(run.resolve()),
                ),
            )

    def test_run_command_captures_output_and_callback(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            observed = []
            result = run_command(
                (
                    sys.executable,
                    "-c",
                    "print('first'); print(input())",
                ),
                cwd=tmpdir,
                stdin_text="second\n",
                on_output=observed.append,
            )

            self.assertTrue(result.succeeded)
            self.assertEqual(result.output, "first\nsecond\n")
            self.assertEqual(observed, ["first", "second"])

    def test_template_seed_and_gui_command_match_genplate_contract(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            seed_path = write_template_seed(
                "260723_new_family_r1",
                plate_format=48,
                seed_root=root / "seeds",
            )
            seed = yaml.safe_load(seed_path.read_text(encoding="utf-8"))
            command = build_template_command(
                seed_path,
                project_root=root / "project",
                gui_environment="gui",
                pixi_executable="/opt/pixi",
            )

            self.assertEqual(
                seed["metadata"],
                {
                    "experiment_name": "260723_new_family_r1",
                    "plate_format": 48,
                    "num_plates": 1,
                    "plate_types": {1: "Exposure"},
                },
            )
            self.assertEqual(
                command[:6],
                (
                    "/opt/pixi",
                    "run",
                    "--locked",
                    "-e",
                    "gui",
                    "genplate",
                ),
            )
            self.assertEqual(
                command[-3:],
                ("--", "--load-info", str(seed_path.resolve())),
            )

    def test_workspace_tabs_are_defined_in_stable_cells(self):
        source_path = Path(__file__).resolve().parents[1] / "main_hub.py"
        module = ast.parse(source_path.read_text(encoding="utf-8"))
        cell_functions = [
            node
            for node in module.body
            if isinstance(node, ast.FunctionDef)
            and any(
                isinstance(decorator, ast.Attribute)
                and decorator.attr == "cell"
                for decorator in node.decorator_list
            )
        ]

        tab_definition_cells = [
            function
            for function in cell_functions
            if any(
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "tabs"
                for node in ast.walk(function)
            )
        ]
        self.assertEqual(len(tab_definition_cells), 3)
        tab_cell_arguments = {
            tuple(argument.arg for argument in function.args.args)
            for function in tab_definition_cells
        }
        self.assertEqual(
            tab_cell_arguments,
            {
                (
                    "HUB_TAB_LABELS",
                    "HubName",
                    "get_workspace_tab",
                    "mo",
                    "set_workspace_tab",
                ),
                ("get_experiment_tab", "mo", "set_experiment_tab"),
                ("mo",),
            },
        )

        tab_value_consumers = [
            function
            for function in cell_functions
            if any(
                isinstance(node, ast.Attribute)
                and node.attr == "value"
                and isinstance(node.value, ast.Name)
                and node.value.id == "workspace_tabs"
                for node in ast.walk(function)
            )
        ]
        self.assertEqual(len(tab_value_consumers), 1)
        self.assertTrue(
            all(
                function not in tab_definition_cells
                for function in tab_value_consumers
            )
        )
        self.assertIsNot(tab_value_consumers[0], tab_definition_cells[0])

    def test_main_page_composition_uses_hub_panel_boundaries(self):
        source_path = Path(__file__).resolve().parents[1] / "main_hub.py"
        module = ast.parse(source_path.read_text(encoding="utf-8"))
        cell_functions = [
            node
            for node in module.body
            if isinstance(node, ast.FunctionDef)
            and any(
                isinstance(decorator, ast.Attribute)
                and decorator.attr == "cell"
                for decorator in node.decorator_list
            )
        ]
        page_cells = [
            function
            for function in cell_functions
            if any(
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and node.value.startswith("# Experiment main hub")
                for node in ast.walk(function)
            )
        ]
        self.assertEqual(len(page_cells), 1)
        page_cell = page_cells[0]
        self.assertEqual(
            {argument.arg for argument in page_cell.args.args},
            {
                "browse_panel",
                "experiment_hub_panel",
                "HubName",
                "mo",
                "plasmid_hub_panel",
                "refresh_runs",
                "run_selector",
                "selected_summary",
                "study_workspace_panel",
                "workspace_search_panel",
                "workspace_route",
                "workspace_tabs",
            },
        )
        self.assertLessEqual(page_cell.end_lineno - page_cell.lineno + 1, 50)

        for panel_name in (
            "experiment_hub_panel",
            "study_workspace_panel",
            "plasmid_hub_panel",
            "browse_panel",
        ):
            defining_cells = [
                function
                for function in cell_functions
                if any(
                    isinstance(node, ast.Name)
                    and isinstance(node.ctx, ast.Store)
                    and node.id == panel_name
                    for node in ast.walk(function)
                )
            ]
            self.assertEqual(len(defining_cells), 1)
            self.assertIsNot(defining_cells[0], page_cell)

    def test_plot_editor_dropdown_uses_its_display_key_as_initial_value(self):
        source_path = Path(__file__).resolve().parents[1] / "main_hub.py"
        module = ast.parse(source_path.read_text(encoding="utf-8"))
        selector_cells = [
            function
            for function in module.body
            if isinstance(function, ast.FunctionDef)
            and any(
                isinstance(node, ast.Name)
                and isinstance(node.ctx, ast.Store)
                and node.id == "plot_editor_selector"
                for node in ast.walk(function)
            )
        ]

        self.assertEqual(len(selector_cells), 1)
        source = ast.unparse(selector_cells[0])
        self.assertIn("value=next(iter(plot_editor_options), None)", source)
        self.assertNotIn("iter(plot_editor_options.values())", source)

    def test_plot_editor_save_control_reads_confirmation_in_a_separate_cell(self):
        source_path = Path(__file__).resolve().parents[1] / "main_hub.py"
        module = ast.parse(source_path.read_text(encoding="utf-8"))
        checkbox_cells = [
            function
            for function in module.body
            if isinstance(function, ast.FunctionDef)
            and any(
                isinstance(node, ast.Name)
                and isinstance(node.ctx, ast.Store)
                and node.id == "plot_editor_save_confirm"
                for node in ast.walk(function)
            )
        ]
        button_cells = [
            function
            for function in module.body
            if isinstance(function, ast.FunctionDef)
            and any(
                isinstance(node, ast.Name)
                and isinstance(node.ctx, ast.Store)
                and node.id == "plot_editor_save_button"
                for node in ast.walk(function)
            )
        ]

        self.assertEqual(len(checkbox_cells), 1)
        self.assertEqual(len(button_cells), 1)
        self.assertIsNot(checkbox_cells[0], button_cells[0])
        self.assertIn(
            "plot_editor_save_confirm",
            {argument.arg for argument in button_cells[0].args.args},
        )

    def test_successful_setup_handoff_selects_the_run_and_opens_process(self):
        source_path = Path(__file__).resolve().parents[1] / "main_hub.py"
        module = ast.parse(source_path.read_text(encoding="utf-8"))
        handoff_cells = [
            node
            for node in module.body
            if isinstance(node, ast.FunctionDef)
            and any(
                isinstance(argument, ast.arg)
                and argument.arg == "integrated_save_result"
                for argument in node.args.args
            )
            and any(
                isinstance(call, ast.Call)
                and isinstance(call.func, ast.Name)
                and call.func.id == "set_experiment_tab"
                for call in ast.walk(node)
            )
        ]

        self.assertEqual(len(handoff_cells), 1)
        source = ast.unparse(handoff_cells[0])
        self.assertIn("set_selected_run_name(integrated_save_result.run_path.name)", source)
        self.assertIn("set_experiment_tab('Process a run')", source)

    def test_config_catalog_includes_documented_active_and_commented_modules(self):
        catalog = discover_config_modules()
        by_key = module_catalog_by_key(catalog)

        expected = {
            "data_import:platereader_timeseries:extract_2_wavelengths_timeseries_data",
            "data_import:platereader_timeseries:extract_wavelength_2_source_timeseries_data",
            "df_transform:data_transform:df_transform_data",
            "df_transform:data_transform:df_transform_mix_data",
            "data_analysis:curve_fit:analyze_curve_fit",
            "data_analysis:stats:analyze_stats",
            "plotting:lum_graph:plot_lum_graph",
        }
        self.assertTrue(expected.issubset(by_key))
        self.assertEqual(
            by_key[
                "data_import:platereader_snap:extract_2_wavelengths_snap_data"
            ].params["plate_format"],
            96,
        )
        self.assertEqual(
            by_key[
                "plotting:lum_graph:plot_lum_graph"
            ].params["output_stem"],
            "lum_graphs",
        )

    def test_config_preview_builds_four_stages_and_inherits_plate_format(self):
        catalog = module_catalog_by_key(discover_config_modules())
        with tempfile.TemporaryDirectory() as tmpdir:
            run = Path(tmpdir) / "260723_config_test_r1"
            run.mkdir()
            (run / "gen_template_info.yaml").write_text(
                yaml.safe_dump(
                    {
                        "metadata": {
                            "experiment_name": run.name,
                            "plate_format": 48,
                        }
                    }
                ),
                encoding="utf-8",
            )
            (run / "master_config.yaml").write_text(
                yaml.safe_dump(
                    {
                        "data_file": None,
                        "reporting": {
                            "enabled": True,
                            "output_file": "custom_hub.html",
                        },
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )

            preview = build_master_config_preview(
                run,
                data_import=catalog[
                    "data_import:platereader_snap:extract_2_wavelengths_snap_data"
                ],
                df_transform=catalog[
                    "df_transform:data_transform:df_transform_data"
                ],
                plotting=catalog["plotting:lum_graph:plot_lum_graph"],
            )
            parsed = yaml.safe_load(preview.yaml_text)

            self.assertTrue(preview.valid, preview.issues)
            self.assertEqual(parsed["data_file"], f"{run.name}.xlsx")
            self.assertEqual(
                parsed["data_import"]["params"]["plate_format"],
                48,
            )
            self.assertEqual(parsed["data_import"]["params"]["row_num"], 6)
            self.assertEqual(
                parsed["data_analysis"],
                {"enabled": False, "scripts": []},
            )
            self.assertEqual(
                parsed["reporting"]["output_file"],
                "custom_hub.html",
            )
            stage_positions = [
                preview.yaml_text.index(f"STEP {index}:")
                for index in range(1, 5)
            ]
            self.assertEqual(stage_positions, sorted(stage_positions))

    def test_config_preview_preserves_analysis_selection_order(self):
        catalog = module_catalog_by_key(discover_config_modules())
        with tempfile.TemporaryDirectory() as tmpdir:
            run = Path(tmpdir) / "260723_analysis_test_r1"
            run.mkdir()
            preview = build_master_config_preview(
                run,
                data_import=catalog[
                    "data_import:platereader_timeseries:extract_2_wavelengths_timeseries_data"
                ],
                df_transform=catalog[
                    "df_transform:data_transform:df_transform_data"
                ],
                data_analysis=[
                    catalog["data_analysis:stats:analyze_stats"],
                    catalog["data_analysis:curve_fit:analyze_curve_fit"],
                ],
                plotting=catalog["plotting:lum_graph:plot_lum_graph"],
            )

            scripts = preview.config["data_analysis"]["scripts"]
            self.assertTrue(preview.valid, preview.issues)
            self.assertTrue(preview.config["data_analysis"]["enabled"])
            self.assertEqual(
                [script["file"] for script in scripts],
                ["stats", "curve_fit"],
            )

    def test_config_validation_rejects_incompatible_mixed_modules(self):
        catalog = module_catalog_by_key(discover_config_modules())
        with tempfile.TemporaryDirectory() as tmpdir:
            run = Path(tmpdir) / "260723_invalid_mix_r1"
            run.mkdir()
            preview = build_master_config_preview(
                run,
                data_import=catalog["data_import:platereader_mix:extract_mix_data"],
                df_transform=catalog[
                    "df_transform:data_transform:df_transform_data"
                ],
                plotting=catalog["plotting:line_graph:plot_line_graph"],
            )

            self.assertFalse(preview.valid)
            self.assertTrue(
                any(
                    issue.path == "df_transform.params.module_type"
                    for issue in preview.issues
                )
            )

    def test_yaml_editor_validates_and_preserves_parameter_edits(self):
        catalog = module_catalog_by_key(discover_config_modules())
        with tempfile.TemporaryDirectory() as tmpdir:
            run = Path(tmpdir) / "260723_edit_test_r1"
            run.mkdir()
            generated = build_master_config_preview(
                run,
                data_import=catalog[
                    "data_import:platereader_timeseries:extract_2_wavelengths_timeseries_data"
                ],
                df_transform=catalog[
                    "df_transform:data_transform:df_transform_data"
                ],
                plotting=catalog["plotting:lum_graph:plot_lum_graph"],
            )
            edited_text = generated.yaml_text.replace(
                "axes_titlesize: 18",
                "axes_titlesize: 24",
            )

            edited = parse_master_config_draft(
                edited_text,
                selections=generated.selections,
                expected_data_file=f"{run.name}.xlsx",
            )

            self.assertTrue(edited.valid, edited.issues)
            self.assertEqual(edited.yaml_text, edited_text)
            self.assertEqual(
                edited.config["plotting"]["params"]["line_plot"]["axes_titlesize"],
                24,
            )

    def test_yaml_editor_rejects_syntax_duplicates_and_module_changes(self):
        catalog = module_catalog_by_key(discover_config_modules())
        with tempfile.TemporaryDirectory() as tmpdir:
            run = Path(tmpdir) / "260723_invalid_edit_r1"
            run.mkdir()
            generated = build_master_config_preview(
                run,
                data_import=catalog[
                    "data_import:platereader_timeseries:extract_2_wavelengths_timeseries_data"
                ],
                df_transform=catalog[
                    "df_transform:data_transform:df_transform_data"
                ],
                plotting=catalog["plotting:lum_graph:plot_lum_graph"],
            )

            with self.assertRaisesRegex(ValueError, "duplicate key"):
                parse_master_config_draft(
                    generated.yaml_text + f"\ndata_file: {run.name}.xlsx\n",
                    selections=generated.selections,
                    expected_data_file=f"{run.name}.xlsx",
                )
            with self.assertRaisesRegex(ValueError, "YAML syntax error"):
                parse_master_config_draft("data_file: [unterminated")

            changed_module = parse_master_config_draft(
                generated.yaml_text.replace(
                    "module_type: plot_lum_graph",
                    "module_type: plot_line_graph",
                ),
                selections=generated.selections,
                expected_data_file=f"{run.name}.xlsx",
            )
            changed_data_file = parse_master_config_draft(
                generated.yaml_text.replace(
                    f"data_file: {run.name}.xlsx",
                    "data_file: wrong.xlsx",
                ),
                selections=generated.selections,
                expected_data_file=f"{run.name}.xlsx",
            )

            self.assertFalse(changed_module.valid)
            self.assertTrue(
                any(issue.path == "plotting" for issue in changed_module.issues)
            )
            self.assertFalse(changed_data_file.valid)
            self.assertTrue(
                any(issue.path == "data_file" for issue in changed_data_file.issues)
            )

    def test_config_writer_keeps_backup_and_writes_atomically(self):
        catalog = module_catalog_by_key(discover_config_modules())
        with tempfile.TemporaryDirectory() as tmpdir:
            experiment_root = Path(tmpdir) / "experiment_data"
            run = experiment_root / "260723_write_test_r1"
            run.mkdir(parents=True)
            old_text = "data_file: old.xlsx\n"
            (run / "master_config.yaml").write_text(old_text, encoding="utf-8")
            generated = build_master_config_preview(
                run,
                data_import=catalog[
                    "data_import:platereader_timeseries:extract_2_wavelengths_timeseries_data"
                ],
                df_transform=catalog[
                    "df_transform:data_transform:df_transform_data"
                ],
                plotting=catalog["plotting:lum_graph:plot_lum_graph"],
            )
            edited = parse_master_config_draft(
                generated.yaml_text.replace(
                    "axes_titlesize: 18",
                    "axes_titlesize: 25",
                ),
                selections=generated.selections,
                expected_data_file=f"{run.name}.xlsx",
            )

            result = write_master_config(
                run,
                edited,
                experiment_root=experiment_root,
            )

            self.assertTrue(result.changed)
            self.assertEqual(
                (run / "master_config.yaml").read_text(encoding="utf-8"),
                edited.yaml_text,
            )
            self.assertEqual(
                result.backup_path.read_text(encoding="utf-8"),
                old_text,
            )
            self.assertEqual(list(run.glob(".master_config.*.yaml")), [])

    def test_setup_panel_contains_config_builder_controls(self):
        source = (
            Path(__file__).resolve().parents[1] / "main_hub.py"
        ).read_text(encoding="utf-8")

        self.assertIn("config_view.build_config_selection_widgets", source)
        self.assertIn("Editable master_config.yaml draft", source)
        self.assertIn("parse_master_config_draft", source)
        self.assertIn("write_master_config", source)
        self.assertIn("config_view.ConfigBuilderState", source)
        self.assertIn("config_view.ConfigBuilderControls", source)
        self.assertIn("config_view.render_config_builder", source)

    def test_setup_panel_contains_integrated_plate_workflow(self):
        source = (
            Path(__file__).resolve().parents[1] / "main_hub.py"
        ).read_text(encoding="utf-8")

        self.assertIn("Start a new family", source)
        self.assertIn("Clone a previous family", source)
        self.assertIn("Edit a current run", source)
        self.assertIn('label="Add plate"', source)
        self.assertIn('label="Remove selected plate"', source)
        self.assertIn("setup_session.initialize_setup", source)
        self.assertIn("setup_session.add_setup_plate", source)
        self.assertIn("setup_session.remove_selected_setup_plate", source)
        self.assertIn("setup_session.prepare_setup_save", source)
        self.assertIn("setup_review_view.build_setup_review_widgets", source)
        self.assertIn("experimental_condition_plan_editor", source)
        self.assertIn("condition_plan_markdown", source)
        self.assertIn("condition_plan_csv", source)
        self.assertIn("condition_plan_rows=(", source)
        self.assertIn("experimental_condition_plan_editor.value", source)
        self.assertIn(
            "overwrite_existing=save_spec.overwrite_existing",
            source,
        )
        self.assertIn("setup_plate_view.build_setup_plate_widgets", source)
        self.assertIn("integrated_field_checks", source)
        self.assertIn('label="Check All"', source)
        self.assertIn('label="Uncheck All"', source)
        self.assertIn("integrated_plate_grid.keyboard_action", source)
        self.assertNotIn("Copy selected well(s)", source)
        self.assertNotIn("Paste into selection", source)
        self.assertIn("setup_review_view.build_setup_review_widgets", source)
        self.assertIn("save_integrated_setup", source)
        self.assertIn("setup_view.render_integrated_setup", source)
        self.assertIn("setup_view.SetupIdentityState", source)
        self.assertIn("setup_view.SetupLayoutState", source)
        self.assertIn("setup_view.SetupReviewState", source)
        self.assertIn("setup_view.render_legacy_setup", source)

        widget_source = (
            Path(__file__).resolve().parents[1]
            / "functions"
            / "main_hub"
            / "plate_widget.js"
        ).read_text(encoding="utf-8")
        self.assertIn("cell.getBoundingClientRect()", widget_source)
        self.assertIn(
            'window.addEventListener("mousemove", continueSelection)',
            widget_source,
        )
        self.assertIn(
            'grid.addEventListener("mouseover", continueSelection)',
            widget_source,
        )
        self.assertIn(
            'window.addEventListener("mouseup", finishSelection)',
            widget_source,
        )
        self.assertIn("handleHorizontalWheel", widget_source)
        self.assertIn('sendKeyboardAction("copy", event)', widget_source)
        self.assertIn('sendKeyboardAction("paste", event)', widget_source)

    def test_process_panel_contains_dependency_aware_stage_controls(self):
        source = (
            Path(__file__).resolve().parents[1] / "main_hub.py"
        ).read_text(encoding="utf-8")

        self.assertIn("process_controls_view.build_process_controls", source)
        self.assertIn("build_selective_pipeline_plan", source)
        self.assertIn(
            "pipeline_submission.prepare_pipeline_submission",
            source,
        )
        self.assertIn("stages=submission.stages", source)
        self.assertIn("enqueue_pipeline_job", source)
        self.assertIn("Search attempts and logs", source)
        self.assertIn("process_controls_view.build_selected_job_controls", source)
        self.assertIn("pipeline_job_rows", source)

        master_source = (
            Path(__file__).resolve().parents[1] / "master_main.py"
        ).read_text(encoding="utf-8")
        self.assertIn("MAIN_HUB_EVENT_PREFIX", master_source)
        self.assertIn('"stage_started"', master_source)
        self.assertIn('"stage_completed"', master_source)

    def test_browse_panel_contains_interactive_plot_workspace(self):
        source = (
            Path(__file__).resolve().parents[1] / "main_hub.py"
        ).read_text(encoding="utf-8")

        self.assertIn('"Run hub": ""', source)
        self.assertIn('"Edit a plot": ""', source)
        self.assertIn('"Rerun graphs": ""', source)
        self.assertIn('"Compare & restore": ""', source)
        self.assertIn("Editable plotting.params", source)
        self.assertIn("Queue all graphs → refresh report", source)
        self.assertIn("describe_run_artifacts", source)
        self.assertIn("render_run_artifacts", source)
        self.assertIn("list_svg_plot_downloads", source)
        self.assertIn("Prepare SVG preview", source)
        self.assertIn("Download SVG", source)
        self.assertIn("Build gallery previews", source)
        self.assertIn("Reload current plots", source)
        self.assertIn("plot_catalog_revision", source)
        self.assertIn("prepare_plot_previews", source)
        self.assertIn("All plot sets", source)
        self.assertIn("All condition scopes", source)
        self.assertIn("All plot types", source)
        self.assertIn("All data displays", source)
        self.assertIn("All Y-axis scales", source)
        self.assertIn("All temporal normalizations", source)
        self.assertIn("Export portable HTML report", source)
        self.assertNotIn("prepare_embedded_report", source)
        self.assertNotIn("RunHubWidget", source)
        self.assertNotIn("download_response", source)
        self.assertNotIn("Graph to export", source)
        self.assertIn("generate_plot_svg", source)
        self.assertIn("compare_plot_version", source)
        self.assertIn("preview_plot_editor", source)
        self.assertIn("save_plot_editor_preview", source)
        self.assertIn("Type time (h); snaps to nearest measured timepoint", source)
        self.assertIn("X-label rotation (degrees)", source)
        self.assertIn(
            "_selected_version_id = plot_version_selector.value",
            source,
        )
        self.assertIn(
            "_selected_plot_key = comparison_plot_selector.value",
            source,
        )
        self.assertNotIn("get_selected_comparison_plot", source)
        self.assertIn("restore_version_id=selected_plot_version.id", source)


if __name__ == "__main__":
    unittest.main()
