from __future__ import annotations

import csv
import tempfile
import unittest
from dataclasses import replace
from io import BytesIO
from pathlib import Path

import yaml
from openpyxl import load_workbook

from functions.experiment_records.validation import validate_experiment_note
from functions.main_hub.integrated_setup import (
    BLANK_PRESET,
    apply_well_values,
    build_layout_clipboard,
    build_plate_setup_preview,
    clear_wells,
    create_setup_draft,
    load_existing_master_config,
    load_existing_setup_draft,
    next_replicate_number,
    paste_layout_clipboard,
    plate_grid_rows,
    plate_setup_cell_text,
    plate_widget_cells,
    prepare_well_editor_selection,
    propose_setup,
    remove_setup_plate,
    resize_setup_plates,
    save_integrated_setup,
    selected_cells_to_wells,
    selected_well_targets,
    selected_well_values,
    set_plate_type,
)


class _Cell:
    def __init__(self, row, column, value=None):
        self.row = row
        self.column = column
        self.value = value


class IntegratedSetupTests(unittest.TestCase):
    def test_proposals_advance_family_replicates_across_dates_and_suffixes(self):
        existing = [
            "260101_mag_test_r1",
            "260201_mag_test_r2_opaque",
            "260301_other_r8",
        ]

        self.assertEqual(next_replicate_number("mag_test", existing), 3)
        new_proposal = propose_setup(
            mode="new",
            run_date="260723",
            family="fresh_family",
            existing_runs=existing,
        )
        clone_proposal = propose_setup(
            mode="clone",
            run_date="260723",
            family="",
            existing_runs=existing,
            source_run=Path("/tmp/260201_mag_test_r2_opaque"),
        )

        self.assertEqual(new_proposal.experiment_name, "260723_fresh_family_r1")
        self.assertEqual(clone_proposal.experiment_name, "260723_mag_test_r3")
        self.assertEqual(clone_proposal.replicate, 3)

    def test_plate_grid_selection_apply_and_clear_use_canonical_records(self):
        proposal = propose_setup(
            mode="new",
            run_date="260723",
            family="layout_test",
            existing_runs=[],
        )
        draft = create_setup_draft(
            proposal,
            plate_format=6,
            num_plates=1,
        )
        selected = selected_cells_to_wells(
            [_Cell(0, "1"), _Cell(1, "3"), _Cell(0, "Row")],
            plate=1,
            plate_format=6,
        )
        updated = apply_well_values(
            draft,
            selected,
            {
                "condition": "test",
                "selection": "cm",
                "replicate": 2,
            },
        )
        grid = plate_grid_rows(updated, 1)

        self.assertEqual(selected, ((1, "A1"), (1, "B3")))
        self.assertIn("test", grid[0]["1"])
        self.assertIn("cm", grid[1]["3"])
        self.assertEqual(grid[0]["1"].splitlines()[-1], "Rep2")

        cleared = clear_wells(updated, [(1, "A1")])
        cleared_grid = plate_grid_rows(cleared, 1)
        self.assertEqual(cleared_grid[0]["1"], "A1")
        self.assertIn("test", cleared_grid[1]["3"])

    def test_widget_cells_targets_and_single_selection_values(self):
        proposal = propose_setup(
            mode="new",
            run_date="260724",
            family="widget_test",
            existing_runs=[],
        )
        draft = create_setup_draft(proposal, plate_format=6, num_plates=1)
        draft = apply_well_values(
            draft,
            [(1, "A2")],
            {
                "condition": "selected",
                "selection": "kan",
                "replicate": 3,
            },
        )

        cells = plate_widget_cells(draft, 1)
        targets = selected_well_targets(
            ["A2", "B3", "Z9"],
            plate=1,
            plate_format=6,
        )
        values = selected_well_values(draft, [(1, "A2")])

        a2 = next(cell for cell in cells if cell["well"] == "A2")
        self.assertEqual(a2["color"], "#fade57")
        self.assertIn("selected", a2["text"])
        self.assertEqual(a2["text"].splitlines()[-1], "Rep3")
        self.assertTrue(a2["summary"].endswith("\nRep3"))
        self.assertEqual(targets, ((1, "A2"), (1, "B3")))
        self.assertEqual(values["condition"], "selected")
        self.assertEqual(values["replicate"], 3)

    def test_plate_replicate_labels_are_display_only_and_omit_unassigned_wells(self):
        proposal = propose_setup(
            mode="new", run_date="260930", family="rep_label", existing_runs=[]
        )
        draft = create_setup_draft(proposal, plate_format=6, num_plates=1)
        for well, replicate in (("A1", 1), ("A2", 2), ("A3", 3)):
            draft = apply_well_values(
                draft, [(1, well)], {"condition": "sample", "replicate": replicate}
            )
        # Workbook-loaded integral floats should not display as Rep2.0.
        records = [dict(record) for record in draft.records]
        next(record for record in records if record["well"] == "A2")["replicate"] = 2.0
        draft = replace(draft, records=tuple(records))
        original_records = tuple(dict(record) for record in draft.records)
        cells = {cell["well"]: cell for cell in plate_widget_cells(draft, 1)}
        grid = plate_grid_rows(draft, 1)
        for column in (1, 2, 3):
            expected = f"sample\nRep{column}"
            self.assertEqual(cells[f"A{column}"]["text"], expected)
            self.assertEqual(grid[0][str(column)], expected)
        self.assertNotIn("Rep", cells["B1"]["text"])
        self.assertEqual(draft.records, original_records)
        self.assertEqual(plate_setup_cell_text(draft.records[0]), "sample")

    def test_well_editor_selection_handles_missing_and_selected_drafts(self):
        unavailable = prepare_well_editor_selection(
            None,
            ["A1"],
            plate=1,
        )
        self.assertFalse(unavailable.available)
        self.assertEqual(unavailable.targets, ())
        self.assertEqual(unavailable.values, {})

        proposal = propose_setup(
            mode="new",
            run_date="260724",
            family="editor_test",
            existing_runs=[],
        )
        draft = create_setup_draft(proposal, plate_format=6, num_plates=1)
        draft = apply_well_values(
            draft,
            [(1, "A2")],
            {
                "condition": "selected",
                "selection": "kan",
                "replicate": 4,
            },
        )

        selection = prepare_well_editor_selection(
            draft,
            ["A2", "Z9", "A2"],
            plate=1,
        )

        self.assertTrue(selection.available)
        self.assertEqual(selection.targets, ((1, "A2"),))
        self.assertEqual(selection.values["condition"], "selected")
        self.assertEqual(selection.values["replicate"], 4)

    def test_single_and_block_clipboards_match_gen_template_paste_rules(self):
        proposal = propose_setup(
            mode="new",
            run_date="260724",
            family="clipboard_test",
            existing_runs=[],
        )
        draft = create_setup_draft(proposal, plate_format=96, num_plates=1)
        source_values = {
            "B2": {"condition": "A", "selection": "kan", "replicate": 1},
            "B3": {"condition": "B", "selection": "amp", "replicate": 2},
            "C2": {"condition": "C", "selection": "cm", "replicate": 3},
        }
        for well, values in source_values.items():
            draft = apply_well_values(draft, [(1, well)], values)

        single = build_layout_clipboard(draft, [(1, "B2")])
        single_paste, single_count = paste_layout_clipboard(
            draft,
            [(1, "A1"), (1, "A2")],
            single,
        )
        self.assertEqual(single_count, 2)
        self.assertEqual(
            selected_well_values(single_paste, [(1, "A1")])["condition"],
            "A",
        )

        block = build_layout_clipboard(
            draft,
            [(1, "B2"), (1, "B3"), (1, "C2")],
        )
        block_paste, block_count = paste_layout_clipboard(
            draft,
            [(1, "E5")],
            block,
        )
        self.assertEqual(block_count, 3)
        self.assertEqual(
            selected_well_values(block_paste, [(1, "E5")])["condition"],
            "A",
        )
        self.assertEqual(
            selected_well_values(block_paste, [(1, "E6")])["condition"],
            "B",
        )
        self.assertEqual(
            selected_well_values(block_paste, [(1, "F5")])["condition"],
            "C",
        )
        with self.assertRaisesRegex(ValueError, "outside the plate"):
            paste_layout_clipboard(draft, [(1, "H12")], block)

    def test_clone_inherits_layout_plate_types_and_config(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            source = root / "260701_clone_family_r2"
            source.mkdir()
            source_spec = {
                "metadata": {
                    "experiment_name": source.name,
                    "plate_format": 6,
                    "num_plates": 2,
                    "plate_types": {1: "Exposure", 2: "Readout"},
                },
                "layout_columns": [
                    "plate",
                    "well",
                    "row",
                    "col",
                    "condition",
                    "inducer_1",
                ],
                "layout_records": [
                    {
                        "plate": 1,
                        "well": "A1",
                        "row": "A",
                        "col": 1,
                        "condition": "source",
                        "inducer_1": "IPTG",
                    }
                ],
            }
            (source / "gen_template_info.yaml").write_text(
                yaml.safe_dump(source_spec, sort_keys=False),
                encoding="utf-8",
            )
            (source / "master_config.yaml").write_text(
                "data_file: old.xlsx\nplotting:\n  file: lum_graph\n",
                encoding="utf-8",
            )
            proposal = propose_setup(
                mode="clone",
                run_date="260723",
                family="",
                existing_runs=[source],
                source_run=source,
            )

            draft = create_setup_draft(proposal)

            self.assertEqual(draft.experiment_name, "260723_clone_family_r3")
            self.assertEqual(draft.plate_format, 6)
            self.assertEqual(draft.plate_types, ("Exposure", "Readout"))
            self.assertEqual(len(draft.records), 12)
            first = next(record for record in draft.records if record["well"] == "A1")
            self.assertEqual(first["condition"], "source")
            self.assertEqual(first["parameter_1"], "IPTG")

    def test_plate_resize_preserves_retained_plates_and_adds_blank_plate(self):
        proposal = propose_setup(
            mode="new",
            run_date="260724",
            family="resize_test",
            existing_runs=[],
        )
        draft = create_setup_draft(
            proposal,
            plate_format=6,
            num_plates=2,
            default_plate_type="Exposure",
        )
        draft = apply_well_values(
            draft,
            [(1, "A1"), (2, "B3")],
            {"condition": "retained"},
        )

        expanded = resize_setup_plates(
            draft,
            3,
            default_plate_type="Readout",
        )

        self.assertEqual(
            expanded.plate_types,
            ("Exposure", "Exposure", "Readout"),
        )
        self.assertEqual(len(expanded.records), 18)
        self.assertEqual(
            selected_well_values(expanded, [(1, "A1")])["condition"],
            "retained",
        )
        self.assertIsNone(
            selected_well_values(expanded, [(3, "A1")])["condition"]
        )

        reduced = resize_setup_plates(expanded, 1)
        self.assertEqual(reduced.num_plates, 1)
        self.assertEqual(len(reduced.records), 6)
        self.assertEqual(
            selected_well_values(reduced, [(1, "A1")])["condition"],
            "retained",
        )
        self.assertFalse(
            any(record["plate"] == 2 for record in reduced.records)
        )

    def test_remove_selected_plate_renumbers_later_plate_records(self):
        proposal = propose_setup(
            mode="new",
            run_date="260724",
            family="remove_plate_test",
            existing_runs=[],
        )
        draft = create_setup_draft(
            proposal,
            plate_format=6,
            num_plates=3,
            default_plate_type="Exposure",
        )
        draft = set_plate_type(draft, 3, "Readout")
        draft = apply_well_values(
            draft,
            [(3, "B2")],
            {"condition": "former plate three"},
        )

        updated = remove_setup_plate(draft, 2)

        self.assertEqual(updated.num_plates, 2)
        self.assertEqual(updated.plate_types, ("Exposure", "Readout"))
        self.assertEqual(
            selected_well_values(updated, [(2, "B2")])["condition"],
            "former plate three",
        )
        with self.assertRaisesRegex(ValueError, "at least one plate"):
            remove_setup_plate(
                create_setup_draft(proposal, plate_format=6, num_plates=1),
                1,
            )

    def test_workbook_preview_is_generated_from_current_layout_before_save(self):
        proposal = propose_setup(
            mode="new",
            run_date="260723",
            family="preview_test",
            existing_runs=[],
        )
        draft = create_setup_draft(
            proposal,
            plate_format=6,
            num_plates=2,
            default_plate_type="Exposure",
        )
        draft = set_plate_type(draft, 2, "Readout")
        draft = apply_well_values(
            draft,
            [(1, "A1")],
            {
                "condition": "blank",
                "selection": "cm",
                "parameter_1": "IPTG",
                "parameter_1_value": "10",
                "parameter_1_units": "µM",
            },
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            preview = build_plate_setup_preview(draft, preview_root=tmpdir)

            self.assertTrue(preview.workbook_path.is_file())
            self.assertEqual(
                [sheet.name for sheet in preview.sheets],
                ["Exposure #1", "Readout #1"],
            )
            self.assertIn("blank", preview.sheets[0].rows[0]["1"])
            self.assertIn("IPTG (10 µM)", preview.sheets[0].rows[0]["1"])
            self.assertEqual(
                preview.sheets[0].fills[0]["1"],
                "#99CCFF",
            )
            workbook = load_workbook(
                BytesIO(preview.workbook_path.read_bytes())
            )
            self.assertEqual(
                workbook["Exposure #1"]["B3"].fill.start_color.rgb,
                "FF99CCFF",
            )
            workbook.close()
            config_text = (
                preview.workbook_path.parent / "master_config.yaml"
            ).read_text(encoding="utf-8")
            self.assertIn(
                f"data_file: {draft.experiment_name}.xlsx",
                config_text,
            )

    def test_save_writes_complete_run_and_refuses_existing_target(self):
        proposal = propose_setup(
            mode="new",
            run_date="260723",
            family="save_test",
            existing_runs=[],
        )
        draft = create_setup_draft(proposal, plate_format=6, num_plates=1)
        draft = apply_well_values(draft, [(1, "B2")], BLANK_PRESET)

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "experiment_data"
            result = save_integrated_setup(
                draft,
                experiment_root=root,
                condition_plan_rows=[
                    {
                        "Condition": "induced",
                        "Reporter": "RFP",
                        "Selection": "kan",
                        "Inducer 1": "IPTG",
                        "Inducer 1 Concentration": "20 µM",
                        "Inducer 2": "",
                        "Inducer 2 Concentration": "",
                        "Note": "planning reference",
                    }
                ],
            )

            self.assertEqual(result.run_path.name, "260723_save_test_r1")
            self.assertTrue((result.run_path / "raw_data").is_dir())
            self.assertTrue(all(path.is_file() for path in result.files))
            self.assertTrue(
                (result.run_path / "260723_save_test_r1.md").is_file()
            )
            self.assertTrue(
                (result.run_path / "evidence" / "manifest.yaml").is_file()
            )
            note_text = (
                result.run_path / "260723_save_test_r1.md"
            ).read_text(encoding="utf-8")
            self.assertIn("## Condition plan", note_text)
            self.assertIn("| induced | RFP | kan | IPTG | 20 µM |", note_text)
            self.assertNotIn("Plate summary has not been generated", note_text)
            self.assertIn("### Plate 1 —", note_text)
            self.assertIn(
                "[Open the normalized one-row-per-well plate layout]",
                note_text,
            )
            self.assertLess(
                note_text.index("## Condition plan"),
                note_text.index("## Plate setup"),
            )
            plate_layout_path = result.run_path / "plate_layout.csv"
            self.assertTrue(plate_layout_path.is_file())
            with plate_layout_path.open(encoding="utf-8", newline="") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 6)
            self.assertEqual(
                validate_experiment_note(
                    result.run_path / "260723_save_test_r1.md"
                ),
                (),
            )
            spec = yaml.safe_load(
                (result.run_path / "gen_template_info.yaml").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(
                spec["metadata"]["experiment_name"],
                draft.experiment_name,
            )
            with self.assertRaises(FileExistsError):
                save_integrated_setup(draft, experiment_root=root)

    def test_edit_existing_run_overwrites_setup_only_after_confirmation(self):
        proposal = propose_setup(
            mode="new",
            run_date="260724",
            family="edit_test",
            existing_runs=[],
        )
        draft = create_setup_draft(proposal, plate_format=6, default_plate_type="Exposure")

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "experiment_data"
            created = save_integrated_setup(draft, experiment_root=root)
            raw_file = created.run_path / "raw_data" / "reader.xlsx"
            raw_file.write_bytes(b"raw")
            result_file = created.run_path / "results" / "analysis.csv"
            result_file.parent.mkdir()
            result_file.write_text("preserve me", encoding="utf-8")

            editable = load_existing_setup_draft(
                created.run_path,
                experiment_root=root,
            )
            original_config = load_existing_master_config(
                created.run_path,
                experiment_root=root,
            )
            editable = resize_setup_plates(
                editable,
                2,
                default_plate_type="Readout",
            )
            edited_config = original_config + "\nedit_marker: true\n"

            with self.assertRaisesRegex(
                FileExistsError,
                "explicit overwrite confirmation",
            ):
                save_integrated_setup(
                    editable,
                    experiment_root=root,
                    master_config_text=edited_config,
                )

            result = save_integrated_setup(
                editable,
                experiment_root=root,
                master_config_text=edited_config,
                overwrite_existing=True,
            )

            self.assertTrue(result.overwritten)
            self.assertTrue(result.backup_path.is_dir())
            with (created.run_path / "template.xlsx").open("rb") as handle:
                template = load_workbook(handle, read_only=True)
                self.assertEqual(list(template["Plate map"].values)[1:], [
                    ("Sheet1", "Exposure #1", "Exposure", None),
                    ("Sheet2", "Readout #1", "Readout", 1),
                ])
                template.close()
            self.assertTrue(
                (result.backup_path / "plate_setup.xlsx").is_file()
            )
            self.assertEqual(raw_file.read_bytes(), b"raw")
            self.assertEqual(
                result_file.read_text(encoding="utf-8"),
                "preserve me",
            )
            self.assertIn(
                "edit_marker: true",
                (created.run_path / "master_config.yaml").read_text(
                    encoding="utf-8"
                ),
            )
            saved_spec = yaml.safe_load(
                (created.run_path / "gen_template_info.yaml").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(saved_spec["metadata"]["num_plates"], 2)
            self.assertEqual(
                saved_spec["metadata"]["plate_types"][2],
                "Readout",
            )
            plate_layout_path = created.run_path / "plate_layout.csv"
            with plate_layout_path.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 12)
            self.assertEqual({row["plate"] for row in rows}, {"1", "2"})
            edited_note = created.run_path / "260724_edit_test_r1.md"
            self.assertIn(
                "### Plate 2 — Readout Plate #1",
                edited_note.read_text(encoding="utf-8"),
            )
            self.assertEqual(validate_experiment_note(edited_note), ())


if __name__ == "__main__":
    unittest.main()
