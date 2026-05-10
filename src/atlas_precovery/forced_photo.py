"""ATLAS forced-photometry server client (fallingstar-data.com/forcedphot).

Submit (ra, dec) -> get a task URL -> poll until result -> download CSV.
"""

from __future__ import annotations

import os
import re
import time
from io import StringIO

import pandas as pd
import requests

BASE_URL = "https://fallingstar-data.com/forcedphot"


def get_token(username: str, password: str) -> str:
    """One-time exchange of username + password for an API token."""
    r = requests.post(
        f"{BASE_URL}/api-token-auth/",
        data={"username": username, "password": password},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["token"]


def _parse_throttle_seconds(message: str) -> int:
    """Extract the retry-after seconds from a 429 message body."""
    if m := re.search(r"available in (\d+) seconds", message):
        return int(m.group(1))
    if m := re.search(r"available in (\d+) minutes", message):
        return int(m.group(1)) * 60
    return 10


class ForcedPhotometry:
    """Sync client. Pass token explicitly or set ATLAS_TOKEN in env."""

    def __init__(self, token: str | None = None) -> None:
        self.token = token or os.environ.get("ATLAS_TOKEN")
        if not self.token:
            raise RuntimeError(
                "no token; pass token=... or set ATLAS_TOKEN in environment"
            )
        self._headers = {
            "Authorization": f"Token {self.token}",
            "Accept": "application/json",
        }

    def submit(
        self,
        ra: float,
        dec: float,
        *,
        mjd_min: float | None = None,
        mjd_max: float | None = None,
        max_throttle_waits: int = 5,
    ) -> str:
        """POST one forced-photo request. Returns the task URL.

        On 429 (throttled), waits the suggested time and retries up to
        max_throttle_waits times.
        """
        data: dict[str, float | bool] = {"ra": ra, "dec": dec, "send_email": False}
        if mjd_min is not None:
            data["mjd_min"] = mjd_min
        if mjd_max is not None:
            data["mjd_max"] = mjd_max

        for _ in range(max_throttle_waits + 1):
            r = requests.post(
                f"{BASE_URL}/queue/",
                data=data,
                headers=self._headers,
                timeout=30,
            )
            if r.status_code == 201:
                return r.json()["url"]
            if r.status_code == 429:
                wait = _parse_throttle_seconds(r.json().get("detail", ""))
                time.sleep(wait)
                continue
            r.raise_for_status()
        raise RuntimeError("exceeded throttle retries")

    def wait_for(
        self,
        task_url: str,
        *,
        poll_interval: float = 5.0,
        timeout: float = 900.0,
    ) -> str:
        """Poll the task URL until the server has a result. Returns result URL."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            r = requests.get(task_url, headers=self._headers, timeout=30)
            r.raise_for_status()
            payload = r.json()
            if payload.get("error_msg"):
                raise RuntimeError(f"task failed: {payload['error_msg']}")
            if payload.get("finishtimestamp") and payload.get("result_url"):
                return payload["result_url"]
            time.sleep(poll_interval)
        raise TimeoutError(f"task {task_url} not finished after {timeout}s")

    def get_result(self, result_url: str) -> pd.DataFrame:
        """Download and parse the lightcurve text (whitespace-delimited)."""
        r = requests.get(result_url, headers=self._headers, timeout=60)
        r.raise_for_status()
        # Header line is prefixed with '###'; strip the marker and parse.
        text = r.text.replace("###", "")
        return pd.read_csv(StringIO(text), sep=r"\s+")

    def query(
        self,
        ra: float,
        dec: float,
        *,
        mjd_min: float | None = None,
        mjd_max: float | None = None,
        timeout: float = 900.0,
    ) -> pd.DataFrame:
        """Submit + wait + fetch. One blocking call."""
        task_url = self.submit(ra, dec, mjd_min=mjd_min, mjd_max=mjd_max)
        result_url = self.wait_for(task_url, timeout=timeout)
        try:
            return self.get_result(result_url)
        finally:
            self.delete(task_url)

    def delete(self, task_url: str) -> None:
        """Clean up a finished task so we don't clutter the queue."""
        try:
            requests.delete(task_url, headers=self._headers, timeout=30)
        except requests.RequestException:
            pass
