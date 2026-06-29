import json
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

TIMEOUT = 8
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; DeadLinkScanner/1.0)"}
MAX_LINKS = 50

def fetch_page(url):
    resp = requests.get(url, timeout=TIMEOUT, headers=HEADERS, allow_redirects=True)
    resp.raise_for_status()
    return resp.text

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
    return sorted(links)[:MAX_LINKS]

def check_link(url):
    try:
        resp = requests.head(url, timeout=TIMEOUT, headers=HEADERS, allow_redirects=True)
        if resp.status_code == 405:
            resp = requests.get(url, timeout=TIMEOUT, headers=HEADERS, stream=True)
        return resp.status_code
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return "TIMEOUT"
    except requests.exceptions.TooManyRedirects:
        return "TOO_MANY_REDIRECTS"
    except Exception:
        return "ERROR"

def is_broken(status):
    if isinstance(status, int):
        return status >= 400
    return True

def handler(request):
    if request.method != "POST":
        return {"error": "Method not allowed"}, 405

    try:
        data = request.get_json()
        url = data.get("url", "").strip()
        if not url:
            return {"error": "No URL provided"}, 400
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
    except Exception:
        return {"error": "Invalid request"}, 400

    try:
        html = fetch_page(url)
        page_status = "WORKING"
    except Exception as e:
        return {"error": f"Could not fetch {url}: {str(e)}", "page_status": "BROKEN"}, 200

    links_found = extract_links(html, url)
    results = []
    for link in links_found:
        status = check_link(link)
        results.append({
            "url": link,
            "status": str(status),
            "broken": is_broken(status),
        })

    broken = [r for r in results if r["broken"]]
    return {
        "page_status": page_status,
        "links": results,
        "total": len(results),
        "ok_count": len(results) - len(broken),
        "broken_count": len(broken),
    }
