"""Walk an object's predicted track and pull ATLAS forced photometry at each step."""

from __future__ import annotations

import time

import pandas as pd

from atlas_precovery.ephemeris import ephemeris, time_grid
from atlas_precovery.forced_photo import ForcedPhotometry


def precovery(
    designation: str,
    *,
    start_mjd: float,
    stop_mjd: float,
    step_days: float = 7.0,
    window_days: float = 3.5,
    client: ForcedPhotometry | None = None,
    verbose: bool = True,
    save_to: str | None = None,
) -> pd.DataFrame:
    """Scan ATLAS forced photometry along an object's predicted track.

    Submits all queries first (batched), then polls them — the ATLAS server
    processes jobs concurrently, so total time is roughly one task duration
    rather than N task durations.

    If save_to is set, the partial CSV is rewritten after every completed
    task; safe to interrupt.
    """
    client = client or ForcedPhotometry()
    grid = time_grid(start_mjd, stop_mjd, step_days)
    eph = ephemeris(designation, grid)

    if verbose:
        print(f"Submitting {len(eph)} ATLAS queries for {designation}")

    tasks: list[tuple[pd.Series, str]] = []
    for i, row in enumerate(eph.itertuples(), start=1):
        try:
            task_url = client.submit(
                ra=float(row.ra_deg),
                dec=float(row.dec_deg),
                mjd_min=float(row.mjd - window_days),
                mjd_max=float(row.mjd + window_days),
            )
            tasks.append((row, task_url))
            if verbose:
                print(
                    f"  [{i}/{len(eph)}] submit ok  mjd={row.mjd:.0f}  "
                    f"ra={row.ra_deg:.3f}  dec={row.dec_deg:.3f}"
                )
        except RuntimeError as e:
            if verbose:
                print(f"  [{i}/{len(eph)}] submit failed: {e}")

    if verbose:
        print(f"\nPolling {len(tasks)} tasks (server processes in parallel)")

    chunks: list[pd.DataFrame] = []
    t0 = time.time()
    for i, (row, task_url) in enumerate(tasks, start=1):
        try:
            result_url = client.wait_for(task_url, poll_interval=15, timeout=1800)
            df = client.get_result(result_url)
            client.delete(task_url)
        except (RuntimeError, TimeoutError) as e:
            if verbose:
                print(f"  [{i}/{len(tasks)}] failed mjd={row.mjd:.0f}: {e}")
            continue

        df["predicted_mjd"] = row.mjd
        df["predicted_ra_deg"] = row.ra_deg
        df["predicted_dec_deg"] = row.dec_deg
        df["predicted_mag"] = row.mag
        chunks.append(df)

        if verbose:
            elapsed = time.time() - t0
            print(
                f"  [{i}/{len(tasks)}] mjd={row.mjd:.0f}  "
                f"-> {len(df)} measurements  ({elapsed:.0f}s elapsed)"
            )

        if save_to:
            pd.concat(chunks, ignore_index=True).to_csv(save_to, index=False)

    return pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()
