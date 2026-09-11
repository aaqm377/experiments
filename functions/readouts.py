"""Shared ordering rules for plate-reader readout columns."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any


def _readout_key(value: object) -> str:
    """Return a comparison key tolerant of whitespace and punctuation."""

    return re.sub(r"[^a-z0-9]", "", str(value).casefold())


def is_optical_density_readout(value: object) -> bool:
    """Return whether a raw or grouped column names OD600 or OD700."""

    key = _readout_key(value)
    return key.removeprefix("mean") in {"od600", "od700"}


def order_readouts_by_od(readouts: Iterable[object]) -> list[object]:
    """Place OD600, or OD700 when OD600 is absent, before other readouts.

    Ratio-producing transform and graph code uses the first readout as its
    denominator. This keeps that convention correct even when a plate-reader
    workbook lists Luminescence, fluorescence, or another reporter first.
    """

    values = list(readouts)
    for od_key in ("od600", "od700"):
        for index, value in enumerate(values):
            if _readout_key(value) == od_key:
                return [value, *values[:index], *values[index + 1 :]]
    return values


def order_wavelength_payload(payload: Any) -> Any:
    """Apply OD-first ordering to a standard or mixed import payload."""

    if isinstance(payload, Mapping):
        return {
            key: order_readouts_by_od(value) if isinstance(value, (list, tuple)) else value
            for key, value in payload.items()
        }
    if isinstance(payload, (list, tuple)):
        return order_readouts_by_od(payload)
    return payload
