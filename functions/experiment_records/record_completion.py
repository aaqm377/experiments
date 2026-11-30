"""Report documentation gaps without changing a run record."""

from dataclasses import dataclass
from pathlib import Path
import re

from .record_editor import ExperimentRecord
from .research_records import ENTITY_TEMPLATES, FIELD_LINE, RUN_ID


NARRATIVE_PROMPTS = {
    "Goal": "State the objective, why the run was needed, and the decision it should inform.",
    "Success criteria": "Record the primary comparison and time window. Label retrospective criteria.",
    "Protocols": "Record the protocol reference and what actually happened, including changes or deviations.",
    "Limitations": "Assess confounds and their impact, or explicitly record that none were identified.",
}
SUCCESS_FIELDS = (
    "Primary outcome", "Success threshold", "Failure or stop criterion", "Decision after an ambiguous result",
)
STRUCTURED_REQUIRED = ("Hypothesis", "Results", "Conclusions")
SECTION_ORDER = (
    "Goal", "Hypothesis", "Success criteria", "Protocols", "Results", "Conclusions", "Limitations",
    "Decisions", "Next experiments", "Alternative hypotheses", "Sources", "Knowledge gaps", "Ideas",
)
ENTRY_PROMPTS = {
    "Hypothesis": "Record the expectation and its test, or explicitly document an exploratory run.",
    "Results": "Record what was measured and identify its source and context.",
    "Conclusions": "Record an evidence-linked interpretation and its confidence, including an inconclusive outcome when applicable.",
}
PLACEHOLDER = re.compile(
    r"(?:not recorded(?: in (?:the )?source(?: breakdown)?)?|not documented|not yet recorded|tbd|todo|pending|[-–—]+)[.!]?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class RecordGap:
    section: str
    kind: str
    entry_id: str | None = None
    fields: tuple[str, ...] = ()
    guidance: str = ""


def _plain(value: str) -> str:
    return value.strip().strip("_*` ").strip()


def _empty(value: str) -> bool:
    plain = _plain(value)
    return not plain or PLACEHOLDER.fullmatch(plain) is not None


def _entry_gaps(record, section):
    entries = record.entries_for(section)
    _, template_title, names = ENTITY_TEMPLATES[section]
    results = []
    active = False
    ids = {entry.id for entry in entries}
    for entry in entries:
        values = {field.name: field.value for field in entry.fields}
        target = _plain(values.get("Consolidated into", ""))
        if target in ids - {entry.id}:
            continue
        template = _plain(values.get("Status", "")).casefold() == "template"
        if template and all(_empty(values.get(name, "")) for name in names):
            continue
        active = True
        missing = [name for name in names if _empty(values.get(name, ""))]
        if section == "Conclusions" and _plain(values.get("Confidence", "")).casefold() == "reviewed":
            missing.append("Confidence")
        if _empty(values.get("Status", "")) or template:
            missing.append("Status")
        if _empty(entry.title) or _plain(entry.title) == _plain(template_title):
            missing.insert(0, "Title")
        if missing:
            results.append(RecordGap(section, "entry", entry.id, tuple(missing), ENTRY_PROMPTS.get(section, "")))
    if not active and section in STRUCTURED_REQUIRED:
        entry_id = entries[0].id if entries else None
        return [RecordGap(section, "entry", entry_id, ("Title", *names, "Status"), ENTRY_PROMPTS[section])]
    return results


def _narrative_gap(record, section):
    text = re.sub(r"<!--.*?-->", "", record.section(section).content, flags=re.DOTALL).strip()
    prompt = NARRATIVE_PROMPTS[section]
    if section == "Success criteria":
        values = {m["name"]: m["value"] for line in text.splitlines() if (m := FIELD_LINE.match(line.strip()))}
        missing = tuple(name for name in SUCCESS_FIELDS if _empty(values.get(name, "")))
        return RecordGap(section, "narrative", fields=missing, guidance=prompt) if missing else None
    if section == "Goal":
        # The September consolidation retained incomplete original objectives verbatim.
        fragment = re.search(r"^\*\*Objective \(original wording\):\*\*\s+[a-z][a-z-]*\.(?:\s|$)", text, re.MULTILINE)
        if fragment:
            return RecordGap(section, "narrative", fields=("Objective",),
                             guidance="The recorded objective starts with an incomplete sentence. Recover the original wording.")
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines or all(_empty(line) for line in lines):
        return RecordGap(section, "narrative", guidance=prompt)
    return None


def record_gaps(record: ExperimentRecord) -> list[RecordGap]:
    """Check the established minimum fields and any started structured entries."""
    gaps = []
    for section in SECTION_ORDER:
        if section in NARRATIVE_PROMPTS:
            gap = _narrative_gap(record, section)
            if gap is not None:
                gaps.append(gap)
        else:
            gaps.extend(_entry_gaps(record, section))
    return gaps


def historical_completion_notes(workspace: Path) -> dict[str, list[str]]:
    """Read run-specific open bullets from the original September audit."""
    path = workspace / "docs/experiments/run-record-completion-260515-onward.md"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return {}
    notes = {}
    run = None
    for line in lines:
        if line.startswith("## "):
            run = None
        elif line.startswith("### "):
            heading = line[4:].strip()
            run = heading if RUN_ID.fullmatch(heading) else None
        elif run and line.startswith("- [ ] "):
            notes.setdefault(run, []).append(line[6:].strip())
    return notes
