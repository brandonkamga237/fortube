"""IP geolocation — lightweight stdlib-only implementation using ip-api.com."""

import json
import urllib.request
import urllib.error


_PRIVATE_RANGES = (
    "10.", "172.16.", "172.17.", "172.18.", "172.19.", "172.20.", "172.21.",
    "172.22.", "172.23.", "172.24.", "172.25.", "172.26.", "172.27.", "172.28.",
    "172.29.", "172.30.", "172.31.", "192.168.", "127.", "::1", "fc", "fd",
)


def _is_private(ip: str) -> bool:
    return any(ip.startswith(p) for p in _PRIVATE_RANGES)


def lookup(ip: str) -> tuple[str, str]:
    """
    Return (country, city) for an IP address.
    Returns ("Local", "Local") for private/loopback addresses.
    Returns ("Unknown", "Unknown") on any error.
    """
    if not ip or _is_private(ip):
        return ("Local", "Local")

    try:
        url = f"http://ip-api.com/json/{ip}?fields=status,country,city"
        req = urllib.request.Request(url, headers={"User-Agent": "ForTube/1.0"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode())
        if data.get("status") == "success":
            return (data.get("country", "Unknown"), data.get("city", "Unknown"))
    except Exception:
        pass

    return ("Unknown", "Unknown")
