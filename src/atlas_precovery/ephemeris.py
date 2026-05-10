"""JPL Horizons wrapper. Predicted RA/Dec for solar-system objects at any time."""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd
from astropy.time import Time
from astroquery.jplhorizons import Horizons


def ephemeris(
    designation: str,
    times: Iterable[float] | Time,
    *,
    location: str = "500",  # geocentric
) -> pd.DataFrame:
    """RA/Dec/magnitude for one object at the given times.

    Parameters
    ----------
    designation : str
        JPL Horizons designation. Examples:
          "C/2025 N1"   - 3I/ATLAS interstellar comet
          "1P"          - Halley's comet
          "433"         - asteroid Eros
    times : array of MJDs or astropy Time
        Times to evaluate. JPL Horizons accepts up to a few hundred per call.
    location : str
        Observer site code. "500" is geocentric (good enough for precovery).

    Returns
    -------
    DataFrame with columns mjd, ra_deg, dec_deg, V_mag, delta_au, r_au.
    """
    if not isinstance(times, Time):
        times = Time(times, format="mjd")

    obj = Horizons(id=designation, location=location, epochs=times.jd.tolist())
    eph = obj.ephemerides()

    # asteroids report V; comets report Tmag (total) and/or Nmag (nucleus)
    mag = None
    for col in ("V", "Tmag", "Nmag"):
        if col in eph.colnames:
            mag = np.asarray(eph[col])
            break

    return pd.DataFrame(
        {
            "mjd": Time(np.asarray(eph["datetime_jd"]), format="jd").mjd,
            "ra_deg": np.asarray(eph["RA"]),
            "dec_deg": np.asarray(eph["DEC"]),
            "mag": mag,
            "delta_au": np.asarray(eph["delta"]),  # observer distance
            "r_au": np.asarray(eph["r"]),          # heliocentric distance
        }
    )


def time_grid(start_mjd: float, stop_mjd: float, step_days: float) -> Time:
    """Convenience: build a regular MJD grid as an astropy Time."""
    n = int(np.floor((stop_mjd - start_mjd) / step_days)) + 1
    mjds = start_mjd + np.arange(n) * step_days
    return Time(mjds, format="mjd")
