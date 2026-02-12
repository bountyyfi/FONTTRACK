"""
Finnish Domain Google Fonts Scanner

Scans a list of top Finnish (.fi) domains and checks if they load
Google Fonts, producing data for the research finding:
"X% of top Finnish websites feed your browsing history to Google through fonts."

This scanner checks publicly visible HTML only. No authentication,
no fuzzing, no exploitation.

Usage:
    python scanner/scan_fi.py --input domains.txt --output scanner/results/scan_results.csv
    python scanner/scan_fi.py --tranco 1000    # fetch top 1000 .fi from Tranco list
"""

import argparse
import csv
import logging
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger("fontrack-scanner")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

GOOGLE_FONTS_PATTERNS = [
    re.compile(r"fonts\.googleapis\.com", re.IGNORECASE),
    re.compile(r"fonts\.gstatic\.com", re.IGNORECASE),
]

SUBPAGES = ["/", "/about", "/contact"]

USER_AGENT = (
    "Mozilla/5.0 (compatible; Fontrack-Scanner/1.0; "
    "+https://github.com/bountyyfi/fontrack; security research)"
)

REQUEST_DELAY = 1.0  # seconds between requests (respectful crawling)


@dataclass
class ScanResult:
    domain: str
    uses_google_fonts: bool = False
    font_families: list[str] = field(default_factory=list)
    pages_checked: list[str] = field(default_factory=list)
    detection_page: str = ""
    error: str = ""


def extract_font_families(html: str) -> list[str]:
    """Extract Google Font family names from HTML content."""
    families = set()

    # Match each family= parameter in Google Fonts URLs
    # Works for both CSS1 (?family=Roboto|Open+Sans) and CSS2 (&family=X&family=Y)
    pattern = re.compile(
        r"family=([^&\"'\s]+)",
        re.IGNORECASE,
    )
    # Only extract from lines that reference Google Fonts
    for line in html.split("\n"):
        if not re.search(r"fonts\.googleapis\.com", line, re.IGNORECASE):
            continue
        for match in pattern.finditer(line):
            raw = match.group(1)
            # Handle multiple families separated by |
            for fam in raw.split("|"):
                name = fam.split(":")[0].replace("+", " ").replace("%20", " ")
                # Strip URL-encoded weight/style suffixes
                name = re.split(r"%[0-9A-Fa-f]{2}", name)[0].strip()
                if name:
                    families.add(name)

    return sorted(families)


def check_page_for_google_fonts(html: str) -> bool:
    """Check if HTML content references Google Fonts."""
    for pattern in GOOGLE_FONTS_PATTERNS:
        if pattern.search(html):
            return True
    return False


def scan_domain(domain: str, client: httpx.Client) -> ScanResult:
    """Scan a single domain for Google Fonts usage."""
    result = ScanResult(domain=domain)

    for subpage in SUBPAGES:
        url = f"https://{domain}{subpage}"
        result.pages_checked.append(subpage)

        try:
            resp = client.get(url, follow_redirects=True, timeout=10)
            html = resp.text

            if check_page_for_google_fonts(html):
                result.uses_google_fonts = True
                result.font_families = extract_font_families(html)
                result.detection_page = subpage
                logger.info(
                    "  [FOUND] %s%s - Google Fonts detected: %s",
                    domain,
                    subpage,
                    ", ".join(result.font_families) or "unknown families",
                )
                return result

        except httpx.TimeoutException:
            logger.debug("  Timeout: %s%s", domain, subpage)
        except httpx.ConnectError:
            logger.debug("  Connection failed: %s%s", domain, subpage)
        except Exception as e:
            logger.debug("  Error on %s%s: %s", domain, subpage, e)
            result.error = str(e)

        time.sleep(REQUEST_DELAY)

    logger.info("  [CLEAN] %s - No Google Fonts detected", domain)
    return result


def load_domains_from_file(path: str) -> list[str]:
    """Load domain list from a text file (one domain per line)."""
    domains = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                # Handle CSV format (rank,domain)
                if "," in line:
                    parts = line.split(",")
                    line = parts[-1].strip()
                domains.append(line)
    return domains


def fetch_tranco_fi_domains(count: int) -> list[str]:
    """Fetch top .fi domains from the Tranco list."""
    logger.info("Fetching Tranco list for .fi domains (target: %d)...", count)

    fi_domains = []

    try:
        with httpx.Client(timeout=30) as client:
            # Tranco provides a daily updated list
            resp = client.get("https://tranco-list.eu/top-1m.csv.zip")
            resp.raise_for_status()

            import io
            import zipfile

            with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
                csv_name = zf.namelist()[0]
                with zf.open(csv_name) as f:
                    reader = csv.reader(io.TextIOWrapper(f))
                    for row in reader:
                        if len(row) >= 2:
                            domain = row[1].strip()
                            if domain.endswith(".fi"):
                                fi_domains.append(domain)
                                if len(fi_domains) >= count:
                                    break

    except Exception as e:
        logger.error("Failed to fetch Tranco list: %s", e)
        logger.info("Falling back to a sample list of known Finnish domains")
        fi_domains = get_sample_fi_domains()

    logger.info("Found %d .fi domains", len(fi_domains))
    return fi_domains[:count]


