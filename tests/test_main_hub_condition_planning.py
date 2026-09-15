from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from functions.main_hub.condition_planning import (
    CONDITION_PLAN_COLUMNS,
    condition_plan_csv,
    condition_plan_editor_rows,
    condition_plan_markdown,
    condition_plan_table_markdown,
    empty_condition_plan,
    load_condition_plan_from_note,
    normalize_condition_plan,
    write_condition_plan_to_note,
)


class MainHubConditionPlanningTests(unittest.TestCase):
    def test_empty_and_normalized_rows_keep_the_declared_columns(self):
        rows = empty_condition_plan(2)
        rows[0]["Condition"] = "induced"
        rows[0]["Inducer 1 Concentration"] = "20 µM"

        normalized = normalize_condition_plan(rows)

        self.assertEqual(len(normalized), 1)
        self.assertEqual(tuple(normalized[0]), CONDITION_PLAN_COLUMNS)
        self.assertEqual(normalized[0]["Condition"], "induced")

    def test_markdown_and_csv_exports_use_the_same_planning_layout(self):
        rows = [
            {
                "Condition": "A | B",
                "Reporter": "RFP",
                "Selection": "kan/amp",
                "Inducer 1": "IPTG",
                "Inducer 1 Concentration": "10 µM",
                "Inducer 2": "aTc",
                "Inducer 2 Concentration": "20 ng/mL",
                "Note": "control",
            }
        ]

        table = condition_plan_table_markdown(rows)
        document = condition_plan_markdown(rows, title="260801_test_r1")
        csv_text = condition_plan_csv(rows).decode("utf-8-sig")

        self.assertIn("| Condition | Reporter | Selection |", table)
        self.assertIn("A \\| B", table)
        self.assertIn("Planning reference only", document)
        self.assertTrue(csv_text.startswith("Condition,Reporter,Selection,"))

    def test_note_embedding_is_separate_from_the_plate_setup_section(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note = Path(tmpdir) / "run.md"
            note.write_text(
                "# Run\n\n"
                "## Protocol deviations\n\n_None._\n\n"
                "## Plate setup\n\n"
                "<!-- generated:plate-setup:start -->\n\n"
                "Plate output\n\n"
                "<!-- generated:plate-setup:end -->\n\n"
                "## Results\n",
                encoding="utf-8",
            )
            rows = [{"Condition": "first", "Reporter": "GFP"}]

            self.assertTrue(write_condition_plan_to_note(note, rows))
            first = note.read_text(encoding="utf-8")
            self.assertLess(first.index("## Condition plan"), first.index("## Plate setup"))
            self.assertIn("| first | GFP |", first)
            self.assertIn("Plate output", first)

            self.assertTrue(
                write_condition_plan_to_note(
                    note,
                    [{"Condition": "revised", "Reporter": "RFP"}],
                )
            )
            revised = note.read_text(encoding="utf-8")
            self.assertEqual(revised.count("## Condition plan"), 1)
            self.assertIn("| revised | RFP |", revised)
            self.assertNotIn("| first | GFP |", revised)

    def test_saved_plan_round_trips_into_padded_editor_rows(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note = Path(tmpdir) / "run.md"
            note.write_text(
                "# Run\n\n## Plate setup\n\n"
                "<!-- generated:plate-setup:start -->\n\n"
                "<!-- generated:plate-setup:end -->\n",
                encoding="utf-8",
            )
            rows = [
                {
                    "Condition": "A | B",
                    "Reporter": "RFP",
                    "Note": "line one\nline two",
                }
            ]
            write_condition_plan_to_note(note, rows)

            loaded = load_condition_plan_from_note(note)
            editor_rows = condition_plan_editor_rows(loaded)

            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0]["Condition"], "A | B")
            self.assertEqual(loaded[0]["Note"], "line one\nline two")
            self.assertEqual(len(editor_rows), 6)
            self.assertEqual(editor_rows[0]["Reporter"], "RFP")
            self.assertTrue(all(not any(row.values()) for row in editor_rows[1:]))

    def test_editor_rows_keep_plans_larger_than_the_minimum(self):
        rows = [{"Condition": f"condition-{index}"} for index in range(7)]

        editor_rows = condition_plan_editor_rows(rows)

        self.assertEqual(len(editor_rows), 7)
        self.assertEqual(editor_rows[-1]["Condition"], "condition-6")


if __name__ == "__main__":
    unittest.main()
