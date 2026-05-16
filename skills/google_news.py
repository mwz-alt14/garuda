"""
google_news.py — Fetch latest news headlines via Google News RSS.
"""
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

TOOL = {
    "name": "google_news",
    "description": "Get the latest news headlines. You can search for a specific topic (e.g. 'Artificial Intelligence') or leave empty for top global news.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Optional search query or topic to find news about.",
            }
        }
    },
}

def run(query: str = "", **kwargs) -> str:
    if query:
        encoded = urllib.parse.quote(query)
        url = f"https://news.google.com/rss/search?q={encoded}&hl=en-US&gl=US&ceid=US:en"
        header = f"Latest news for '{query}':"
    else:
        url = "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en"
        header = "Top Global News Headlines:"
        
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'GarudaAgent/1.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            xml_data = response.read()
            
        root = ET.fromstring(xml_data)
        items = root.findall('.//item')
        
        if not items:
            return f"No news found for '{query}'."
            
        results = []
        # Get top 10 articles
        for item in items[:10]:
            title = item.findtext('title')
            link = item.findtext('link')
            pub_date = item.findtext('pubDate')
            
            # Google news titles often end with ' - Source Name'. We can keep it.
            if title and link:
                results.append(f"- {title}\n  Published: {pub_date}\n  Link: {link}")
                
        return f"{header}\n\n" + "\n\n".join(results)
        
    except Exception as e:
        return f"Error fetching Google News: {e}"