def get_sample_fi_domains() -> list[str]:
    """Fallback list of well-known Finnish domains for testing."""
    return [
        "yle.fi",
        "hs.fi",
        "iltalehti.fi",
        "is.fi",
        "mtv.fi",
        "kauppalehti.fi",
        "tori.fi",
        "oikotie.fi",
        "helsinki.fi",
        "aalto.fi",
        "op.fi",
        "nordea.fi",
        "s-pankki.fi",
        "verkkokauppa.fi",
        "gigantti.fi",
        "power.fi",
        "prisma.fi",
        "k-ruoka.fi",
        "foodora.fi",
        "wolt.com",
        "posti.fi",
        "vr.fi",
        "finnair.fi",
        "hsl.fi",
        "traficom.fi",
        "dvv.fi",
        "vero.fi",
        "kela.fi",
        "eduskunta.fi",
        "valtioneuvosto.fi",
        "turku.fi",
        "tampere.fi",
        "oulu.fi",
        "espoo.fi",
        "vantaa.fi",
        "jyu.fi",
        "utu.fi",
        "tuni.fi",
        "lut.fi",
        "hanken.fi",
    ]


def write_results(results: list[ScanResult], output_path: str):
    """Write scan results to CSV."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "domain",
            "uses_google_fonts",
            "font_families",
            "detection_page",
            "pages_checked",
            "error",
        ])
        for r in results:
            writer.writerow([
                r.domain,
                r.uses_google_fonts,
                "; ".join(r.font_families),
                r.detection_page,
                "; ".join(r.pages_checked),
                r.error,
            ])

    logger.info("Results written to %s", path)


def print_summary(results: list[ScanResult]):
    """Print scan summary."""
    total = len(results)
    using = sum(1 for r in results if r.uses_google_fonts)
    pct = (using / total * 100) if total > 0 else 0

    print("\n" + "=" * 60)
    print("Fontrack .fi Domain Scan Results")
    print("=" * 60)
    print(f"Scanned:             {total} domains")
    print(f"Using Google Fonts:  {using} ({pct:.1f}%)")
    print(f"Not using:           {total - using} ({100 - pct:.1f}%)")
    print()

    if using > 0:
        print("Domains using Google Fonts:")
        for r in results:
            if r.uses_google_fonts:
                fonts = ", ".join(r.font_families) if r.font_families else "unknown"
                print(f"  {r.domain:<30} [{fonts}]")

    print()
    print(f"= Google receives browsing data for ~{pct:.0f}% of scanned Finnish web traffic")
    print("  Without cookies. Without consent. Without Analytics.")
    print("  Just fonts.")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description="Scan Finnish domains for Google Fonts usage"
    )
    parser.add_argument(
        "--input", "-i",
        help="Path to text file with domains (one per line)",
    )
    parser.add_argument(
        "--tranco", "-t",
        type=int,
        help="Fetch top N .fi domains from Tranco list",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Use built-in sample list of Finnish domains",
    )
    parser.add_argument(
        "--output", "-o",
        default="scanner/results/scan_results.csv",
        help="Output CSV path (default: scanner/results/scan_results.csv)",
    )
    args = parser.parse_args()

    if args.input:
        domains = load_domains_from_file(args.input)
    elif args.tranco:
        domains = fetch_tranco_fi_domains(args.tranco)
    elif args.sample:
        domains = get_sample_fi_domains()
    else:
        parser.print_help()
        print("\nExamples:")
        print("  python scanner/scan_fi.py --sample")
        print("  python scanner/scan_fi.py --tranco 1000")
        print("  python scanner/scan_fi.py --input domains.txt")
        sys.exit(1)

    logger.info("Starting scan of %d domains...", len(domains))

    results = []
    with httpx.Client(
        headers={"User-Agent": USER_AGENT},
        follow_redirects=True,
        timeout=10,
    ) as client:
        for i, domain in enumerate(domains, 1):
            logger.info("[%d/%d] Scanning %s...", i, len(domains), domain)
            result = scan_domain(domain, client)
            results.append(result)
            time.sleep(REQUEST_DELAY)

    write_results(results, args.output)
    print_summary(results)


if __name__ == "__main__":
    main()
