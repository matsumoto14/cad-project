"""Parameter validation helpers shared across part definitions."""

from __future__ import annotations

from collections.abc import Iterable


class ParameterError(ValueError):
    """Raised when CAD parameters are inconsistent or out of range."""


def require_positive(name: str, value: float) -> None:
    """Reject zero or negative dimensions."""
    if value is None or value <= 0:
        raise ParameterError(f"{name} must be > 0 (got {value!r})")


def require_non_negative(name: str, value: float) -> None:
    """Allow zero but reject negatives (e.g. fillet radius can be 0)."""
    if value is None or value < 0:
        raise ParameterError(f"{name} must be >= 0 (got {value!r})")


def require_all_positive(items: Iterable[tuple[str, float]]) -> None:
    """Convenience helper for validating a batch of named dimensions."""
    for name, value in items:
        require_positive(name, value)


def require_less_than(
    name_a: str, value_a: float, name_b: str, value_b: float, *, ratio: float = 1.0
) -> None:
    """Ensure ``value_a < value_b * ratio`` and raise ``ParameterError`` otherwise.

    Used to catch geometrically nonsensical combinations such as a hole that is
    larger than the plate it sits in.
    """
    limit = value_b * ratio
    if value_a >= limit:
        raise ParameterError(
            f"{name_a} ({value_a}) must be < {name_b} ({value_b}) * {ratio} = {limit}"
        )
