"""Stateless workspace-search presentation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import marimo as mo


@dataclass(frozen=True)
class WorkspaceSearchState:
    query: str
    results: Sequence[Any]


@dataclass(frozen=True)
class WorkspaceSearchControls:
    open_result: Any
    result_selector: Any
    search: Any


def render_workspace_search(
    state: WorkspaceSearchState,
    controls: WorkspaceSearchControls,
) -> Any:
    """Render direct cross-hub navigation from a read-only search result set."""

    if not state.query.strip():
        result_content = mo.callout(
            "Search run IDs, importer names, family IDs, dossier text, or family-study text.",
            kind="info",
        )
    elif not state.results:
        result_content = mo.callout("No workspace records match this search.", kind="warn")
    else:
        result_content = mo.ui.table(
            [result.table_row for result in state.results],
            selection=None,
            pagination=True,
            page_size=12,
            show_column_summaries=False,
            show_data_types=False,
            show_download=False,
            show_search=False,
            label="Workspace search results",
        )
    return mo.vstack(
        [
            mo.md("### Search workspace"),
            controls.search,
            result_content,
            mo.hstack(
                [controls.result_selector, controls.open_result],
                widths=[3, 1],
                align="end",
                wrap=True,
                gap=1,
            ),
        ],
        gap=0.75,
    )
