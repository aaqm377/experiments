"""Stable navigation concepts shared by the experiment main-hub features.

The Marimo notebook owns widgets and reactive state.  This module only models
where a user is navigating so feature views can exchange explicit targets
without importing each other or depending on Marimo.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Mapping


class HubName(str, Enum):
    """Top-level workspaces hosted inside the experiment main hub."""

    EXPERIMENT = "experiment"
    RUN = "run"
    STUDY = "study"
    PLASMID = "plasmid"


HUB_TAB_LABELS: dict[HubName, str] = {
    HubName.EXPERIMENT: "Experiment Hub",
    HubName.RUN: "Run Hub",
    HubName.STUDY: "Study Hub",
    HubName.PLASMID: "Plasmid Hub",
}


@dataclass(frozen=True)
class WorkspaceRoute:
    """An explicit target within the unified main-hub workspace.

    Identifiers are optional because a hub can be opened at its root.  They are
    deliberately plain strings: feature services resolve and validate them at
    the boundary where their corresponding filesystem records are read.
    """

    hub: HubName
    run_id: str | None = None
    family_id: str | None = None
    study_id: str | None = None
    figure_id: str | None = None

    def for_hub(self, hub: HubName) -> "WorkspaceRoute":
        """Move between hubs while retaining useful source context."""

        return WorkspaceRoute(
            hub=hub,
            run_id=self.run_id,
            family_id=self.family_id,
            study_id=self.study_id,
            figure_id=self.figure_id,
        )


def hub_from_tab_label(label: str) -> HubName:
    """Resolve a Main Hub navigation label without depending on UI widgets."""

    for hub, tab_label in HUB_TAB_LABELS.items():
        if tab_label == label:
            return hub
    raise ValueError(f"Unknown Main Hub tab label: {label!r}")


def option_label_for_value(
    options: Mapping[str, str],
    selected_value: str | None,
) -> str | None:
    """Return the displayed Marimo option label for a persisted option value."""

    return next(
        (label for label, value in options.items() if value == selected_value),
        next(iter(options), None),
    )
