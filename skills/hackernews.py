"""
hackernews.py — Fetch top stories from Hacker News.
"""
import urllib.request
import json

TOOL = {
    "name": "hackernews",
    "description": "Get the top tech and startup news stories from Hacker News.",
    "parameters": {
        "type": "object",
        "properties": {
            "count": {
                "type": "integer",
                "description": "Number of top stories to retrieve (default 10, max 20)",
            }
        }
    },
}

def run(count: int = 10, **kwargs) -> str:
    try:
        count = max(1, min(int(count), 20))
    except (ValueError, TypeError):
        count = 10
        
    try:
        # Get top story IDs
        req = urllib.request.Request("https://hacker-news.firebaseio.com/v0/topstories.json")
        with urllib.request.urlopen(req, timeout=10) as response:
            story_ids = json.loads(response.read().decode('utf-8'))
            
        if not story_ids:
            return "Failed to find any stories on Hacker News."
            
        results = []
        # Fetch details for the top N stories sequentially (usually fast enough)
        for sid in story_ids[:count]:
            url = f"https://hacker-news.firebaseio.com/v0/item/{sid}.json"
            sreq = urllib.request.Request(url)
            try:
                with urllib.request.urlopen(sreq, timeout=5) as sresp:
                    story = json.loads(sresp.read().decode('utf-8'))
                    
                    title = story.get('title', 'No title')
                    score = story.get('score', 0)
                    # Use the article url, or fallback to the HN comments page
                    link = story.get('url', f"https://news.ycombinator.com/item?id={sid}")
                    
                    results.append(f"- {title} (Score: {score})\n  Link: {link}")
            except Exception:
                continue # Skip if one story fails to load
                
        return "Top Hacker News Stories:\n\n" + "\n\n".join(results)
        
    except Exception as e:
        return f"Error fetching Hacker News: {e}"
