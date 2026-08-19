from __future__ import annotations

import unittest
from types import SimpleNamespace

import marimo as mo

from functions.main_hub.views.search import (
    WorkspaceSearchControls,
    WorkspaceSearchState,
    render_workspace_search,
)


class WorkspaceSearchViewTests(unittest.TestCase):
    def test_renders_result_table_and_navigation_controls(self):
        result = SimpleNamespace(
            table_row={"Type": "Run", "Match": "260804"},
        )
        panel = render_workspace_search(
            WorkspaceSearchState(query="260804", results=(result,)),
            WorkspaceSearchControls(
                open_result=mo.md("OPEN"),
                result_selector=mo.md("SELECT"),
                search=mo.md("SEARCH"),
            ),
        )
        self.assertIn("Workspace search results", panel.text)
        self.assertIn("OPEN", panel.text)
        self.assertIn("SELECT", panel.text)


if __name__ == "__main__":
    unittest.main()
