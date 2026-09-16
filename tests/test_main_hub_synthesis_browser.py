from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from functions.main_hub.synthesis_browser import (
    FamilySynthesisSnapshotError,
    discover_family_synthesis_snapshots,
    select_family_synthesis_snapshot,
)


class FamilySynthesisSnapshotBrowserTests(unittest.TestCase):
    @staticmethod
    def _snapshot(path: Path, scope: str, version: str) -> Path:
        destination = path / scope / f"{version}.md"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            f"""---
type: family-synthesis-snapshot
scope_id: {scope}
version: {version}
generated_at: 2026-09-16
family_ids:
  - alpha
included_run_ids:
  - 260101_alpha_r1
---

# {scope} {version}
""",
            encoding="utf-8",
        )
        return destination

    def test_discovers_snapshots_and_selects_scope_version(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            latest = self._snapshot(root, "alpha", "v2")
            self._snapshot(root, "alpha", "v1")

            snapshots = discover_family_synthesis_snapshots(root)

            self.assertEqual([snapshot.version for snapshot in snapshots], ["v2", "v1"])
            self.assertEqual(select_family_synthesis_snapshot(snapshots, "alpha:v2").path, latest.resolve())

    def test_rejects_invalid_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bad.md"
            path.write_text("# Not a snapshot\n", encoding="utf-8")

            with self.assertRaisesRegex(FamilySynthesisSnapshotError, "frontmatter"):
                discover_family_synthesis_snapshots(Path(temporary))
