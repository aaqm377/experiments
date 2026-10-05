from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

from functions.main_hub.integrated_setup import (
    create_setup_draft, propose_setup, save_integrated_setup, load_existing_setup_draft,
)
from functions.main_hub.controller import discover_runs
from functions.main_hub import run_rename
from functions.experiment_records.validation import validate_experiment_note
from functions.experiment_records.legacy_evidence import discover_canonical_notes
from functions.experiment_records.run_identity import identity_history, preserved_fit_identity
from functions.main_hub.views import setup_rename


class RunRenameTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.root = self.project / "experiment_data"
        proposal = propose_setup(mode="new", run_date="261005", family="rename_test", existing_runs=[])
        draft = create_setup_draft(proposal, plate_format=6, num_plates=1)
        self.run = save_integrated_setup(draft, experiment_root=self.root).run_path
        self.old = self.run.name
        self.new = "261006_updated_test_r2"

    def plan(self, name=None, source=None):
        return run_rename.plan_run_rename(source or self.run, name or self.new,
                                          experiment_root=self.root, project_root=self.project)

    def rename(self, plan=None):
        plan = plan or self.plan()
        return run_rename.rename_run(plan, confirmed=True, confirmed_name=plan.source.name,
                                     project_root=self.project)

    def test_updates_identity_and_layout_hash_preserving_binaries_and_old_links(self):
        binaries = {name: (self.run / name).read_bytes() for name in ("template.xlsx", "plate_setup.xlsx")}
        raw = self.run / "raw_data" / "acquisition.xlsx"
        raw.write_bytes(b"original acquisition")
        data = self.run / f"{self.old}.xlsx"
        data.write_bytes(b"original input")
        historical = self.run / "master_config.before-main-hub.yaml"
        historical.write_text(f"data_file: {self.old}.xlsx\n")
        original = (self.run / f"{self.old}.md").read_bytes()
        plan = self.plan()
        self.assertEqual(original, (self.run / f"{self.old}.md").read_bytes())
        self.assertFalse(plan.destination.exists())
        result = self.rename(plan)
        note = result.run_path / f"{self.new}.md"
        self.assertEqual(validate_experiment_note(note), ())
        metadata = yaml.safe_load(note.read_text().split("---", 2)[1])
        self.assertEqual(metadata["experiment_date"], "2026-10-06")
        self.assertEqual(metadata["family_id"], "updated-test")
        self.assertEqual(metadata["replicate"], 2)
        self.assertEqual(metadata["experiment_id"], "261006-updated-test-r2")
        self.assertIn(self.new, (result.run_path / "gen_template_info.yaml").read_text())
        self.assertIn(f"{self.new}.xlsx", (result.run_path / "master_config.yaml").read_text())
        self.assertIn(self.new, (result.run_path / "plate_layout.csv").read_text())
        self.assertEqual(load_existing_setup_draft(result.run_path, experiment_root=self.root).experiment_name, self.new)
        for name, data_bytes in binaries.items():
            self.assertEqual((result.run_path / name).read_bytes(), data_bytes)
        self.assertEqual(raw.read_bytes(), b"original acquisition")
        self.assertEqual((result.run_path / f"{self.new}.xlsx").read_bytes(), b"original input")
        self.assertIn(self.old, historical.read_text())
        self.assertEqual((self.run / f"{self.old}.md").resolve(), note)
        self.assertTrue(result.backup_path.is_dir())
        self.assertEqual([p.parent for p in discover_canonical_notes(self.root)], [result.run_path])

    def test_repeated_renames_keep_original_links_and_hide_aliases(self):
        first = self.rename()
        final_name = "261007_updated_test_r3"
        final = self.rename(self.plan(final_name, first.run_path))
        self.assertEqual((self.run / f"{self.old}.md").resolve(), final.run_path / f"{final_name}.md")
        self.assertEqual({record.name for record in discover_runs(self.root)}, {final_name})
        self.assertEqual(len(discover_canonical_notes(self.root)), 1)
        with self.assertRaises(ValueError):
            self.plan("261008_updated_test_r4", self.run)

    def test_invalid_names_collisions_and_confirmation(self):
        for name in (self.old, "../261006_bad_r1", "261332_bad_r1", "not-a-run", "261006_bad_r0"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.plan(name)
        (self.root / self.new).mkdir()
        with self.assertRaises(FileExistsError):
            self.plan()
        (self.root / self.new).rmdir()
        plan = self.plan()
        for confirmed, name in ((False, self.old), (True, "wrong")):
            with self.assertRaises(ValueError):
                run_rename.rename_run(plan, confirmed=confirmed, confirmed_name=name, project_root=self.project)
        self.assertTrue(self.run.is_dir())

    def test_active_jobs_locks_and_stale_previews(self):
        lock = self.run / ".main_hub_pipeline.lock"
        lock.touch()
        with self.assertRaises(ValueError):
            self.plan()
        lock.unlink()
        jobs = self.project / ".main_hub_jobs"
        jobs.mkdir()
        job = jobs / "test.json"
        job.write_text(json.dumps({"status": "queued", "run_path": str(self.run)}))
        with self.assertRaises(ValueError):
            self.plan()
        job.unlink()
        plan = self.plan()
        (self.run / "new-data.txt").write_text("concurrent update")
        with self.assertRaises(ValueError):
            self.rename(plan)
        self.assertFalse(plan.destination.exists())

    def test_rollback_restores_metadata_and_removes_aliases_on_dossier_failure(self):
        originals = {path.relative_to(self.run): path.read_bytes() for path in self.run.rglob("*") if path.is_file()}
        with patch.object(run_rename, "_dossier_updates", side_effect=ValueError("injected failure")):
            with self.assertRaisesRegex(ValueError, "injected failure"):
                self.rename()
        self.assertTrue(self.run.is_dir())
        self.assertFalse(self.run.is_symlink())
        self.assertFalse((self.root / self.new).exists())
        for relative, data in originals.items():
            self.assertEqual((self.run / relative).read_bytes(), data)
        self.assertEqual(identity_history(self.run), {})

    def test_family_dossier_preserves_curated_interpretation(self):
        from functions.experiment_records.family_synthesis import plan_family_syntheses, write_family_syntheses
        output = self.project / "docs/experiments/families"
        plans = plan_family_syntheses(discover_canonical_notes(self.root), output_directory=output)
        index = self.project / "docs/experiments/family-synthesis-index.md"
        write_family_syntheses(plans, index_path=index)
        dossier = plans[0].path
        dossier.write_text(dossier.read_text().replace("<!-- family-synthesis:curated-interpretation:start -->",
                          "<!-- family-synthesis:curated-interpretation:start -->\nReviewed custom interpretation."))
        self.rename()
        self.assertIn("Reviewed custom interpretation.", dossier.read_text())
        self.assertIn("Canonical records:** 0", dossier.read_text())
        self.assertIn(self.new, (output / "updated-test.md").read_text())
        self.assertNotIn(self.old, index.read_text())

    def test_preserved_fit_requires_original_identity_and_exact_hash(self):
        from functions.experiment_records.interactive_fit_evidence import list_interactive_fit_records
        directory = self.run / "results/interactive_fits"
        directory.mkdir(parents=True)
        path = directory / "IF01.json"
        payload = {"id": "IF01", "kind": "interactive_curve_fit", "run_id": self.old,
                   "source": {"condition_id": "test", "aggregate_column": "mean_signal"},
                   "selection": {"timepoints": [0, 1], "aggregate_values": [1, 2]},
                   "model": {"id": "linear"}, "data_fingerprint": "source"}
        path.write_text(json.dumps(payload))
        sidecar = directory / "IF01.svg.json"
        sidecar.write_text("immutable export sidecar")
        before = path.read_bytes()
        result = self.rename()
        moved = result.run_path / path.relative_to(self.run)
        self.assertEqual(moved.read_bytes(), before)
        self.assertEqual((result.run_path / sidecar.relative_to(self.run)).read_text(), "immutable export sidecar")
        self.assertEqual(len(list_interactive_fit_records(result.run_path)), 1)
        digest = run_rename._digest(before)
        self.assertTrue(preserved_fit_identity(result.run_path, moved, self.old, digest))
        self.assertFalse(preserved_fit_identity(result.run_path, moved, "unrelated", digest))
        self.assertFalse(preserved_fit_identity(result.run_path, moved, self.old, "changed"))
        moved.write_text(json.dumps({**payload, "title": "tampered"}))
        self.assertEqual(list_interactive_fit_records(result.run_path), ())

    def test_rename_widgets_and_panel_edit_only(self):
        draft = load_existing_setup_draft(self.run, experiment_root=self.root)
        widgets = setup_rename.build_rename_widgets(draft)
        self.assertEqual(widgets.name.value, self.old)
        self.assertFalse(widgets.confirm.value)
        import marimo as mo
        button = mo.ui.run_button(label="Rename saved run")
        panel = setup_rename.render_rename_panel(draft, widgets, button, self.plan(), None, None)
        self.assertIn("Rename saved run", panel.text)
        self.assertIn("Save layout", panel.text)
        self.assertNotIn("Rename saved run", setup_rename.render_rename_panel(None, widgets, button, None, None, None).text)

    def test_custom_title_and_record_id_with_bounded_references(self):
        from functions.experiment_records.validation import _split_frontmatter
        from functions.experiment_records.plate_layouts import _render_note
        note = self.run / f"{self.old}.md"
        metadata, body, _ = _split_frontmatter(note.read_text(), location=str(note))
        original_title = metadata["title"]
        metadata["title"] = "A scientist's custom title"
        body = body.replace("# " + original_title, "# " + metadata["title"], 1)
        old_id = metadata["experiment_id"]
        metadata["experiment_id"] = "custom-identity"
        note.write_text(_render_note(metadata, body.replace(old_id, "custom-identity")))
        manifest = self.run / "evidence/manifest.yaml"
        manifest.write_text(manifest.read_text().replace(old_id, "custom-identity"))
        result = self.rename()
        text = (result.run_path / f"{self.new}.md").read_text()
        self.assertIn("A scientist's custom title", text)
        self.assertNotIn("custom-identity", text)
        self.assertIn("261006-updated-test-r2", (result.run_path / "evidence/manifest.yaml").read_text())
        unchanged = self.old + "0"
        self.assertEqual(run_rename._replace_reference(unchanged, self.old, self.new, old_id, "new-id"), unchanged)

    def test_locked_fit_and_changed_dossier_reject_execution(self):
        import fcntl
        directory = self.run / "results/interactive_fits"
        directory.mkdir(parents=True)
        lock = directory / ".interactive_fit.lock"
        with lock.open("a+") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError, "active"):
                self.rename()
            fcntl.flock(handle, fcntl.LOCK_UN)
        plan = self.plan()
        path = plan.dossier_sources[-1][0]
        path.parent.mkdir(parents=True)
        path.write_text("A concurrently edited family index")
        with self.assertRaisesRegex(ValueError, "dossiers changed"):
            self.rename(plan)

    def test_injected_metadata_write_failure_rolls_back(self):
        plan = self.plan()
        original = run_rename._atomic_write
        failed = False

        def fail_once(path, data):
            nonlocal failed
            if path == plan.destination / "gen_template_info.yaml" and not failed:
                failed = True
                raise OSError("injected write error")
            return original(path, data)

        with patch.object(run_rename, "_atomic_write", side_effect=fail_once):
            with self.assertRaisesRegex(OSError, "injected write error"):
                self.rename(plan)
        for item in plan.changes:
            self.assertEqual(item.path.read_bytes(), item.before)
        self.assertFalse(self.run.is_symlink())
        self.assertFalse(plan.destination.exists())

    def test_plot_iterations_stay_reloadable_with_immutable_snapshot_bytes(self):
        from functions.main_hub.plot_iterations import save_plot_iteration, inspect_plot_iterations
        folder = self.run / "results/svg/lum_graphs"
        folder.mkdir(parents=True)
        (folder / "plot_index.json").write_text(json.dumps({
            "version": 1, "output_stem": "lum_graphs", "pdf_relative_path": "lum_graphs.pdf",
            "producer": {"stage": "plotting", "module": "lum_graph"},
            "plots": [{"key": "01_test", "page": 1, "title": "Test",
                       "svg_relative_path": "svg/lum_graphs/01_test.svg"}],
        }))
        saved = save_plot_iteration(self.run, "lum_graphs", "01_test",
                    svg='<svg xmlns="http://www.w3.org/2000/svg"><text>test</text></svg>',
                    overrides={"title": "Test"}, renderer={"name": "matplotlib"})
        originals = {p.relative_to(self.run): p.read_bytes() for p in (saved.artifact_path, saved.sidecar_path)}
        before_registry = json.loads((self.run / "results/plot_iterations/index.json").read_text())
        result = self.rename()
        for relative, data in originals.items():
            self.assertEqual((result.run_path / relative).read_bytes(), data)
        after_registry = json.loads((result.run_path / "results/plot_iterations/index.json").read_text())
        self.assertEqual(before_registry["baselines"], after_registry["baselines"])
        catalog = inspect_plot_iterations(result.run_path)
        self.assertEqual(catalog.plot("lum_graphs", "01_test").active_iteration, "v1")

    def test_canonical_and_companion_links_remain_valid_after_both_renames(self):
        from functions.experiment_records.validation import _split_frontmatter
        from functions.experiment_records.plate_layouts import _render_note
        from functions.experiment_records.mirror_notes import plan_mirror

        proposal = propose_setup(mode="new", run_date="261005", family="rename_test", existing_runs=[self.old])
        companion = save_integrated_setup(create_setup_draft(proposal, plate_format=6, num_plates=1),
                                         experiment_root=self.root).run_path
        canonical = self.run / f"{self.old}.md"
        metadata, body, _ = _split_frontmatter(canonical.read_text(), location=str(canonical))
        metadata["run_ids"].append(companion.name)
        canonical.write_text(_render_note(metadata, body))
        mirror_note = companion / f"{companion.name}.md"
        mirror_note.unlink()
        mirror = plan_mirror(canonical, local_run=companion.name, experiment_root=self.root)
        mirror_note.write_text(mirror.note_text)
        self.assertEqual(validate_experiment_note(mirror_note), ())
        first = self.rename()
        self.assertEqual(validate_experiment_note(mirror_note), ())
        self.assertIn(self.new, mirror_note.read_text())
        final_name = "261007_updated_test_r2_readout"
        second = self.rename(self.plan(final_name, companion))
        self.assertEqual(validate_experiment_note(second.run_path / f"{final_name}.md"), ())
        self.assertEqual(validate_experiment_note(first.run_path / f"{self.new}.md"), ())
        self.assertIn(final_name, (first.run_path / f"{self.new}.md").read_text())

    def test_internal_record_collision_does_not_overwrite_authored_files(self):
        existing = self.run / f"{self.new}.md"
        existing.write_text("An unrelated scientist-authored file")
        with self.assertRaises(FileExistsError):
            self.plan()
        self.assertEqual(existing.read_text(), "An unrelated scientist-authored file")


if __name__ == "__main__":
    unittest.main()
