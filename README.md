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

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

Then open http://localhost:8080
