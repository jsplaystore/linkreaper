import requests
import sys
import time
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from colorama import init, Fore, Style




init(autoreset=True)

TIMEOUT = 8
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; DeadLinkScanner/1.0)"
}



def fetch_page(url):
    try:
        resp = requests.get(url, timeout=TIMEOUT, headers=HEADERS, allow_redirects=True)
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as e:
        print(Fore.RED + f"  Could not fetch page: {e}")
        sys.exit(1)



def extract_links(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    links = set()
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        full = urljoin(base_url, href)
        parsed = urlparse(full)
        if parsed.scheme in ("http", "https"):
            links.add(full)
    return sorted(links)


def check_link(url):
    try:
        resp = requests.head(url, timeout = TIMEOUT, headers = HEADERS, allow_redirects=True)
        if resp.status_code == 405:
            resp = requests.get(url, timeout=TIMEOUT, headers=HEADERS, stream=True)
        return resp.status_code
    except requests.exceptions.ConnectionError:
        return "CONNECTION_ERROR"
    except requests.exceptions.Timeout:
        return "TIMEOUT"
    except requests.exceptions.TooManyRedirects:
        return "TOO_MANY_REDIRECTS"
    except requests.exceptions.RequestException as e:
        return f"ERROR: {e}"
    except Exception as e:
        return f"EXCEPTION: {type(e).__name__}: {e}"
    


def is_broken(status):
    if isinstance(status, int):
        return status >= 400
    return True


def scan(url):
    print(Style.BRIGHT + f"\n Scanning: {url}\n")
    html = fetch_page(url)
    links = extract_links(html, url)

    if not links:
        print(Fore.YELLOW + "  No links found on this page.")
        return

    print(f"  Found {len(links)} links — checking each one...\n")

    broken = []
    ok_count = 0

    for i, link in enumerate(links, 1):
        prefix = f"  [{i:>3}/{len(links)}]"
        status = check_link(link)

        if is_broken(status):
            broken.append((link, status))
            label = str(status)
            print(Fore.RED + f"{prefix} BROKEN  ({label:>25})  {link}")
        else:
            ok_count += 1
            print(Fore.GREEN + f"{prefix} OK      ({str(status):>25})  {link}")

        time.sleep(0.05)  # gentle rate limit

    print()
    print(Style.BRIGHT + "=" * 70)
    print(Style.BRIGHT + f"  Results: {ok_count} OK  |  {len(broken)} BROKEN  |  {len(links)} total")
    print("=" * 70)

    if broken:
        print(Fore.RED + Style.BRIGHT + "\n  BROKEN LINKS:\n")
        for link, status in broken:
            print(Fore.RED + f"    [{status}]  {link}")
    else:
        print(Fore.GREEN + Style.BRIGHT + "\n  All links are working!")

    print()
    return broken


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(Style.BRIGHT + "\n  Usage: python scanner.py <URL>\n")
        print("  Example: python scanner.py https://example.com\n")
        sys.exit(1)

    target = sys.argv[1]
    if not target.startswith(("http://", "https://")):
        target = "https://" + target

    scan(target)
