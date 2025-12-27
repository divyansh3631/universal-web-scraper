from pydantic import BaseModel, HttpUrl
from typing import List, Optional, Literal
from datetime import datetime

class ScrapeRequest(BaseModel):
    url: HttpUrl

class LinkItem(BaseModel):
    text: str
    href: str

class ImageItem(BaseModel):
    src: str
    alt: str

class SectionContent(BaseModel):
    headings: List[str]
    text: str
    links: List[LinkItem]
    images: List[ImageItem]
    lists: List[List[str]]
    tables: List[dict]

class Section(BaseModel):
    id: str
    type: Literal["hero", "section", "nav", "footer", "list", "grid", "faq", "pricing", "unknown"]
    label: str
    sourceUrl: str
    content: SectionContent
    rawHtml: str
    truncated: bool

class Interactions(BaseModel):
    clicks: List[str]
    scrolls: int
    pages: List[str]

class ErrorItem(BaseModel):
    message: str
    phase: str

class MetaData(BaseModel):
    title: str
    description: str
    language: str
    canonical: Optional[str]

class ScraperResult(BaseModel):
    url: str
    scrapedAt: str
    meta: MetaData
    sections: List[Section]
    interactions: Interactions
    errors: List[ErrorItem]

class ScrapeResponse(BaseModel):
    result: ScraperResult