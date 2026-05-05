"""Unit tests for the shared validation helpers (no CadQuery needed)."""

from __future__ import annotations

import pytest

from cad_models.common.validation import (
    ParameterError,
    require_less_than,
    require_non_negative,
    require_positive,
)


def test_require_positive_accepts_positive() -> None:
    require_positive("x", 1.0)  # does not raise


@pytest.mark.parametrize("value", [0, -0.1, -5])
def test_require_positive_rejects_non_positive(value: float) -> None:
    with pytest.raises(ParameterError):
        require_positive("x", value)


def test_require_non_negative_allows_zero() -> None:
    require_non_negative("x", 0)


def test_require_non_negative_rejects_negative() -> None:
    with pytest.raises(ParameterError):
        require_non_negative("x", -0.0001)


def test_require_less_than_passes_when_within_ratio() -> None:
    require_less_than("hole", 5.0, "plate", 10.0, ratio=0.8)


def test_require_less_than_fails_at_limit() -> None:
    with pytest.raises(ParameterError):
        require_less_than("hole", 8.0, "plate", 10.0, ratio=0.8)
