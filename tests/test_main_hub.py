from __future__ import annotations

import ast
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))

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

    def test_matching_and_copying_sources_use_data_run_naming(self):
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
            self.assertEqual(
                copied[0].name,
                "260721_copy_test_r1.xlsx",
            )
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
                gui_environment="DunlopLab_GUI",
                conda_executable="/opt/conda",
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
                command[:7],
                (
                    "/opt/conda",
                    "run",
                    "--no-capture-output",
                    "-n",
                    "DunlopLab_GUI",
                    "python",
                    str((root / "project" / "gen_template.py").resolve()),
                ),
            )
            self.assertEqual(command[-2:], ("--load-info", str(seed_path.resolve())))

    def test_workflow_tabs_are_defined_in_a_stable_cell(self):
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
        self.assertEqual(len(tab_definition_cells), 1)
        self.assertEqual(
            [argument.arg for argument in tab_definition_cells[0].args.args],
            ["mo"],
        )

        tab_value_consumers = [
            function
            for function in cell_functions
            if any(
                isinstance(node, ast.Attribute)
                and node.attr == "value"
                and isinstance(node.value, ast.Name)
                and node.value.id == "workflow_tabs"
                for node in ast.walk(function)
            )
        ]
        self.assertEqual(len(tab_value_consumers), 1)
        self.assertIsNot(tab_value_consumers[0], tab_definition_cells[0])


if __name__ == "__main__":
    unittest.main()
