# Fontrack

**Google Fonts is a passive surveillance network. Fontrack proves it.**

Every website using Google Fonts sends your full page URL to Google through the HTTP Referer header. Google Fonts is embedded on 50%+ of all websites. Google doesn't need Analytics, cookies, or tracking scripts. Your fonts already tell them everywhere you go.

Fontrack intercepts font requests locally and reconstructs your complete browsing history in real-time, showing exactly what Google sees when you browse the web.

## The problem

Google's own documentation confirms they receive:
- Your **IP address**
- The **full URL of every page you visit** (via Referer header)
- Your **browser and OS** (via User-Agent)

This happens on every site that uses Google Fonts. No opt-out. No consent dialog. No cookie banner covers this.

Source: [Google Fonts Privacy FAQ](https://developers.google.com/fonts/faq/privacy)

> "The Google Fonts API logs the details of the HTTP request, which includes the timestamp, requested URL, and all headers provided in connection with the request (including Referer)."

## Quick start

```bash
pip install -r requirements.txt

# Terminal 1: Start dashboard
python fontrack/dashboard/app.py

# Terminal 2: Start proxy
mitmdump -s fontrack/proxy/fontrack_mitm.py

# Configure browser proxy to localhost:8080
# Open http://localhost:8888
# Browse the web normally
# Watch your history appear on the dashboard
```

## How it works

1. **mitmproxy** intercepts browser traffic and filters for requests to `fonts.googleapis.com` and `fonts.gstatic.com`
2. For each font request, the addon extracts the **Referer header** (the page you're visiting) and metadata
3. This data is sent to the **Fontrack dashboard** via local API
4. The dashboard displays your reconstructed browsing history in real-time via WebSocket

The proxy does **not** modify or block any requests. Fonts load normally. The user experience is unchanged. We're observing what Google already sees.

For full technical details, see [docs/TECHNICAL.md](docs/TECHNICAL.md).

## Alternative: DNS redirect approach

For a zero-configuration demo (no browser proxy settings), Fontrack includes a DNS-based approach:

```bash
# Option 1: Run both DNS server and reverse proxy
sudo python fontrack/proxy/fontrack_dns.py --both

# Option 2: Use /etc/hosts override + reverse proxy only
# Add to /etc/hosts:
#   127.0.0.1   fonts.googleapis.com
#   127.0.0.1   fonts.gstatic.com
python fontrack/proxy/fontrack_dns.py --proxy
```

## The numbers

- **50%+** of all websites use Google Fonts (54% desktop, 47% mobile - HTTP Archive 2025)
- **50+ million** websites globally load fonts from Google
- Google Fonts serves **70+ trillion** font requests
- A German court ruled this **violates GDPR** (January 2022)
- **Zero** websites ask consent for font-based tracking

## Finnish scan results

We scanned **1,001 top Finnish (.fi) domains** across media, government, municipalities, education, healthcare, finance, retail, and more.

**Result: 204 out of 1,001 domains (20.4%) use Google Fonts.**

One in five Finnish websites silently sends your browsing data to Google through font requests. Notable findings:

- **Municipal websites**: vantaa.fi, kouvola.fi, joensuu.fi, seinajoki.fi, mikkeli.fi and 30+ other Finnish cities
- **Government agencies**: ilmatieteenlaitos.fi, kansalliskirjasto.fi, finanssivalvonta.fi, luke.fi
- **Healthcare**: diacor.fi, apteekki.fi, kaypahoito.fi, terveyskirjasto.fi, fimnet.fi
- **Media**: kauppalehti.fi, kaleva.fi, tivi.fi, liiga.fi
- **Political parties**: kokoomus.fi, keskusta.fi, vihreat.fi, perussuomalaiset.fi

The most commonly loaded Google Fonts across Finnish sites: **Open Sans**, **Roboto**, **Montserrat**, **Lato**, **Poppins**, and **Source Sans Pro**.

Full results: [`fontrack/scanner/results/scan_results.csv`](fontrack/scanner/results/scan_results.csv)

```bash
# Run the scanner yourself
python fontrack/scanner/scan_fi.py --sample

# Scan top N .fi domains from Tranco list
python fontrack/scanner/scan_fi.py --tranco 1000

# Scan custom domain list
python fontrack/scanner/scan_fi.py --input domains.txt
```

## Defense

Website operators can eliminate this tracking entirely. See [docs/DEFENSE.md](docs/DEFENSE.md) for mitigations.

The simplest fix: **self-host your fonts**. Download Google Fonts and serve them from your own domain.

## Legal context

A German court ruled Google Fonts violates GDPR in January 2022. See [docs/GDPR.md](docs/GDPR.md) for the full legal analysis.

## Project structure

```
fontrack/
├── proxy/
│   ├── fontrack_mitm.py     # mitmproxy addon - intercepts font requests
│   └── fontrack_dns.py      # DNS redirect approach (alternative)
├── dashboard/
│   ├── app.py                 # FastAPI server with WebSocket
│   └── static/
│       ├── index.html          # dashboard UI
│       ├── style.css           # dark surveillance theme
│       └── dashboard.js        # WebSocket client
├── scanner/
│   ├── scan_fi.py             # .fi domain Google Fonts scanner
│   └── results/               # scan output CSVs
└── docs/
    ├── TECHNICAL.md           # how it works technically
    ├── DEFENSE.md             # mitigations for site operators
    └── GDPR.md                # legal context
```

## Research

**Bountyy Oy** - [https://bountyy.fi](https://bountyy.fi)

Part of the **Invisible Web Attack Surface** research series:
- [DeadPixel](https://github.com/bountyyfi/deadpixel) - Favicon tracking
- [ComfortSans](https://github.com/bountyyfi/ComfortSans) - Font ligature phishing
- [GhostDirective](https://github.com/bountyyfi/ghostdirective) - AI metadata poisoning
- [Fontrack](https://github.com/bountyyfi/fontrack) - Google Fonts surveillance

## License

MIT License. See [LICENSE](LICENSE).
