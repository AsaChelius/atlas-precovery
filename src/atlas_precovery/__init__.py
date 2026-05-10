"""Reproduce ATLAS precovery lightcurves for moving solar-system objects."""

from __future__ import annotations

from atlas_precovery.ephemeris import ephemeris, time_grid
from atlas_precovery.forced_photo import ForcedPhotometry, get_token
from atlas_precovery.precovery import precovery

__version__ = "0.1.0"

__all__ = [
    "ForcedPhotometry",
    "__version__",
    "ephemeris",
    "get_token",
    "main",
    "precovery",
    "time_grid",
]


def main() -> None:
    print(f"atlas-precovery {__version__}")
    print("Reproduce ATLAS precovery lightcurves. Set ATLAS_TOKEN env var first.")
