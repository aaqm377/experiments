"""Read-only identity history for preserved run artifacts after a rename."""

from pathlib import Path
import json

RENAME_HISTORY = ".run_identity_history.json"


def identity_history(run: Path) -> dict:
    try:
        value = json.loads((run / RENAME_HISTORY).read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(value, dict) or value.get("schema_version") != 1 or value.get("current_run") != run.name:
        return {}
    if (not isinstance(value.get("previous_names"), list)
            or not all(isinstance(name, str) for name in value["previous_names"])
            or not isinstance(value.get("preserved_fits"), dict)):
        return {}
    return value


def is_run_alias(path: Path) -> bool:
    """Only managed forwarding directories are hidden from run discovery."""
    if not path.is_symlink() or not path.is_dir():
        return False
    return path.name in identity_history(path.resolve()).get("previous_names", [])


def preserved_fit_identity(run: Path, path: Path, run_id: object, sha256: str) -> bool:
    """Accept an old identity only for the exact preserved, hashed IF record."""
    try:
        relative = path.relative_to(run).as_posix()
    except ValueError:
        return False
    history = identity_history(run)
    record = history.get("preserved_fits", {}).get(relative, {})
    return (
        isinstance(record, dict)
        and run_id in history.get("previous_names", [])
        and record.get("run_id") == run_id
        and record.get("sha256") == sha256
    )
