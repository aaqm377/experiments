"""Framework-free cross-hub search over runs, family ledgers, and studies."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable


TOKEN = re.compile(r"[a-z0-9][a-z0-9_-]*", re.IGNORECASE)


@dataclass(frozen=True)
class WorkspaceSearchResult:
    """One direct, non-mutating navigation target in the main workspace."""

    kind: str
    target_id: str
    title: str
    detail: str
    searchable_text: str

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.target_id}"

    @property
    def label(self) -> str:
        return f"{self.kind} · {self.title}"

    @property
    def table_row(self) -> dict[str, str]:
        return {
            "Type": self.kind,
            "Match": self.title,
            "Context": self.detail,
            "Target": self.target_id,
        }


def _text(value: Any) -> str:
    return str(value or "").casefold()


def _run_result(record: Any) -> WorkspaceSearchResult:
    importer = ".".join(
        part for part in (record.import_file, record.import_module) if part
    ) or "Not configured"
    detail = f"{record.status} · {record.run_date or 'undated'} · {importer}"
    return WorkspaceSearchResult(
        kind="Run",
        target_id=record.name,
        title=record.name,
        detail=detail,
        searchable_text=" ".join(
            (
                record.name,
                record.status,
                record.run_date or "",
                record.import_file or "",
                record.import_module or "",
                *(path.name for path in record.raw_files),
            )
        ),
    )


def _dossier_result(dossier: Any) -> WorkspaceSearchResult:
    detail = (
        f"{len(dossier.run_ids)} runs · {dossier.conclusion_count} conclusions · "
        f"{'interpretation recorded' if dossier.has_curated_interpretation else 'interpretation not recorded'}"
    )
    return WorkspaceSearchResult(
        kind="Family dossier",
        target_id=dossier.family_id,
        title=dossier.title,
        detail=detail,
        searchable_text=" ".join(
            (dossier.family_id, dossier.title, *dossier.run_ids, dossier.body)
        ),
    )


def _study_result(study: Any) -> WorkspaceSearchResult:
    source_status = "source current" if study.source_is_current else "source stale"
    return WorkspaceSearchResult(
        kind="Family study",
        target_id=study.source.family_id,
        title=f"{study.source.title} study",
        detail=f"{source_status} · {study.path.name}",
        searchable_text=" ".join(
            (study.source.family_id, study.source.title, study.text)
        ),
    )


def build_workspace_search_index(
    runs: Iterable[Any],
    dossiers: Iterable[Any],
    studies: Iterable[Any],
) -> tuple[WorkspaceSearchResult, ...]:
    """Build one stable index without reading files or mutating application state."""

    results = [
        *(_run_result(record) for record in runs),
        *(_dossier_result(dossier) for dossier in dossiers),
        *(_study_result(study) for study in studies),
    ]
    return tuple(sorted(results, key=lambda result: (result.kind, result.title.casefold())))


def search_workspace(
    index: Iterable[WorkspaceSearchResult],
    query: str,
    *,
    limit: int = 60,
) -> tuple[WorkspaceSearchResult, ...]:
    """Return deterministic all-token matches, ranked by exact token frequency."""

    tokens = tuple(dict.fromkeys(TOKEN.findall(query.casefold())))
    if not tokens:
        return ()
    matched = [
        result
        for result in index
        if all(token in _text(result.searchable_text) for token in tokens)
    ]
    ranked = sorted(
        matched,
        key=lambda result: (
            -sum(_text(result.searchable_text).count(token) for token in tokens),
            result.kind,
            result.title.casefold(),
        ),
    )
    return tuple(ranked[:limit])


def select_search_result(
    results: Iterable[WorkspaceSearchResult],
    key: str | None,
) -> WorkspaceSearchResult | None:
    """Resolve a displayed search key without leaking UI details into navigation."""

    return next((result for result in results if result.key == key), None)
