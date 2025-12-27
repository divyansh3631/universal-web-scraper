# Design Notes

## Static vs JS Fallback

**Strategy:** The scraper attempts static fetching first using httpx, then analyzes the HTML complexity. If the page has high script density, SPA indicators, or low text density, it automatically falls back to Playwright for JS rendering.

The heuristic checks for:
- More than 10 script tags
- Presence of React/Vue/App root elements
- Text content less than 500 characters

This approach minimizes resource usage while ensuring JS-heavy pages are properly rendered.

## Wait Strategy for JS

- [x] Network idle
- [ ] Fixed sleep
- [x] Wait for selectors
- [ ] All three

**Details:** We use network idle as the primary wait strategy since it indicates the page has finished loading dynamic content. Additionally, we implement 500-1000ms delays between interactions to allow for animations and dynamic updates to complete.

## Click & Scroll Strategy

**Click flows implemented:**
- Tab clicks: Searches for `[role="tab"]` and similar selectors, clicks up to 3 tabs
- Load more buttons: Detects "Load more", "Show more", "View more" text and clicks twice
- Pagination: Looks for "Next" links and rel="next" attributes

**Scroll / pagination approach:**
- Infinite scroll: Scrolls down by viewport height 3 times with 800ms delays
- Pagination: Follows "next" links up to 2 additional pages (depth=3 total)
- Both approaches update the interactions object with URLs visited

**Stop conditions:**
- Maximum 3 scroll operations
- Maximum 2 pagination clicks (3 pages total)
- 2-second timeout per interaction attempt
- Stops if element not found or click fails

## Section Grouping & Labels

**How we group DOM into sections:**
Sections are identified using HTML5 semantic landmarks (header, nav, main, section, article, footer). Each landmark element becomes a separate section. If no landmarks exist, the entire body is treated as one section.

Within each section, we extract structured content including headings, paragraphs, links, images, lists, and tables.

**How we derive section type and label:**
- Type: Determined by element tag name, heading content, and text analysis. For example, sections with "pricing" or "plans" in headings get type "pricing", navigation landmarks get "nav", etc.
- Label: Uses the first heading if available. If no heading exists, generates a label from the first 5-7 words of the section text with an ellipsis.

## Noise Filtering & Truncation

**What we filter out:**
Before parsing sections, we remove common noise elements using CSS selectors:
- Cookie banners (class or id containing "cookie")
- Modal overlays (class containing "modal", "popup", "overlay")
- Newsletter popups
- Generic banners

These elements are completely removed from the DOM before section extraction begins.

**How we truncate rawHtml and set truncated:**
Each section's rawHtml is limited to 500 characters to keep JSON responses manageable. The truncated boolean is set to true if the original HTML exceeded this limit, false otherwise. This approach balances providing context with keeping response sizes reasonable.