"""
FontMirror DNS Redirect Approach

Alternative to mitmproxy: runs a local DNS server that redirects
fonts.googleapis.com and fonts.gstatic.com to a local reverse proxy.
The reverse proxy serves real Google Fonts (proxied) but logs every
request with its Referer header.

This is the "zero configuration" approach - no browser proxy settings needed.
Just point DNS to localhost (or use /etc/hosts).

Architecture:
    1. DNS server resolves Google Fonts domains to 127.0.0.1
    2. Local HTTP server receives the font requests
    3. Logs the Referer, IP, User-Agent, timestamp
    4. Proxies the request to Google's actual servers
    5. Returns the real font data to the browser

Note: For HTTPS sites, the browser expects a valid TLS cert for
fonts.googleapis.com. Options:
    - Use mitmproxy approach instead (handles TLS automatically)
    - Add a self-signed CA to the browser for demo purposes
    - Override via /etc/hosts and use HTTP-only demo sites

Usage:
    # Option 1: Run DNS server (requires root for port 53)
    sudo python proxy/fontmirror_dns.py --dns

    # Option 2: Just the reverse proxy (use /etc/hosts to redirect)
    python proxy/fontmirror_dns.py --proxy

    /etc/hosts entries needed for Option 2:
    127.0.0.1   fonts.googleapis.com
    127.0.0.1   fonts.gstatic.com
"""

import argparse
import asyncio
import logging
import signal
import sys
import threading
from datetime import datetime, timezone

import httpx
from aiohttp import web
from dnslib import QTYPE, RR, A, DNSHeader, DNSRecord

logger = logging.getLogger("fontmirror-dns")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")

DASHBOARD_URL = "http://localhost:8888/api/log"

REDIRECT_DOMAINS = {
    "fonts.googleapis.com": "142.250.74.106",  # actual Google IP (for proxying)
    "fonts.gstatic.com": "142.250.74.106",
}

LOCAL_IP = "127.0.0.1"
DNS_PORT = 53
PROXY_PORT = 8080


# --- DNS Server ---

class FontMirrorDNS:
    """Simple DNS server that redirects Google Fonts domains to localhost."""

    def __init__(self, port=DNS_PORT):
        self.port = port
        self.sock = None

    def resolve(self, request):
        reply = request.reply()
        qname = str(request.q.qname).rstrip(".")

        if qname in REDIRECT_DOMAINS:
            logger.info("DNS: %s -> %s (redirected)", qname, LOCAL_IP)
            reply.add_answer(
                RR(request.q.qname, QTYPE.A, rdata=A(LOCAL_IP), ttl=60)
            )
        else:
            # For non-target domains, return NXDOMAIN
            reply.header = DNSHeader(
                id=request.header.id, qr=1, ra=1, rcode=3
            )

        return reply

    def start(self):
        import socket

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", self.port))
        logger.info("DNS server listening on port %d", self.port)

        while True:
            try:
                data, addr = self.sock.recvfrom(1024)
                request = DNSRecord.parse(data)
                reply = self.resolve(request)
                self.sock.sendto(reply.pack(), addr)
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error("DNS error: %s", e)


# --- Reverse Proxy ---

async def send_to_dashboard(referer, ip, user_agent, font_url):
    """POST the intercepted request data to the FontMirror dashboard."""
    payload = {
        "referer": referer,
        "ip": ip,
        "user_agent": user_agent,
        "font_url": font_url,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    try:
        async with httpx.AsyncClient() as client:
            await client.post(DASHBOARD_URL, json=payload, timeout=2)
    except Exception as e:
        logger.warning("Failed to send to dashboard: %s", e)


async def handle_font_request(request: web.Request) -> web.Response:
    """Handle an intercepted font request: log it and proxy to Google."""
    host = request.headers.get("Host", "fonts.googleapis.com")
    referer = request.headers.get("Referer", "unknown")
    user_agent = request.headers.get("User-Agent", "unknown")
    path = request.path_qs
    font_url = f"https://{host}{path}"

    client_ip = request.remote or "unknown"

    logger.info("Intercepted: %s (Referer: %s)", font_url, referer)

    # Log to dashboard
    await send_to_dashboard(referer, client_ip, user_agent, font_url)

    # Proxy the request to the real Google server
    real_ip = REDIRECT_DOMAINS.get(host, host)
    proxy_url = f"https://{real_ip}{path}"

    try:
        async with httpx.AsyncClient(verify=False) as client:
            resp = await client.get(
                proxy_url,
                headers={
                    "Host": host,
                    "User-Agent": user_agent,
                    "Referer": referer,
                },
                timeout=10,
            )
            return web.Response(
                body=resp.content,
                status=resp.status_code,
                content_type=resp.headers.get("content-type", "application/octet-stream"),
            )
    except Exception as e:
        logger.error("Proxy error: %s", e)
        return web.Response(status=502, text="Proxy error")


def create_proxy_app():
    """Create the aiohttp reverse proxy application."""
    app = web.App()
    app.router.add_route("*", "/{path:.*}", handle_font_request)
    return app


# --- Main ---

def main():
    parser = argparse.ArgumentParser(description="FontMirror DNS/Proxy")
    parser.add_argument("--dns", action="store_true", help="Run DNS server (requires root)")
    parser.add_argument("--proxy", action="store_true", help="Run reverse proxy only")
    parser.add_argument("--both", action="store_true", help="Run both DNS and proxy")
    parser.add_argument("--dns-port", type=int, default=DNS_PORT)
    parser.add_argument("--proxy-port", type=int, default=PROXY_PORT)
    args = parser.parse_args()

    if not (args.dns or args.proxy or args.both):
        parser.print_help()
        print("\nExample:")
        print("  sudo python proxy/fontmirror_dns.py --both")
        print("  python proxy/fontmirror_dns.py --proxy")
        sys.exit(1)

    if args.dns or args.both:
        dns_server = FontMirrorDNS(port=args.dns_port)
        dns_thread = threading.Thread(target=dns_server.start, daemon=True)
        dns_thread.start()
        logger.info("DNS server started on port %d", args.dns_port)

    if args.proxy or args.both:
        app = create_proxy_app()
        logger.info("Reverse proxy starting on port %d", args.proxy_port)
        web.run_app(app, host="0.0.0.0", port=args.proxy_port)
    elif args.dns:
        # DNS only mode - block main thread
        logger.info("Running in DNS-only mode. Press Ctrl+C to stop.")
        try:
            signal.pause()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
