from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from .models import ScrapeRequest, ScrapeResponse
from .scraper import WebScraper
import os
from pathlib import Path

app = FastAPI(title="Universal Web Scraper")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

scraper = WebScraper()

frontend_path = Path(__file__).parent.parent / "frontend" / "dist"
if frontend_path.exists():
    app.mount("/assets", StaticFiles(directory=frontend_path / "assets"), name="assets")

@app.get("/healthz")
async def health_check():
    return {"status": "ok"}

@app.post("/scrape", response_model=ScrapeResponse)
async def scrape_url(request: ScrapeRequest):
    url = str(request.url)
    
    if not url.startswith(('http://', 'https://')):
        raise HTTPException(status_code=400, detail="Only http(s) URLs are supported")
    
    try:
        result = await scraper.scrape(url)
        return {"result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    index_file = frontend_path / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("""
        <html><body>
            <h1>Web Scraper API</h1>
            <p>Frontend not built. Run: cd frontend && npm install && npm run build</p>
            <p>API Endpoints:</p>
            <ul>
                <li>GET /healthz</li>
                <li>POST /scrape</li>
            </ul>
        </body></html>
    """)