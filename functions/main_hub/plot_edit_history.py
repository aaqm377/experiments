"""Pure, bounded edit history: one current value set and reversible leaf deltas."""
from copy import deepcopy
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class Change:
    path: tuple[str, ...]
    before_present: bool
    before: object
    after_present: bool
    after: object


def _diff(before, after, path=()):
    if isinstance(before, Mapping) and isinstance(after, Mapping):
        changes = []
        for key in sorted(before.keys() | after.keys()):
            if key not in before or key not in after:
                changes.append(Change(path + (key,), key in before, deepcopy(before.get(key)),
                                      key in after, deepcopy(after.get(key))))
            else:
                changes.extend(_diff(before[key], after[key], path + (key,)))
        return tuple(changes)
    return () if before == after else (Change(path, True, deepcopy(before), True, deepcopy(after)),)


def _apply(current, changes, forward):
    values = deepcopy(current)
    for change in changes:
        parent = values
        for key in change.path[:-1]:
            parent = parent[key]
        present, value = ((change.after_present, change.after) if forward
                          else (change.before_present, change.before))
        if present:
            parent[change.path[-1]] = deepcopy(value)
        else:
            parent.pop(change.path[-1], None)
    return values


@dataclass(frozen=True)
class EditHistory:
    key: object
    current: dict
    undo: tuple = ()
    redo: tuple = ()
    limit: int = 100

    @classmethod
    def start(cls, key, values, limit=100):
        if limit < 1:
            raise ValueError("History limit must be positive.")
        return cls(key, deepcopy(dict(values)), limit=limit)

    def record(self, values):
        changes = _diff(self.current, values)
        if not changes:
            return self
        return EditHistory(self.key, deepcopy(dict(values)),
                           (self.undo + (changes,))[-self.limit:], (), self.limit)

    def step(self, forward=False):
        stack = self.redo if forward else self.undo
        if not stack:
            return self
        changes = stack[-1]
        current = _apply(self.current, changes, forward)
        return EditHistory(self.key, current,
                           self.undo + (changes,) if forward else self.undo[:-1],
                           self.redo[:-1] if forward else self.redo + (changes,), self.limit)
