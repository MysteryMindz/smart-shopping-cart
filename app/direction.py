from __future__ import annotations


class DirectionError(ValueError):
    """Raised when a sensor sequence cannot determine a transaction direction."""


def normalize_sequence(sequence: list[str]) -> list[str]:
    """Normalize sensor names and remove consecutive switch-bounce duplicates."""
    normalized: list[str] = []
    for raw_sensor in sequence:
        sensor = raw_sensor.strip().upper()
        if sensor not in {"A", "B"}:
            raise DirectionError(f"Unknown sensor '{raw_sensor}'. Expected A or B.")
        if not normalized or normalized[-1] != sensor:
            normalized.append(sensor)
    return normalized


def direction_from_sequence(sequence: list[str]) -> str:
    """Return ADD for A->B and REMOVE for B->A."""
    normalized = normalize_sequence(sequence)
    if len(normalized) != 2:
        raise DirectionError("A scan must contain one crossing of each sensor.")
    if normalized == ["A", "B"]:
        return "ADD"
    if normalized == ["B", "A"]:
        return "REMOVE"
    raise DirectionError("Unable to determine scan direction.")
