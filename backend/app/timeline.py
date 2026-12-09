"""Shared time helpers so the generator and the validators agree on the rules."""
from __future__ import annotations

GUEST_ARRIVAL_BUFFER = 30  # minutes between setup end and the first guest block
MIN_SETUP_BUFFER = 20  # below this, the Devil's Advocate raises an issue


def to_minutes(hhmm: str) -> int:
    try:
        hours, minutes = str(hhmm).split(":")[:2]
        return int(hours) * 60 + int(minutes)
    except (ValueError, AttributeError):
        return 0


def to_hhmm(minutes: int) -> str:
    minutes = int(minutes) % (24 * 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def required_setup_minutes(guests: int, heavy_setup: bool = False) -> int:
    minutes = 45 + int(max(0, guests - 50) * 0.3)
    if heavy_setup:
        minutes += 30
    return min(minutes, 300)


def is_setup_block(block: dict) -> bool:
    return "setup" in str(block.get("title", "")).lower() or "load-in" in str(block.get("title", "")).lower()


def find_setup(schedule: list[dict]) -> dict | None:
    for block in schedule:
        if is_setup_block(block):
            return block
    return None


def first_guest_block(schedule: list[dict]) -> dict | None:
    guests = [block for block in schedule if not is_setup_block(block)]
    if not guests:
        return None
    return min(guests, key=lambda block: to_minutes(block.get("start", "00:00")))


def setup_buffer_minutes(schedule: list[dict]) -> int | None:
    setup = find_setup(schedule)
    first = first_guest_block(schedule)
    if not setup or not first:
        return None
    setup_end = to_minutes(setup.get("start", "00:00")) + int(setup.get("duration_minutes") or 0)
    return to_minutes(first.get("start", "00:00")) - setup_end


def cleanup_blocks(schedule: list[dict]) -> None:
    """Recompute end times and sort the schedule by start time."""
    for block in schedule:
        start = to_minutes(block.get("start", "00:00"))
        duration = int(block.get("duration_minutes") or 0)
        block["end"] = to_hhmm(start + duration)
    schedule.sort(key=lambda block: to_minutes(block.get("start", "00:00")))
