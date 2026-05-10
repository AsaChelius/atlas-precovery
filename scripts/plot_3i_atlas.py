"""Plot the 3I/ATLAS precovery lightcurve from the saved CSV.

Filters out non-detections (negative flux, huge error bars) and overlays
the JPL Horizons predicted magnitude as a reference curve.
"""

from __future__ import annotations

import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from atlas_precovery import ephemeris, time_grid

CSV_PATH = "3i_atlas_precovery.csv"
SNR_DETECTION = 3.0  # >=3 sigma counts as a detection


def main() -> None:
    df = pd.read_csv(CSV_PATH)
    print(f"Loaded {len(df)} rows from {CSV_PATH}")

    # SNR = flux / flux_error in microJy
    snr = df["uJy"] / df["duJy"].replace(0, np.nan)
    detections = df[(snr >= SNR_DETECTION) & (df["uJy"] > 0)].copy()
    print(
        f"  {len(detections)} detections (SNR >= {SNR_DETECTION:.0f})  "
        f"out of {len(df)} forced-photo points"
    )
    if detections.empty:
        sys.exit("no detections at the chosen SNR cut")

    # Fine-grained predicted curve from JPL
    grid = time_grid(60762, 60860, 1.0)
    eph = ephemeris("C/2025 N1", grid)

    fig, ax = plt.subplots(figsize=(11, 6))

    # Predicted brightness (line)
    ax.plot(eph["mjd"], eph["mag"], "-", color="black", lw=1, alpha=0.6,
            label="JPL Horizons predicted V mag")

    # ATLAS 5-sigma limit envelope
    ax.scatter(df["MJD"], df["mag5sig"], s=4, color="grey", alpha=0.25,
               label="ATLAS 5-sigma limit per exposure")

    # Detections, colored by filter (cyan / orange)
    for filt, color, label in (("c", "tab:cyan", "ATLAS c (cyan)"),
                                ("o", "tab:orange", "ATLAS o (orange)")):
        sub = detections[detections["F"] == filt]
        if not sub.empty:
            ax.errorbar(
                sub["MJD"], sub["m"], yerr=sub["dm"],
                fmt="o", color=color, ms=5, alpha=0.85, label=label,
                capsize=2, lw=0.6,
            )

    # Discovery announcement
    ax.axvline(60857, color="red", ls="--", alpha=0.5,
               label="discovery (2025-07-01)")

    ax.invert_yaxis()
    ax.set_xlabel("MJD")
    ax.set_ylabel("apparent magnitude")
    ax.set_title("3I/ATLAS precovery lightcurve from public ATLAS forced photometry")
    ax.legend(loc="upper left", fontsize=9)
    ax.grid(alpha=0.25)
    ax.set_ylim(22, 16)  # mag range, brighter at top

    out = "3i_atlas_precovery.png"
    fig.tight_layout()
    fig.savefig(out, dpi=140)
    print(f"\nSaved plot to {out}")

    # Quick summary
    print("\nDetection summary:")
    print(f"  earliest: MJD {detections['MJD'].min():.1f}  m={detections['m'].min():.2f}")
    print(f"  latest:   MJD {detections['MJD'].max():.1f}  m={detections['m'].max():.2f}")
    print(f"  bright:   {detections['m'].min():.2f} (best detection)")
    print(f"  faint:    {detections['m'].max():.2f}")


if __name__ == "__main__":
    main()
