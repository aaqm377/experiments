"""Render configured light-exposure intervals on time-series axes."""

from __future__ import annotations

from collections.abc import Mapping, Sequence


_UNIT_TO_HOURS = {"hours": 1.0, "minutes": 1 / 60}


def resolve_light_intervals(light_overlay: Mapping | None) -> list[tuple[float, float]]:
    """Convert an enabled light schedule into hour-based ``(start, end)`` intervals.

    ``schedule.type`` can be ``duty_cycle`` (a repeating list of light/dark
    phases) or ``intervals`` (an explicit list of start/end pairs). The line
    plotters use hours on their x-axis, so minute-based schedules are converted
    before rendering.
    """
    if not light_overlay or not light_overlay.get("enabled", False):
        return []

    schedule = light_overlay.get("schedule")
    if not isinstance(schedule, Mapping):
        raise ValueError("light_overlay.schedule must be a mapping when enabled.")

    try:
        unit_scale = _UNIT_TO_HOURS[schedule.get("unit", "hours")]
    except KeyError as exc:
        raise ValueError("light_overlay.schedule.unit must be 'hours' or 'minutes'.") from exc

    schedule_type = schedule.get("type", "duty_cycle")
    if schedule_type == "intervals":
        raw_intervals = schedule.get("intervals", [])
        return [
            _scaled_interval(interval, unit_scale, "light_overlay.schedule.intervals")
            for interval in raw_intervals
        ]
    if schedule_type != "duty_cycle":
        raise ValueError(
            "light_overlay.schedule.type must be 'duty_cycle' or 'intervals'."
        )

    start = _number(schedule.get("start"), "light_overlay.schedule.start")
    end = _number(schedule.get("end"), "light_overlay.schedule.end")
    if end <= start:
        raise ValueError("light_overlay.schedule.end must be greater than start.")

    phases = schedule.get("phases")
    if not isinstance(phases, Sequence) or isinstance(phases, (str, bytes)) or not phases:
        raise ValueError("light_overlay.schedule.phases must be a non-empty list.")

    intervals: list[tuple[float, float]] = []
    current = start
    phase_index = 0
    while current < end:
        phase = phases[phase_index % len(phases)]
        if not isinstance(phase, Mapping):
            raise ValueError("Each light_overlay schedule phase must be a mapping.")
        duration = _number(
            phase.get("duration"),
            "light_overlay.schedule.phases[].duration",
        )
        if duration <= 0:
            raise ValueError("light_overlay schedule phase durations must be positive.")
        next_time = min(current + duration, end)
        if str(phase.get("state", "dark")).lower() == "light":
            intervals.append((current * unit_scale, next_time * unit_scale))
        current += duration
        phase_index += 1

    return intervals


def apply_light_overlay(ax, line_plot_config: Mapping) -> list[tuple[float, float]]:
    """Draw a configured light schedule on a line axis and return visible intervals."""
    light_overlay = line_plot_config.get("light_overlay")
    intervals = resolve_light_intervals(light_overlay)
    if not intervals:
        return []

    style = light_overlay.get("style", "timeline")
    if style not in {"timeline", "span"}:
        raise ValueError("light_overlay.style must be 'timeline' or 'span'.")

    position = light_overlay.get("position", "top")
    if position not in {"top", "bottom"}:
        raise ValueError("light_overlay.position must be 'top' or 'bottom'.")

    height = _number(light_overlay.get("height", 0.045), "light_overlay.height")
    if not 0 < height <= 1:
        raise ValueError("light_overlay.height must be greater than 0 and at most 1.")

    if style == "span":
        ymin, ymax = 0, 1
    elif position == "top":
        ymin, ymax = 1 - height, 1
    else:
        ymin, ymax = 0, height

    color = light_overlay.get("color", "#3B82F6")
    alpha = _number(light_overlay.get("alpha", 0.45), "light_overlay.alpha")
    zorder = _number(light_overlay.get("zorder", 1.5), "light_overlay.zorder")
    x_min, x_max = sorted(ax.get_xlim())
    visible_intervals = []
    for start, end in intervals:
        visible_start = max(start, x_min)
        visible_end = min(end, x_max)
        if visible_end <= visible_start:
            continue
        ax.axvspan(
            visible_start,
            visible_end,
            ymin=ymin,
            ymax=ymax,
            color=color,
            alpha=alpha,
            linewidth=0,
            zorder=zorder,
        )
        visible_intervals.append((visible_start, visible_end))
    return visible_intervals


def _scaled_interval(interval, unit_scale: float, field_name: str) -> tuple[float, float]:
    if not isinstance(interval, Sequence) or isinstance(interval, (str, bytes)) or len(interval) != 2:
        raise ValueError(f"{field_name} entries must each contain [start, end].")
    start = _number(interval[0], f"{field_name}[].start")
    end = _number(interval[1], f"{field_name}[].end")
    if end <= start:
        raise ValueError(f"{field_name} entries must end after they start.")
    return start * unit_scale, end * unit_scale


def _number(value, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be numeric.")
    return float(value)
