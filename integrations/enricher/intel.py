"""IP geolocation / network lookup via ip-api.com.

Ported from cybermcp (https://github.com/mehmetaksy/cybermcp, tools/ip_lookup.py).
Changes for the lab: returns a dict instead of a formatted string, raises IntelError
on network failure (so the enricher can fail open), and uses stdlib urllib so the
Wazuh manager container needs no extra Python package.
"""

import ipaddress
import json
import urllib.error
import urllib.parse
import urllib.request

IP_API_BASE = "http://ip-api.com/json"
_FIELDS = (
    "status,message,country,countryCode,region,regionName,"
    "city,lat,lon,timezone,isp,org,as,proxy,hosting,query"
)


class IntelError(Exception):
    """A threat-intel lookup could not be completed (network/HTTP/parse error)."""


def lookup_ip(ip: str, timeout_s: float = 5.0) -> dict:
    """Geolocate a PUBLIC IP. Raises IntelError on any failure.

    The caller is responsible for not passing private/internal IPs here.
    """
    ip = str(ipaddress.ip_address(ip.strip()))  # validate; ValueError propagates
    url = f"{IP_API_BASE}/{ip}?" + urllib.parse.urlencode({"fields": _FIELDS})
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as resp:  # noqa: S310 (http is ip-api's only scheme)
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
        raise IntelError(str(e)) from e
    if data.get("status") != "success":
        raise IntelError(f"lookup failed: {data.get('message', 'unknown')}")
    return data
