"""
learning.py — Self-learning skill for Garuda.
Allows the agent to permanently memorize facts, lessons learned,
and even create new skills dynamically.
"""

import importlib
from pathlib import Path

import memory
import skills

SKILLS_DIR = Path(__file__).parent

# ──────────────────────────────────────────────────────────────────────────────
# TOOL DEFINITIONS
# ──────────────────────────────────────────────────────────────────────────────

TOOLS = [
    {
        "name": "memorize_fact",
        "description": (
            "Permanently save a fact or lesson learned to long-term memory. "
            "Use this when you discover something important about the user, "
            "their project, or learn from a mistake. The fact persists across sessions."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "A short, descriptive key (e.g. 'user_name', 'project_lang', 'lesson_file_paths')"
                },
                "value": {
                    "type": "string",
                    "description": "The fact or lesson to remember"
                }
            },
            "required": ["key", "value"]
        }
    },
    {
        "name": "create_skill",
        "description": (
            "Create a brand new tool/skill by writing a Python file to the skills directory. "
            "Use this when you discover you need a capability that doesn't exist yet. "
            "The skill will be auto-loaded and available immediately. "
            "The file MUST define a TOOL dict and a run() function."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "Filename for the skill (e.g. 'weather.py'). Must end with .py"
                },
                "code": {
                    "type": "string",
                    "description": "Complete Python source code for the skill. Must define TOOL (dict) and run(**kwargs) function."
                },
                "description": {
                    "type": "string",
                    "description": "Brief description of what this skill does"
                }
            },
            "required": ["filename", "code", "description"]
        }
    }
]

# ── Primary Discovery Object ──────────────────────────────────────────────────
TOOL = TOOLS[0]


# ──────────────────────────────────────────────────────────────────────────────
# PRIMARY TOOL HANDLER: memorize_fact
# ──────────────────────────────────────────────────────────────────────────────

def run(key: str = "", value: str = "", **kwargs) -> str:
    """Saves a key-value pair to persistent memory."""
    if not key or not value:
        return "Error: both 'key' and 'value' are required."
    memory.set_fact(key, value)
    return f"✓ Memorized: {key} = {value}"


# ──────────────────────────────────────────────────────────────────────────────
# SECONDARY TOOL HANDLER: create_skill
# ──────────────────────────────────────────────────────────────────────────────

def run_create_skill(filename: str = "", code: str = "", description: str = "", **kwargs) -> str:
    """Writes a new Python skill file and triggers a registry reload."""
    if not filename or not code:
        return "Error: 'filename' and 'code' are required."

    if not filename.endswith(".py"):
        filename += ".py"

    # Security verification
    if filename.replace(".py", "") in skills.BUILTIN_SKILLS:
        return f"Error: cannot overwrite built-in skill '{filename}'"

    if "TOOL" not in code or "def run(" not in code:
        return "Error: skill code must define a TOOL dict and a run() function."

    target = SKILLS_DIR / filename
    try:
        target.write_text(code, encoding="utf-8")
    except IOError as e:
        return f"Error writing skill file: {e}"

    # Auto-load the new skill into the active session
    try:
        skills.discover()
        return f"✓ Skill '{filename}' created and loaded. {description}"
    except Exception as e:
        return f"Skill file written but failed to reload: {e}"


# ──────────────────────────────────────────────────────────────────────────────
# MULTI-TOOL REGISTRATION
# ──────────────────────────────────────────────────────────────────────────────

EXTRA_TOOLS = [
    {
        "tool": TOOLS[1],
        "run": run_create_skill,
    }
]
