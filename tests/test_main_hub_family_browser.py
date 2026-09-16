from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from functions.main_hub.family_browser import (
    FamilyDossierError,
    discover_family_dossiers,
    read_family_dossier,
    select_family_dossier,
)


class FamilyBrowserTests(unittest.TestCase):
    @staticmethod
    def _dossier(path: Path, family_id: str, *, interpretation: str = "") -> Path:
        content = f"""---
type: experiment-family-synthesis
family_id: {family_id}
record_role: generated-source-ledger
---

# Family {family_id} — Family synthesis

## Run progression

### 2026-08-01 — [260801_{family_id}_r1](../../../experiment_data/260801_{family_id}_r1/260801_{family_id}_r1.md)

## Source-linked conclusions

### C01 — One claim

## Recorded observations

### O01 — One observation

## Curated family interpretation

<!-- family-synthesis:curated-interpretation:start -->

{interpretation or '_Add a family-level interpretation here. Cite the supporting run, structured entry, and FNN figure; distinguish evidence from inference._'}

<!-- family-synthesis:curated-interpretation:end -->
"""
        dossier = path / f"{family_id}.md"
        dossier.write_text(content, encoding="utf-8")
        return dossier

    def test_discovers_and_summarizes_stage9_dossiers(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self._dossier(directory, "zeta")
            alpha = self._dossier(directory, "alpha", interpretation="Reviewed family interpretation.")

            dossiers = discover_family_dossiers(directory)

            self.assertEqual([dossier.family_id for dossier in dossiers], ["alpha", "zeta"])
            self.assertEqual([dossier.family_index for dossier in dossiers], ["Fa01", "Fa02"])
            self.assertEqual(dossiers[0].created_on, "2026-08-01")
            self.assertEqual(dossiers[0].run_ids, ("260801_alpha_r1",))
            self.assertEqual(dossiers[0].conclusion_count, 1)
            self.assertEqual(dossiers[0].observation_count, 1)
            self.assertTrue(dossiers[0].has_curated_interpretation)
            self.assertEqual(select_family_dossier(dossiers, "alpha").path, alpha.resolve())

    def test_rejects_non_stage9_dossier(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "not-a-dossier.md"
            path.write_text("# Not a dossier\n", encoding="utf-8")

            with self.assertRaisesRegex(FamilyDossierError, "frontmatter"):
                read_family_dossier(path)

    def test_indexes_families_by_first_canonical_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            early = self._dossier(directory, "later")
            early.write_text(
                early.read_text(encoding="utf-8").replace("2026-08-01", "2026-08-02"),
                encoding="utf-8",
            )
            self._dossier(directory, "earlier")

            dossiers = discover_family_dossiers(directory)

            self.assertEqual(
                [(dossier.family_index, dossier.family_id) for dossier in dossiers],
                [("Fa01", "earlier"), ("Fa02", "later")],
            )


if __name__ == "__main__":
    unittest.main()
