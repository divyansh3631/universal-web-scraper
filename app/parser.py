from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re
from typing import List, Dict, Optional, Tuple

class HTMLContentParser:
    def __init__(self, html: str, base_url: str):
        self.soup = BeautifulSoup(html, 'lxml')
        self.base_url = base_url
        self.noise_selectors = [
            '[class*="cookie"]', '[class*="banner"]', '[id*="cookie"]',
            '[class*="modal"]', '[class*="popup"]', '[class*="overlay"]',
            '[class*="newsletter"]', '[aria-label*="cookie"]'
        ]

    def extract_meta(self) -> Dict:
        title = ""
        title_tag = self.soup.find('title')
        if title_tag:
            title = title_tag.get_text().strip()
        else:
            og_title = self.soup.find('meta', property='og:title')
            if og_title:
                title = og_title.get('content', '')

        description = ""
        desc_tag = self.soup.find('meta', attrs={'name': 'description'})
        if desc_tag:
            description = desc_tag.get('content', '')
        else:
            og_desc = self.soup.find('meta', property='og:description')
            if og_desc:
                description = og_desc.get('content', '')

        language = "en"
        html_tag = self.soup.find('html')
        if html_tag:
            language = html_tag.get('lang', 'en')

        canonical = None
        canon_tag = self.soup.find('link', rel='canonical')
        if canon_tag:
            canonical = canon_tag.get('href')

        return {
            "title": title,
            "description": description,
            "language": language,
            "canonical": canonical
        }

    def remove_noise(self):
        for selector in self.noise_selectors:
            for node in self.soup.select(selector):
                node.decompose()

    def extract_sections(self) -> List[Dict]:
        self.remove_noise()
        sections = []
        
        landmarks = ['header', 'nav', 'main', 'section', 'article', 'aside', 'footer']
        for landmark in landmarks:
            for idx, elem in enumerate(self.soup.find_all(landmark)):
                section = self._parse_section(elem, f"{landmark}-{idx}", landmark)
                if section and section['content']['text']:
                    sections.append(section)

        if not sections:
            main_content = self.soup.find('body')
            if main_content:
                section = self._parse_section(main_content, "main-0", "section")
                if section:
                    sections.append(section)

        return sections

    def _parse_section(self, elem, section_id: str, hint: str) -> Optional[Dict]:
        headings = []
        for h_tag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            for h in elem.find_all(h_tag):
                text = h.get_text(strip=True)
                if text:
                    headings.append(text)

        all_text = elem.get_text(strip=True, separator=' ')
        if not all_text or len(all_text) < 10:
            return None

        text_parts = []
        for p in elem.find_all('p'):
            p_text = p.get_text(strip=True)
            if p_text:
                text_parts.append(p_text)
        
        text = ' '.join(text_parts) if text_parts else all_text

        links = []
        for a in elem.find_all('a'):
            href = a.get('href', '')
            if href and not href.startswith('#'):
                abs_url = urljoin(self.base_url, href)
                link_text = a.get_text(strip=True)
                if link_text:
                    links.append({"text": link_text, "href": abs_url})

        images = []
        for img in elem.find_all('img'):
            src = img.get('src', '')
            if src:
                abs_src = urljoin(self.base_url, src)
                alt = img.get('alt', '')
                images.append({"src": abs_src, "alt": alt})

        lists = []
        for ul in elem.find_all('ul'):
            items = [li.get_text(strip=True) for li in ul.find_all('li')]
            if items:
                lists.append(items)

        tables = []
        for table in elem.find_all('table'):
            table_data = {"rows": len(table.find_all('tr')), "cols": len(table.find_all(['th', 'td']))}
            tables.append(table_data)

        section_type = self._determine_section_type(hint, headings, text, elem)
        
        label = headings[0] if headings else self._generate_label(text)

        raw_html = str(elem)[:500] if elem else ""
        truncated = len(str(elem)) > 500 if elem else False

        return {
            "id": section_id,
            "type": section_type,
            "label": label,
            "sourceUrl": self.base_url,
            "content": {
                "headings": headings,
                "text": text[:1000],
                "links": links[:20],
                "images": images[:10],
                "lists": lists[:5],
                "tables": tables
            },
            "rawHtml": raw_html,
            "truncated": truncated
        }

    def _determine_section_type(self, hint: str, headings: List[str], text: str, elem) -> str:
        text_lower = text.lower()
        heading_text = ' '.join(headings).lower() if headings else ''

        if hint == 'nav' or 'navigation' in text_lower:
            return 'nav'
        if hint == 'footer' or 'copyright' in text_lower:
            return 'footer'
        if 'pricing' in heading_text or 'plans' in heading_text:
            return 'pricing'
        if 'faq' in heading_text or 'questions' in heading_text:
            return 'faq'
        
        has_hero_indicators = any(word in text_lower[:200] for word in ['welcome', 'get started', 'discover', 'introducing'])
        if hint == 'header' or (len(headings) > 0 and has_hero_indicators):
            return 'hero'

        if len(elem.find_all(['ul', 'ol'])) > 3:
            return 'list'
        if len(elem.find_all(class_=lambda x: x and ('grid' in x or 'card' in x))) > 2:
            return 'grid'

        return 'section'

    def _generate_label(self, text: str) -> str:
        words = text.split()[:7]
        label = ' '.join(words)
        if len(text.split()) > 7:
            label += '...'
        return label if label else 'Untitled Section'

    def analyze_complexity(self) -> Dict:
        script_tags = len(self.soup.find_all('script'))
        has_spa_indicators = any(self.soup.find(id=lambda x: x and y in x) for y in ['react', 'vue', 'app'])
        text_density = len(self.soup.get_text(strip=True))
        
        return {
            "script_count": script_tags,
            "has_spa": has_spa_indicators,
            "text_density": text_density,
            "likely_needs_js": script_tags > 10 or has_spa_indicators or text_density < 500
        }