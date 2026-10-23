"""Save safety: unchanged content, bounded distinct history and rollback."""
from pathlib import Path
import json
import shutil
import tempfile
import unittest
from copy import copy
from unittest.mock import patch
from zipfile import ZipFile, ZIP_STORED

from openpyxl import load_workbook
from functions.main_hub.integrated_setup import (
    create_setup_draft, propose_setup, save_integrated_setup,
    load_existing_setup_draft, load_existing_master_config, apply_well_values,
)
from functions.main_hub.setup_persistence import SETUP_FILES, prune_setup_backups, file_fingerprint
from functions.main_hub.condition_planning import load_condition_plan_from_note


class SetupSavePersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        draft = create_setup_draft(propose_setup(mode="new", run_date="261023", family="save_safety", existing_runs=[]), plate_format=6, num_plates=1)
        self.run = save_integrated_setup(draft, experiment_root=self.root).run_path
        self.edit = load_existing_setup_draft(self.run, experiment_root=self.root)
        self.config = load_existing_master_config(self.run, experiment_root=self.root)

    def save(self, draft=None, **kwargs):
        return save_integrated_setup(draft or self.edit, experiment_root=self.root,
            overwrite_existing=True, master_config_text=kwargs.pop("master_config_text", self.config), **kwargs)

    def inventory(self):
        return {str(p.relative_to(self.run)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.run.rglob('*') if p.is_file() and 'setup_backups' not in p.parts}

    def test_unchanged_retries_do_not_touch_files_or_create_backups(self):
        before = self.inventory()
        for _ in range(3):
            result = self.save()
            self.assertTrue(result.unchanged)
            self.assertIsNone(result.backup_path)
        self.assertEqual(before, self.inventory())
        self.assertFalse((self.run / 'setup_backups').exists())
        self.assertFalse(list(self.root.glob('.261023_save_safety_r1.*')))

    def test_zip_packaging_and_workbook_clock_changes_are_not_new_versions(self):
        book = self.run / 'plate_setup.xlsx'
        original = file_fingerprint(book)
        with ZipFile(book) as archive:
            entries = {n: archive.read(n) for n in archive.namelist()}
        # Change ZIP metadata/compression plus only the XML clock fields.
        from xml.etree import ElementTree as ET
        core = ET.fromstring(entries['docProps/core.xml'])
        for child in core:
            if child.tag.endswith(('}created', '}modified')):
                child.text = '2030-01-01T00:00:00Z'
        entries['docProps/core.xml'] = ET.tostring(core)
        with ZipFile(book, 'w', compression=ZIP_STORED) as archive:
            for n, data in reversed(list(entries.items())):
                archive.writestr(n, data)
        self.assertEqual(original, file_fingerprint(book))
        before = self.inventory()
        self.assertTrue(self.save().unchanged)
        self.assertEqual(before, self.inventory())
        # Formatting is still meaningful content.
        wb = load_workbook(book)
        font = copy(wb.active['A1'].font)
        font.bold = True
        wb.active['A1'].font = font
        wb.save(book)
        self.assertNotEqual(original, file_fingerprint(book))
        self.assertFalse(self.save().unchanged)

    def test_condition_plan_only_edit_is_saved_once_and_snapshotted(self):
        before = {n: (self.run/n).stat().st_mtime_ns for n in SETUP_FILES}
        rows = [{'Condition': 'new plan', 'Reporter': 'reporter'}]
        first = self.save(condition_plan_rows=rows)
        self.assertFalse(first.unchanged)
        self.assertIsNotNone(first.backup_path)
        self.assertEqual(json.loads((first.backup_path/'condition_plan.json').read_text()), [])
        self.assertEqual(before, {n: (self.run/n).stat().st_mtime_ns for n in SETUP_FILES})
        self.assertTrue(load_condition_plan_from_note(self.run/f'{self.run.name}.md'))
        self.assertTrue(self.save(condition_plan_rows=rows).unchanged)
        self.assertEqual(len(list((self.run/'setup_backups').iterdir())), 1)
        # Empty plans preserve the established non-empty plan convention.
        self.assertTrue(self.save(condition_plan_rows=[]).unchanged)

    def test_real_edits_keep_latest_ten_versions_without_touching_raw_or_results(self):
        raw=self.run/'raw_data/reader.xlsx';raw.write_bytes(b'raw acquisition')
        result=self.run/'results/output.csv';result.parent.mkdir();result.write_bytes(b'results')
        paths=[]
        for i in range(12):
            changed=apply_well_values(self.edit,[(1,'A1')],{'condition': f'condition-{i}'})
            saved=self.save(changed)
            self.assertFalse(saved.unchanged)
            paths.append(saved.backup_path)
            self.assertTrue(self.save(changed).unchanged)
        retained=sorted((self.run/'setup_backups').iterdir())
        self.assertEqual(retained, paths[-10:])
        self.assertEqual(raw.read_bytes(),b'raw acquisition')
        self.assertEqual(result.read_bytes(),b'results')

    def test_retention_deduplicates_semantic_snapshots_and_preserves_unknown_history(self):
        first=self.save(master_config_text=self.config+'\nmarker: 1\n').backup_path
        duplicate=first.parent/'20990101-000000-000000';shutil.copytree(first,duplicate)
        unknown=first.parent/'manual-history';unknown.mkdir();(unknown/'note.txt').write_text('keep')
        incomplete=first.parent/'20990101-000001-000000';incomplete.mkdir()
        prune_setup_backups(self.run)
        self.assertFalse(first.exists())
        self.assertTrue(duplicate.exists())
        self.assertTrue(unknown.exists())
        self.assertTrue(incomplete.exists())

    def test_replace_failure_restores_setup_and_does_not_prune_history(self):
        before=self.inventory()
        import os
        real_replace=os.replace
        def fail_second(source,target):
            if Path(target)==self.run/'plate_setup.xlsx':
                raise OSError('simulated save failure')
            return real_replace(source,target)
        with patch('functions.main_hub.integrated_setup.os.replace', side_effect=fail_second):
            with self.assertRaisesRegex(OSError,'simulated save failure'):
                self.save(master_config_text=self.config+'\nmarker: changed\n')
        self.assertEqual({p:data[0] for p,data in before.items()}, {p:data[0] for p,data in self.inventory().items()})
        self.assertEqual(len(list((self.run/'setup_backups').iterdir())),1)
        self.assertFalse(list(self.root.glob('.261023_save_safety_r1.*')))


if __name__=='__main__': unittest.main()
