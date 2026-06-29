# LinkReaper

A dead link scanner. Paste a URL, it crawls every link on the page and tells you which ones are broken.

## Live

https://linkreaper.vercel.app

## How it works

- Fetches the target page and extracts all anchor links
- Checks each link via HTTP HEAD request (falls back to GET if needed)
- Reports status codes, separating broken (4xx/5xx) from working links
- Caps at 50 links per scan to stay within serverless timeout limits

## Stack

- Python + Flask (Vercel serverless)
- BeautifulSoup for HTML parsing
- Vanilla JS frontend

## Built with Claude

Claude assisted with debugging during the Vercel deployment process. The main issues it caught and fixed:

- **Wrong handler format** — the initial serverless function didn't expose a top-level `app` or `handler`, causing Vercel's Python runtime to reject the build
- **404 on root** — static file serving via `public/` didn't work on Vercel; Claude switched to inlining the HTML in Flask and serving it from a `GET /` route
- **Broken scan endpoint** — `/api/scan` POST requests were returning plain text errors instead of JSON because Vercel's file-based routing wasn't forwarding the path to Flask; fixed by adding explicit routing rules in `vercel.json`

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

Then open http://localhost:8080
