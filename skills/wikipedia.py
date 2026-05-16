"""
wikipedia_skill.py — A skill to search Wikipedia and extract article summaries.
"""

import urllib.request
import urllib.parse
import json

TOOL = {
    "name": "wikipedia",
    "description": "Search Wikipedia for a topic to learn about it. Use this if you don't know the answer to a question.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The topic to search for on Wikipedia",
            }
        },
        "required": ["query"],
    },
}

def run(query: str, **kwargs) -> str:
    # 1. Search for the best matching article title
    search_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&utf8=&format=json"
    req = urllib.request.Request(search_url, headers={'User-Agent': 'GarudaAgent/1.0'})
    
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            search_results = data.get("query", {}).get("search", [])
            
        if not search_results:
            return f"No Wikipedia articles found for '{query}'."
            
        # Get the title of the top result
        best_title = search_results[0]["title"]
        
        # 2. Fetch the plain text extract for that specific title
        extract_url = f"https://en.wikipedia.org/w/api.php?format=json&action=query&prop=extracts&exintro&explaintext&redirects=1&titles={urllib.parse.quote(best_title)}"
        req2 = urllib.request.Request(extract_url, headers={'User-Agent': 'GarudaAgent/1.0'})
        
        with urllib.request.urlopen(req2, timeout=10) as response2:
            data2 = json.loads(response2.read().decode('utf-8'))
            pages = data2.get("query", {}).get("pages", {})
            
            # The pages dictionary is keyed by page ID, so we get the first value
            for page_id, page_data in pages.items():
                extract = page_data.get("extract", "").strip()
                if extract:
                    return f"Wikipedia Summary for '{best_title}':\n\n{extract}"
                    
        return f"Found article '{best_title}' but couldn't get the summary."
        
    except urllib.error.URLError as e:
        return f"Failed to connect to Wikipedia: {e.reason}"
    except Exception as e:
        return f"Wikipedia search failed: {str(e)}"
