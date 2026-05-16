"""
memory.py — Manage conversation history and persistent facts.
Uses plain JSON files in the memory/ directory.
"""

import json
from pathlib import Path

MEMORY_DIR = Path(__file__).parent / "memory"
HISTORY_PATH = MEMORY_DIR / "history.json"
FACTS_PATH = MEMORY_DIR / "facts.json"

# ──────────────────────────────────────────────────────────────────────────────
# CORE PERSISTENCE LOGIC
# ──────────────────────────────────────────────────────────────────────────────

def _ensure_dir():
    """Internal helper to ensure the memory storage directory exists."""
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)


# ──────────────────────────────────────────────────────────────────────────────
# CONVERSATION HISTORY MANAGEMENT
# ──────────────────────────────────────────────────────────────────────────────

def load_history() -> list[dict]:
    """Retrieves the full conversation history from history.json."""
    if HISTORY_PATH.exists():
        try:
            with open(HISTORY_PATH, "r") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, IOError):
            pass
    return []


def save_history(history: list[dict]) -> None:
    """Serializes and saves the conversation history to disk."""
    _ensure_dir()
    try:
        with open(HISTORY_PATH, "w") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
    except IOError:
        pass


def append_turn(role: str, content: str, max_turns: int = 10) -> list[dict]:
    """Adds a new message to history, maintaining message limits."""
    history = load_history()
    history.append({"role": role, "content": content})
    
    # Preserve system messages while capping user/assistant turns
    sys_msgs = [m for m in history if m["role"] == "system"]
    conv_msgs = [m for m in history if m["role"] != "system"]
    
    if len(conv_msgs) > max_turns * 2:
        conv_msgs = conv_msgs[-(max_turns * 2):]
        
    trimmed = sys_msgs + conv_msgs
    save_history(trimmed)
    return trimmed


def clear_history() -> None:
    """Wipes the current conversation history."""
    save_history([])


def summarize_old_turns(history: list[dict], max_turns: int) -> list[dict]:
    """Condenses older turns into a single summary message to save tokens."""
    sys_msgs = [m for m in history if m["role"] == "system"]
    conv_msgs = [m for m in history if m["role"] != "system"]
    
    if len(conv_msgs) <= max_turns * 2:
        return history
        
    cutoff = len(conv_msgs) - (max_turns * 2)
    old_msgs = conv_msgs[:cutoff]
    recent_msgs = conv_msgs[cutoff:]
    
    summary_lines = []
    for msg in old_msgs:
        role = msg["role"]
        text = str(msg["content"])[:120]
        summary_lines.append(f"[{role}]: {text}")
        
    summary_content = "[Earlier conversation summary]\n" + "\n".join(summary_lines)
    summary_msg = {"role": "system", "content": summary_content}
    
    return sys_msgs + [summary_msg] + recent_msgs


# ──────────────────────────────────────────────────────────────────────────────
# LONG-TERM FACT STORAGE (KNOWLEDGE BASE)
# ──────────────────────────────────────────────────────────────────────────────

def load_facts() -> dict:
    """Loads all learned facts and project metadata from facts.json."""
    if FACTS_PATH.exists():
        try:
            with open(FACTS_PATH, "r") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def save_facts(facts: dict) -> None:
    """Serializes the knowledge base back to disk."""
    _ensure_dir()
    try:
        with open(FACTS_PATH, "w") as f:
            json.dump(facts, f, indent=2, ensure_ascii=False)
    except IOError:
        pass


def set_fact(key: str, value: str) -> None:
    """Stores a single fact (key-value pair) in the knowledge base."""
    facts = load_facts()
    facts[key] = value
    save_facts(facts)


def get_fact(key: str) -> str | None:
    """Retrieves a specific fact by its key."""
    return load_facts().get(key)


def get_facts() -> dict:
    """Returns the entire dictionary of learned facts."""
    return load_facts()


def delete_fact(key: str) -> bool:
    """Removes a specific fact from the knowledge base."""
    facts = load_facts()
    if key in facts:
        del facts[key]
        save_facts(facts)
        return True
    return False
