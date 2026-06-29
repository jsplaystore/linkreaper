import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
from scanner import fetch_page, extract_links, check_link, is_broken
import time

PORT = 8080

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Dead Link Scanner</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Segoe UI', system-ui, sans-serif;
      background: #0f0f13;
      color: #e0e0e0;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 48px 16px;
    }
    h1 {
      font-size: 2rem;
      font-weight: 700;
      color: #fff;
      margin-bottom: 6px;
      letter-spacing: -0.5px;
    }
    .subtitle {
      color: #888;
      font-size: 0.95rem;
      margin-bottom: 36px;
    }
    .card {
      background: #1a1a24;
      border: 1px solid #2a2a38;
      border-radius: 12px;
      padding: 32px;
      width: 100%;
      max-width: 720px;
    }
    .input-row {
      display: flex;
      gap: 10px;
    }
    input[type="text"] {
      flex: 1;
      padding: 12px 16px;
      background: #111118;
      border: 1px solid #333;
      border-radius: 8px;
      color: #fff;
      font-size: 0.95rem;
      outline: none;
      transition: border-color 0.2s;
    }
    input[type="text"]:focus { border-color: #6366f1; }
    button {
      padding: 12px 24px;
      background: #6366f1;
      border: none;
      border-radius: 8px;
      color: #fff;
      font-size: 0.95rem;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.2s;
      white-space: nowrap;
    }
    button:hover { background: #4f52e0; }
    button:disabled { background: #444; cursor: not-allowed; }

    #status {
      margin-top: 24px;
      font-size: 0.9rem;
      color: #aaa;
      min-height: 20px;
    }
    #progress-bar {
      width: 100%;
      height: 4px;
      background: #2a2a38;
      border-radius: 2px;
      margin-top: 8px;
      overflow: hidden;
      display: none;
    }
    #progress-fill {
      height: 100%;
      background: #6366f1;
      width: 0%;
      transition: width 0.3s ease;
    }

    #results { margin-top: 28px; }
    .summary {
      display: flex;
      gap: 16px;
      margin-bottom: 20px;
      flex-wrap: wrap;
    }
    .stat {
      background: #111118;
      border: 1px solid #2a2a38;
      border-radius: 8px;
      padding: 12px 20px;
      text-align: center;
    }
    .stat .number { font-size: 1.6rem; font-weight: 700; }
    .stat .label  { font-size: 0.75rem; color: #888; margin-top: 2px; }
    .stat.ok    .number { color: #22c55e; }
    .stat.broken .number { color: #ef4444; }
    .stat.total  .number { color: #6366f1; }

    .link-list { display: flex; flex-direction: column; gap: 6px; }
    .link-item {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 8px 12px;
      border-radius: 6px;
      font-size: 0.82rem;
      background: #111118;
      border: 1px solid #1e1e2a;
      word-break: break-all;
    }
    .link-item.broken { border-color: #3d1a1a; background: #1a0f0f; }
    .link-item.ok     { border-color: #0f2a1a; background: #0a1a0f; }
    .badge {
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 0.75rem;
      font-weight: 700;
      flex-shrink: 0;
    }
    .badge.ok     { background: #14532d; color: #4ade80; }
    .badge.broken { background: #450a0a; color: #f87171; }
    .section-title {
      font-size: 0.8rem;
      font-weight: 600;
      color: #888;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      margin-bottom: 10px;
      margin-top: 20px;
    }
    a.link-url { color: inherit; text-decoration: none; }
    a.link-url:hover { text-decoration: underline; }
  </style>
</head>
<body>
  <h1>Dead Link Scanner</h1>
  <p class="subtitle">Paste a URL — we'll crawl every link and tell you which ones are broken.</p>

  <div class="card">
    <div class="input-row">
      <input type="text" id="urlInput" placeholder="https://example.com" />
      <button id="scanBtn" onclick="startScan()">Scan</button>
    </div>
    <div id="status"></div>
    <div id="progress-bar"><div id="progress-fill"></div></div>
    <div id="results"></div>
  </div>

  <script>
    async function startScan() {
      const url = document.getElementById('urlInput').value.trim();
      if (!url) return;

      const btn = document.getElementById('scanBtn');
      const status = document.getElementById('status');
      const bar = document.getElementById('progress-bar');
      const fill = document.getElementById('progress-fill');
      const results = document.getElementById('results');

      btn.disabled = true;
      btn.textContent = 'Scanning...';
      results.innerHTML = '';
      bar.style.display = 'block';
      fill.style.width = '0%';
      status.textContent = 'Fetching page...';

      try {
        const resp = await fetch('/scan', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url })
        });
        const data = await resp.json();

        if (data.error) {
          status.textContent = 'Error: ' + data.error;
          const results = document.getElementById('results');
          results.innerHTML = `<div style="margin-top: 16px; padding: 12px; background: #111118; border-radius: 8px; text-align: center;">
            Website Status: <span style="color: #ef4444">✗ Down</span>
          </div>`;
          return;
        }

        fill.style.width = '100%';
        status.textContent = 'Done.';
        renderResults(data);
      } catch (e) {
        status.textContent = 'Request failed: ' + e.message;
      } finally {
        btn.disabled = false;
        btn.textContent = 'Scan';
      }
    }

    document.getElementById('urlInput').addEventListener('keydown', e => {
      if (e.key === 'Enter') startScan();
    });

    function renderResults(data) {
      const results = document.getElementById('results');
      const { links, ok_count, broken_count, total } = data;

      let html = `
        <div class="summary">
          <div class="stat total"><div class="number">${total}</div><div class="label">Total</div></div>
          <div class="stat ok"><div class="number">${ok_count}</div><div class="label">OK</div></div>
          <div class="stat broken"><div class="number">${broken_count}</div><div class="label">Broken</div></div>
        </div>`;

      const pageStatus = data.page_status === "WORKING"
        ? '<span style="color: #22c55e">✓ Working</span>'
        : '<span style="color: #ef4444">✗ Broken</span>';
      html += `<div style="margin-top: 16px; padding: 12px; background: #111118; border-radius: 8px; text-align: center;">
        Website Status: ${pageStatus}
      </div>`;

      const broken = links.filter(l => l.broken);
      const ok = links.filter(l => !l.broken);

      if (broken.length) {
        html += `<div class="section-title">Broken Links (${broken.length})</div><div class="link-list">`;
        for (const l of broken) {
          html += `<div class="link-item broken">
            <span class="badge broken">${l.status}</span>
            <a class="link-url" href="${l.url}" target="_blank">${l.url}</a>
          </div>`;
        }
        html += `</div>`;
      }

      if (ok.length) {
        html += `<div class="section-title">Working Links (${ok.length})</div><div class="link-list">`;
        for (const l of ok) {
          html += `<div class="link-item ok">
            <span class="badge ok">${l.status}</span>
            <a class="link-url" href="${l.url}" target="_blank">${l.url}</a>
          </div>`;
        }
        html += `</div>`;
      }

      results.innerHTML = html;
    }
  </script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # suppress default server logs

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML_PAGE.encode())

    def do_POST(self):
        if self.path != "/scan":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        try:
            payload = json.loads(body)
            url = payload.get("url", "").strip()
            if not url.startswith(("http://", "https://")):
                url = "https://" + url
        except (json.JSONDecodeError, KeyError):
            self._json({"error": "Invalid request"}, 400)
            return

        try:
            html = fetch_page(url)
            page_status = "WORKING"
        except SystemExit:
            self._json({"error": f"Could not fetch {url}", "page_status": "BROKEN"}, 200)
            return

        links_found = extract_links(html, url)
        results = []
        for link in links_found:
            status = check_link(link)
            results.append({
                "url": link,
                "status": str(status),
                "broken": is_broken(status),
            })
            time.sleep(0.02)

        broken = [r for r in results if r["broken"]]
        self._json({
            "page_status": page_status,
            "links": results,
            "total": len(results),
            "ok_count": len(results) - len(broken),
            "broken_count": len(broken),
        })

    def _json(self, data, code=200):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)



if __name__ == "__main__":
    server = HTTPServer(("", PORT), Handler)
    print(f"\n  Dead Link Scanner running at http://localhost:{PORT}\n")
    print("  Press Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")
