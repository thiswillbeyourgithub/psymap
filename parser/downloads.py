"""
HTTP helpers shared by the build (build_data.fetch_bytes) and the fetch
scripts (fetch_anap.py, fetch_finess.py, fetch_tours_streets.py).
"""

import urllib.request

# Some servers refuse the Python user agent (GHU Paris answers 403, the
# Tableau server and INSEE refuse some non-browser ones): every request
# looks like a browser's.
BROWSER_UA = "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"


def get(url: str, timeout: int = 120) -> bytes:
    """The body of a GET request, with a browser user agent."""
    req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()
