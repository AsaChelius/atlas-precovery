"""Smoke test: pull 3I/ATLAS positions for April-July 2025 from JPL Horizons.

3I/ATLAS was discovered 2025-07-01 (ATLAS, MJD 60857). We want to know where
it WAS in April-June 2025 so we can later go look for it in ATLAS forced
photometry from those dates.
"""

from __future__ import annotations

from atlas_precovery.ephemeris import ephemeris, time_grid


def main() -> None:
    # April 1, 2025 = MJD 60766; July 1, 2025 = MJD 60857
    grid = time_grid(start_mjd=60766, stop_mjd=60857, step_days=7)
    print(f"Querying JPL Horizons for 3I/ATLAS at {len(grid)} epochs ...")

    eph = ephemeris("C/2025 N1", grid)

    print()
    print(eph.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    print()
    print(f"RA range:  {eph['ra_deg'].min():.2f} - {eph['ra_deg'].max():.2f} deg")
    print(f"Dec range: {eph['dec_deg'].min():.2f} - {eph['dec_deg'].max():.2f} deg")
    print(f"mag range: {eph['mag'].min():.1f} - {eph['mag'].max():.1f}")
    print(f"Earth distance: {eph['delta_au'].min():.2f} - {eph['delta_au'].max():.2f} AU")


if __name__ == "__main__":
    main()
