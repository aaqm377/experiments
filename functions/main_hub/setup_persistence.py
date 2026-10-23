"""Content comparison and bounded history for experiment setup saves."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile

SETUP_FILES = ("template.xlsx", "plate_setup.xlsx", "master_config.yaml", "gen_template_info.yaml")
BACKUP_LIMIT = 10
_SNAPSHOT_NAME = re.compile(r"^\d{8}-\d{6}-\d{6}$")


def file_fingerprint(path: Path) -> str:
    """Ignore ZIP packaging and workbook clock fields, retaining all other content."""
    digest = hashlib.sha256()
    if path.suffix != ".xlsx":
        return hashlib.sha256(path.read_bytes()).hexdigest()
    with ZipFile(path) as book:
        for name in sorted(book.namelist()):
            content = book.read(name)
            if name == "docProps/core.xml":
                root = ET.fromstring(content)
                for child in list(root):
                    if child.tag in {
                        "{http://purl.org/dc/terms/}created",
                        "{http://purl.org/dc/terms/}modified",
                    }:
                        root.remove(child)
                content = ET.tostring(root)
            if name.endswith((".xml", ".rels")):
                content = ET.canonicalize(content).encode("utf-8")
            digest.update(name.encode("utf-8") + b"\0" + content + b"\0")
    return digest.hexdigest()


def same_setup(left: Path, right: Path) -> bool:
    return all((left / name).is_file() and (right / name).is_file()
               and file_fingerprint(left / name) == file_fingerprint(right / name)
               for name in SETUP_FILES)


def prune_setup_backups(run: Path) -> None:
    """Keep the newest ten distinct complete snapshots; leave unknown files alone."""
    directory = run / "setup_backups"
    if not directory.is_dir() or directory.is_symlink():
        return
    seen = set()
    kept = 0
    for snapshot in sorted(directory.iterdir(), reverse=True):
        if snapshot.is_symlink() or not snapshot.is_dir() or not _SNAPSHOT_NAME.fullmatch(snapshot.name):
            continue
        # Do not delete incomplete/corrupt snapshots or directories with extra user files.
        allowed = {*SETUP_FILES, "condition_plan.json", ".DS_Store"}
        if any(p.name not in allowed or p.is_symlink() or not p.is_file() for p in snapshot.iterdir()):
            continue
        try:
            fingerprint = tuple(file_fingerprint(snapshot / name) for name in SETUP_FILES)
            plan = snapshot / "condition_plan.json"
            fingerprint += (json.dumps(json.loads(plan.read_text()), sort_keys=True) if plan.exists() else "legacy-plan-unknown",)
        except (OSError, BadZipFile, ET.ParseError, ValueError):
            continue
        if fingerprint in seen or kept >= BACKUP_LIMIT:
            shutil.rmtree(snapshot)
        else:
            seen.add(fingerprint)
            kept += 1
