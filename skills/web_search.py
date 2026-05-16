"""
web_search.py — DuckDuckGo web search skill. No API key needed.
"""

TOOL = {
    "name": "web_search",
    "description": "Search the web using DuckDuckGo. Returns top results with titles, URLs, and snippets.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of results (default 5)",
            },
        },
        "required": ["query"],
    },
}


def run(query: str, max_results: int = 5, **kwargs) -> str:
    try:
        from duckduckgo_search import DDGS
    except ImportError:
        return "Error: duckduckgo-search not installed. Run: pip install duckduckgo-search"

    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
    except Exception as e:
        return f"Search error: {e}"

    if not results:
        return f"No results found for: {query}"

    lines = []
    for i, r in enumerate(results, 1):
        title = r.get("title", "No title")
        url = r.get("href", "")
        body = r.get("body", "")
        lines.append(f"{i}. **{title}**\n   {url}\n   {body}")

    return "\n\n".join(lines)
