import httpx
import asyncio
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from .parser import HTMLContentParser
from datetime import datetime, timezone
import re
from urllib.parse import urljoin, urlparse

class WebScraper:
    def __init__(self):
        self.timeout = 30
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

    async def scrape(self, url: str) -> dict:
        errors = []
        interactions = {
            "clicks": [],
            "scrolls": 0,
            "pages": [url]
        }

        try:
            html, strategy = await self._fetch_with_fallback(url, errors, interactions)
            
            parser = HTMLContentParser(html, url)
            meta = parser.extract_meta()
            sections = parser.extract_sections()

            if not sections:
                errors.append({
                    "message": "No sections could be extracted from the page",
                    "phase": "parse"
                })
                sections = [{
                    "id": "fallback-0",
                    "type": "unknown",
                    "label": "Page Content",
                    "sourceUrl": url,
                    "content": {
                        "headings": [],
                        "text": "Failed to extract structured content",
                        "links": [],
                        "images": [],
                        "lists": [],
                        "tables": []
                    },
                    "rawHtml": "",
                    "truncated": False
                }]

            return {
                "url": url,
                "scrapedAt": datetime.now(timezone.utc).isoformat(),
                "meta": meta,
                "sections": sections,
                "interactions": interactions,
                "errors": errors
            }

        except Exception as e:
            errors.append({
                "message": f"Scraping failed: {str(e)}",
                "phase": "general"
            })
            return self._create_error_result(url, errors, interactions)

    async def _fetch_with_fallback(self, url: str, errors: list, interactions: dict) -> tuple:
        try:
            html = await self._static_fetch(url)
            parser = HTMLContentParser(html, url)
            complexity = parser.analyze_complexity()

            if complexity['likely_needs_js']:
                errors.append({
                    "message": "Page appears JS-heavy, using browser rendering",
                    "phase": "fetch"
                })
                html = await self._js_fetch(url, errors, interactions)
                return html, "js"
            
            return html, "static"

        except Exception as e:
            errors.append({
                "message": f"Static fetch failed: {str(e)}, trying JS rendering",
                "phase": "fetch"
            })
            try:
                html = await self._js_fetch(url, errors, interactions)
                return html, "js"
            except Exception as js_e:
                errors.append({
                    "message": f"JS rendering also failed: {str(js_e)}",
                    "phase": "render"
                })
                raise

    async def _static_fetch(self, url: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url, headers=self.headers)
                response.raise_for_status()
                return response.text
        except Exception as e:
            raise Exception(f"HTTP error: {str(e)}")

    async def _js_fetch(self, url: str, errors: list, interactions: dict) -> str:
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=True,
                    args=['--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage']
                )
                context = await browser.new_context(
                    user_agent=self.headers['User-Agent'],
                    viewport={'width': 1920, 'height': 1080}
                )
                page = await context.new_page()

                try:
                    await page.goto(url, wait_until='domcontentloaded', timeout=self.timeout * 1000)
                    await page.wait_for_timeout(2000)
                    
                    await self._handle_interactions(page, errors, interactions)
                    
                    html = await page.content()
                    return html

                except PlaywrightTimeout as e:
                    errors.append({
                        "message": f"Page load timeout: {str(e)}",
                        "phase": "render"
                    })
                    html = await page.content()
                    return html

                except Exception as e:
                    errors.append({
                        "message": f"Page error: {str(e)}",
                        "phase": "render"
                    })
                    html = await page.content()
                    return html

                finally:
                    await browser.close()
        except Exception as e:
            raise Exception(f"Playwright initialization error: {str(e)}")

    async def _handle_interactions(self, page, errors: list, interactions: dict):
        try:
            await page.wait_for_timeout(1000)

            tab_selectors = [
                'button[role="tab"]',
                '[role="tab"]',
                '.tab',
                '[class*="tab"]:not([class*="table"])'
            ]
            
            for selector in tab_selectors:
                tabs = await page.query_selector_all(selector)
                if tabs and len(tabs) > 1:
                    for i, tab in enumerate(tabs[:3]):
                        try:
                            await tab.click(timeout=2000)
                            interactions['clicks'].append(f"{selector}[{i}]")
                            await page.wait_for_timeout(500)
                        except:
                            pass
                    break

            load_more_selectors = [
                'button:has-text("Load more")',
                'button:has-text("Show more")',
                'button:has-text("View more")',
                '[class*="load-more"]',
                '[class*="show-more"]'
            ]

            for selector in load_more_selectors:
                try:
                    button = await page.query_selector(selector)
                    if button:
                        for _ in range(2):
                            try:
                                await button.click(timeout=2000)
                                interactions['clicks'].append(selector)
                                await page.wait_for_timeout(1000)
                            except:
                                break
                        break
                except:
                    pass

            for i in range(3):
                try:
                    await page.evaluate('window.scrollBy(0, window.innerHeight)')
                    interactions['scrolls'] += 1
                    await page.wait_for_timeout(800)
                except:
                    break

            next_selectors = [
                'a:has-text("Next")',
                'a:has-text("next")',
                '[rel="next"]',
                '.next',
                '[class*="next"]'
            ]

            for i in range(2):
                next_clicked = False
                for selector in next_selectors:
                    try:
                        next_link = await page.query_selector(selector)
                        if next_link:
                            href = await next_link.get_attribute('href')
                            if href:
                                await next_link.click(timeout=2000)
                                await page.wait_for_load_state('networkidle', timeout=5000)
                                new_url = page.url
                                if new_url not in interactions['pages']:
                                    interactions['pages'].append(new_url)
                                    interactions['clicks'].append(f"pagination-{selector}")
                                    next_clicked = True
                                    await page.wait_for_timeout(1000)
                                    break
                    except:
                        pass
                if not next_clicked:
                    break

        except Exception as e:
            errors.append({
                "message": f"Interaction handling error: {str(e)}",
                "phase": "interaction"
            })

    def _create_error_result(self, url: str, errors: list, interactions: dict) -> dict:
        return {
            "url": url,
            "scrapedAt": datetime.now(timezone.utc).isoformat(),
            "meta": {
                "title": "",
                "description": "",
                "language": "en",
                "canonical": None
            },
            "sections": [{
                "id": "error-0",
                "type": "unknown",
                "label": "Error",
                "sourceUrl": url,
                "content": {
                    "headings": [],
                    "text": "Failed to scrape content",
                    "links": [],
                    "images": [],
                    "lists": [],
                    "tables": []
                },
                "rawHtml": "",
                "truncated": False
            }],
            "interactions": interactions,
            "errors": errors
        }