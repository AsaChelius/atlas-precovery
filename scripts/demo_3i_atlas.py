"""Reproduce the 3I/ATLAS precovery lightcurve from public ATLAS forced photometry.

Requires ATLAS_TOKEN in env (get a token by signing up at fallingstar-data.com,
then call atlas_precovery.get_token(username, password) once).

3I/ATLAS = C/2025 N1, the third known interstellar object, discovered by ATLAS
on 2025-07-01 (MJD 60857). We scan back to April 1, 2025 (MJD 60766) at weekly
intervals, querying ATLAS forced photometry at each predicted position.
"""

from __future__ import annotations

import os
import sys

import matplotlib.pyplot as plt
import pandas as pd

from atlas_precovery import precovery


def main() -> None:
    if not os.environ.get("ATLAS_TOKEN"):
        sys.exit(
            "ATLAS_TOKEN not set in environment.\n"
            "  1. Sign up at https://fallingstar-data.com\n"
            "  2. python -c \"from atlas_precovery import get_token; "
            "print(get_token('USER', 'PASS'))\"\n"
            "  3. set ATLAS_TOKEN=<that token>"
        )

    df = precovery(
        "C/2025 N1",  # 3I/ATLAS
        start_mjd=60766,  # 2025-04-01
        stop_mjd=60857,   # 2025-07-01 (discovery)
        step_days=7.0,
        window_days=3.5,
        save_to="3i_atlas_precovery.csv",  # incremental — safe to interrupt
    )

    if df.empty:
        sys.exit("no precovery data returned")

    print(f"\nGot {len(df)} forced-photo measurements across the track.")
    print(df.columns.tolist())
    print(df.head().to_string())

    # quick lightcurve plot — magnitude vs MJD
    fig, ax = plt.subplots(figsize=(10, 5))
    if "MJD" in df.columns and "m" in df.columns:
        ax.scatter(df["MJD"], df["m"], s=10, alpha=0.6, label="ATLAS forced phot")
    ax.invert_yaxis()
    ax.set_xlabel("MJD")
    ax.set_ylabel("apparent magnitude")
    ax.set_title("3I/ATLAS precovery lightcurve from public ATLAS forced photometry")
    ax.legend()
    out = "3i_atlas_precovery.png"
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    print(f"\nSaved plot to {out}")

    csv_out = "3i_atlas_precovery.csv"
    df.to_csv(csv_out, index=False)
    print(f"Saved data to {csv_out}")


if __name__ == "__main__":
    main()
