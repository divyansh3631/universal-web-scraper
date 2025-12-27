# Universal Web Scraper

A full-stack web scraper that handles static and JavaScript-rendered content with intelligent interaction handling.

## Setup and Run

### Prerequisites
- Python 3.10+
- Node.js 18+
- 4GB RAM minimum

### Quick Start
```bash
chmod +x run.sh
./run.sh
```

The server will start on `http://localhost:8000`

### Manual Setup (if run.sh fails)
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium

cd frontend
npm install
npm run build
cd ..

uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Testing URLs

### Static Content
- https://httpbin.org/html
  - Tests: Basic static scraping, HTML parsing
  - Expected: Single section with Moby-Dick text content

### Static with Structure
- https://news.ycombinator.com/
  - Tests: Section extraction, link parsing, meta data
  - Expected: Main section with articles, links, and navigation

### Practice Scraping Site
- https://quotes.toscrape.com/
  - Tests: Multiple sections, quote extraction
  - Expected: Multiple sections with quotes and author information
## API Usage

### Health Check
```bash
curl http://localhost:8000/healthz
```

### Scrape URL
```bash
curl -X POST http://localhost:8000/scrape \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com"}'
```

## Known Limitations

- Single-domain scraping (doesn't follow external links)
- 30-second timeout per page
- Chromium only for JS rendering
- Some sites may block automation
- Heavy JS apps may need longer timeouts

## Performance Notes

Optimized for 16GB RAM systems:
- Headless browser mode only
- Limited concurrent requests
- Automatic cleanup after each scrape
- Efficient HTML parsing with selectolax

## Troubleshooting

**Playwright install fails:**
```bash
playwright install --with-deps chromium
```

**Port 8000 in use:**
```bash
uvicorn app.main:app --port 8001
```

**Frontend not building:**
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
npm run build
```