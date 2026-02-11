"""
FontMirror mitmproxy Addon

Intercepts HTTP(S) traffic passing through mitmproxy, filters for requests
to Google Fonts servers (fonts.googleapis.com and fonts.gstatic.com),
extracts the Referer header, and sends the data to the FontMirror dashboard.

This demonstrates what Google sees for every website using Google Fonts:
a complete record of which pages the user visits, sent via the Referer header.

The proxy does NOT modify or block any requests. Fonts load normally.
The user experience is completely unchanged. We're observing what Google
already receives.

Usage:
    mitmdump -s proxy/fontmirror_mitm.py

Configure your browser to use localhost:8080 as the HTTP/HTTPS proxy,
or use system-wide proxy settings.
"""

import logging
from datetime import datetime, timezone

import requests

logger = logging.getLogger("fontmirror")

GOOGLE_FONT_HOSTS = frozenset({
    "fonts.googleapis.com",
    "fonts.gstatic.com",
})

DASHBOARD_URL = "http://localhost:8888/api/log"


class FontMirror:
    """mitmproxy addon that logs Google Fonts requests to the FontMirror dashboard."""

    def request(self, flow):
        host = flow.request.pretty_host
        if host not in GOOGLE_FONT_HOSTS:
            return

        referer = flow.request.headers.get("referer", "unknown")
        user_agent = flow.request.headers.get("user-agent", "unknown")
        font_url = flow.request.pretty_url
        timestamp = datetime.now(timezone.utc).isoformat()

        # Extract client IP
        try:
            client_ip = flow.client_conn.peername[0]
        except (AttributeError, IndexError, TypeError):
            client_ip = "unknown"

        payload = {
            "referer": referer,
            "ip": client_ip,
            "user_agent": user_agent,
            "font_url": font_url,
            "timestamp": timestamp,
        }

        logger.info(
            "Font request: %s -> %s (Referer: %s)",
            client_ip,
            host,
            referer,
        )

        try:
            requests.post(DASHBOARD_URL, json=payload, timeout=2)
        except requests.RequestException as e:
            logger.warning("Failed to send to dashboard: %s", e)


addons = [FontMirror()]
