"""
web_browser.py — A lightweight skill to fetch and read text from webpages.
No external dependencies required (uses built-in urllib and html.parser).
"""

import urllib.request
import re
from html.parser import HTMLParser

TOOL = {
    "name": "web_browser",
    "description": "Visit a webpage and extract its readable text content. Useful for reading articles, docs, or web data.",
    "parameters": {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "The URL of the webpage to visit (e.g., https://example.com)",
            }
        },
        "required": ["url"],
    },
}

class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text_chunks = []
        self.ignore = False
        self.ignore_tags = {'script', 'style', 'head', 'meta', 'noscript', 'link', 'svg', 'path'}

    def handle_starttag(self, tag, attrs):
        if tag in self.ignore_tags:
            self.ignore = True

    def handle_endtag(self, tag):
        if tag in self.ignore_tags:
            self.ignore = False
        # Add line breaks for block elements
        if tag in ['p', 'br', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'tr']:
            self.text_chunks.append('\n')

    def handle_data(self, data):
        if not self.ignore:
            cleaned = data.strip()
            if cleaned:
                self.text_chunks.append(cleaned + " ")


def run(url: str, **kwargs) -> str:
    if not url.startswith("http"):
        url = "https://" + url

    # Disguise as a standard browser to avoid basic bot blocks
    req = urllib.request.Request(
        url,
        headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 GarudaAgent/1.0'
        }
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            html = response.read().decode('utf-8', errors='ignore')

        extractor = _TextExtractor()
        extractor.feed(html)
        
        # Combine chunks and clean up excessive newlines/spaces
        raw_text = "".join(extractor.text_chunks)
        clean_text = re.sub(r'\n\s*\n', '\n\n', raw_text).strip()

        if not clean_text:
            return f"Page loaded successfully, but no readable text was found at {url}"

        # Cap length to avoid blowing up the LLM context window
        if len(clean_text) > 8000:
            clean_text = clean_text[:8000] + "\n\n... (Content truncated due to length limits)"

        return f"Content of {url}:\n\n{clean_text}"

    except urllib.error.HTTPError as e:
        return f"HTTP Error {e.code}: {e.reason} when trying to load {url}"
    except urllib.error.URLError as e:
        return f"URL Error: Failed to reach the server. {e.reason}"
    except Exception as e:
        return f"Error loading webpage: {str(e)}"
