"""Lookup table mapping part names to ``(build_fn, default_params_factory)``.

Adding a new part means appending one entry here. Keeping the registry
explicit (rather than auto-discovered) makes it obvious what is shippable and
gives a stable list for CLI ``--help`` output.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from cad_models.parts import hook_bracket_v1, sample_bracket


@dataclass(frozen=True)
class PartEntry:
    """One row in the parts registry."""

    name: str
    build: Callable[[Any], Any]
    default_params: Callable[[], Any]
    description: str


PARTS: dict[str, PartEntry] = {
    "sample_bracket": PartEntry(
        name="sample_bracket",
        build=sample_bracket.build,
        default_params=sample_bracket.BracketParams,
        description="Parametric L-shaped mounting bracket (sample part).",
    ),
    "hook_bracket_v1": PartEntry(
        name="hook_bracket_v1",
        build=hook_bracket_v1.build,
        default_params=hook_bracket_v1.HookBracketParams,
        description="CNC-machined SS400 bracket with two top mounting slots and an M5 tapped hole.",
    ),
}


def get(name: str) -> PartEntry:
    try:
        return PARTS[name]
    except KeyError as exc:  # noqa: BLE001
        raise KeyError(
            f"Unknown part {name!r}. Known parts: {sorted(PARTS)}"
        ) from exc
