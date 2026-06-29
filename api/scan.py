from flask import Flask, request, jsonify, send_file
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import os

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), '..', 'public'), static_url_path='')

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

@app.route("/")
def index():
    return send_file(os.path.join(os.path.dirname(__file__), '..', 'public', 'index.html'))

@app.route("/api/scan", methods=["POST"])
def scan():
    try:
        data = request.get_json()
        url = data.get("url", "").strip()
        if not url:
            return jsonify({"error": "No URL provided"}), 400
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
    except Exception:
        return jsonify({"error": "Invalid request"}), 400

    try:
        html = fetch_page(url)
        page_status = "WORKING"
    except Exception as e:
        return jsonify({"error": f"Could not fetch {url}: {str(e)}", "page_status": "BROKEN"}), 200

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
    return jsonify({
        "page_status": page_status,
        "links": results,
        "total": len(results),
        "ok_count": len(results) - len(broken),
        "broken_count": len(broken),
    })
