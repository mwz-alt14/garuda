"""
skills/__init__.py — Auto-discovery for skill modules.
Scans this folder for .py files, imports each one,
registers TOOL + run() automatically. Zero manual registration.
"""

import importlib
import pkgutil
from pathlib import Path

_registry: dict = {}

# Built-in skill filenames (shipped with Garuda)
BUILTIN_SKILLS = {"web_search", "file_ops", "run_command", "datetime_tool"}


# ──────────────────────────────────────────────────────────────────────────────
# CORE DISCOVERY LOGIC
# ──────────────────────────────────────────────────────────────────────────────

def discover() -> dict:
    """Scan skills/ folder and register valid skill modules."""
    _registry.clear()
    package_dir = Path(__file__).parent

    for finder, module_name, is_pkg in pkgutil.iter_modules([str(package_dir)]):
        if is_pkg or module_name.startswith("_"):
            continue

        try:
            mod = importlib.import_module(f"skills.{module_name}")
            importlib.reload(mod)
        except Exception as e:
            # Silently skip modules that fail to load to keep the UI clean
            continue

        tool = getattr(mod, "TOOL", None)
        run_fn = getattr(mod, "run", None)

        if tool is None or run_fn is None:
            continue
        if not isinstance(tool, dict) or "name" not in tool:
            continue

        name = tool["name"]
        _registry[name] = {
            "tool": tool,
            "run": run_fn,
            "builtin": module_name in BUILTIN_SKILLS,
            "module": module_name,
        }

        # ── EXTRA TOOL DISCOVERY ──────────────────────────────────────────────
        # Support modules that export multiple tools via the EXTRA_TOOLS list
        extra = getattr(mod, "EXTRA_TOOLS", None)
        if extra and isinstance(extra, list):
            for entry in extra:
                et = entry.get("tool", {})
                er = entry.get("run")
                if et.get("name") and er:
                    _registry[et["name"]] = {
                        "tool": et,
                        "run": er,
                        "builtin": False,
                        "module": module_name,
                    }

    return _registry


# ──────────────────────────────────────────────────────────────────────────────
# ACCESSORS
# ──────────────────────────────────────────────────────────────────────────────

def get_registry() -> dict:
    """Returns the internal registry of loaded skills."""
    return _registry


def get_tool_definitions() -> list[dict]:
    """Return tool definitions formatted for OpenAI-compatible function calling."""
    defs = []
    for entry in _registry.values():
        t = entry["tool"]
        defs.append({
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t.get("description", ""),
                "parameters": t.get("parameters", {"type": "object", "properties": {}}),
            },
        })
    return defs


# ──────────────────────────────────────────────────────────────────────────────
# EXECUTION ENGINE
# ──────────────────────────────────────────────────────────────────────────────

def execute(tool_name: str, arguments: dict) -> str:
    """Run a specific skill by its name and return the output as a string."""
    entry = _registry.get(tool_name)
    if not entry:
        return f"Error: unknown tool '{tool_name}'"
    try:
        result = entry["run"](**arguments)
        return str(result) if result is not None else "(no output)"
    except Exception as e:
        return f"Error running '{tool_name}': {e}"


def list_skills() -> list[dict]:
    """Return a summary list of all active skills for display purposes."""
    return [
        {
            "name": e["tool"]["name"],
            "description": e["tool"].get("description", ""),
            "builtin": e["builtin"],
        }
        for e in _registry.values()
    ]
