"""Unit conventions for the project.

All linear dimensions are millimetres unless explicitly noted in the parameter
name (e.g. ``angle_deg``). Conversion helpers live here so individual part
modules never have to hard-code unit factors.
"""

from __future__ import annotations

MM_PER_INCH: float = 25.4


def inch_to_mm(value_inch: float) -> float:
    """Convert inches to millimetres."""
    return value_inch * MM_PER_INCH


def mm_to_inch(value_mm: float) -> float:
    """Convert millimetres to inches."""
    return value_mm / MM_PER_INCH
