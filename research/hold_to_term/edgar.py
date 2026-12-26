# SPDX-License-Identifier: MIT
"""One polite read from the SEC's EDGAR: identified, throttled, and tried again."""
from __future__ import annotations

import time
import urllib.error
import urllib.request

# The SEC asks automated clients to identify themselves. A project contact, never a
# person's address.
USER_AGENT = "620-Check-Street-research admin@example.org"
THROTTLE = 0.15  # the limit is ten requests a second
# EDGAR sometimes answers 503, or 404 for a filing it served minutes before.
RETRY_STATUS = {404, 429, 500, 502, 503, 504}
RETRY_DELAYS = (5.0, 15.0, 45.0)


def http_get(url: str) -> bytes:
    """The body, or the last error once every attempt has failed."""
    for pause in (*RETRY_DELAYS, None):
        time.sleep(THROTTLE)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as exc:
            if exc.code not in RETRY_STATUS or pause is None:
                raise
        except (urllib.error.URLError, TimeoutError):
            if pause is None:
                raise
        time.sleep(pause)
    raise AssertionError("unreachable")
