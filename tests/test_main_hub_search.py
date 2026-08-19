from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from functions.main_hub.search import (
    build_workspace_search_index,
    search_workspace,
    select_search_result,
)


class WorkspaceSearchTests(unittest.TestCase):
    def test_searches_runs_dossiers_and_studies(self):
        run = SimpleNamespace(
            name="260804_mag_test_r3",
            status="Completed",
            run_date="260804",
            import_file="platereader",
            import_module="extract_data",
            raw_files=(Path("260804.xlsx"),),
        )
        dossier = SimpleNamespace(
            family_id="mag-test",
            title="Mag Test",
            run_ids=("260804_mag_test_r3",),
            conclusion_count=2,
            has_curated_interpretation=True,
            body="Magnetic field response and F01 evidence.",
        )
        study = SimpleNamespace(
            source=SimpleNamespace(family_id="mag-test", title="Mag Test"),
            source_is_current=False,
            path=Path("/tmp/mag-test.md"),
            text="Study question: does magnetic exposure change output?",
        )
        index = build_workspace_search_index((run,), (dossier,), (study,))

        results = search_workspace(index, "magnetic")

        self.assertEqual([result.kind for result in results], ["Family dossier", "Family study"])
        self.assertTrue(results[1].detail.startswith("source stale"))
        self.assertEqual(select_search_result(results, results[0].key), results[0])

    def test_blank_and_multitoken_queries_are_deterministic(self):
        index = build_workspace_search_index(
            (
                SimpleNamespace(
                    name="260804_mag_test_r3",
                    status="Completed",
                    run_date="260804",
                    import_file=None,
                    import_module=None,
                    raw_files=(),
                ),
            ),
            (),
            (),
        )
        self.assertEqual(search_workspace(index, ""), ())
        self.assertEqual(search_workspace(index, "mag 260804")[0].target_id, "260804_mag_test_r3")


if __name__ == "__main__":
    unittest.main()
