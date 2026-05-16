"""
file_ops.py — File operation skills: read, write, append, replace, list, and delete files.
"""

from pathlib import Path
import shutil

# ──────────────────────────────────────────────────────────────────────────────
# TOOL DEFINITION
# ──────────────────────────────────────────────────────────────────────────────

TOOL = {
    "name": "file_ops",
    "description": "Performs file system operations like read, write, append, replace, delete, and list.",
    "parameters": {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "description": "The specific operation to perform.",
                "enum": ["read", "write", "append", "replace", "delete", "list"],
            },
            "path": {
                "type": "string",
                "description": "Target file or directory path.",
            },
            "content": {
                "type": "string",
                "description": "Data for 'write'/'append' or the replacement string for 'replace'.",
            },
            "old_content": {
                "type": "string",
                "description": "The specific text block to replace in a file.",
            }
        },
        "required": ["action", "path"],
    },
}


# ──────────────────────────────────────────────────────────────────────────────
# MAIN EXECUTION ROUTER
# ──────────────────────────────────────────────────────────────────────────────

def run(action: str, path: str = ".", content: str = "", old_content: str = "", **kwargs) -> str:
    """Dispatches the requested file operation to its internal handler."""
    playground = Path("playground").resolve()
    playground.mkdir(exist_ok=True)
    
    target = Path(path).expanduser()
    
    if not target.is_absolute():
        target = (playground / path).resolve()

    if action == "read":
        return _read(target)
    elif action == "write":
        return _write(target, content)
    elif action == "append":
        return _append(target, content)
    elif action == "replace":
        return _replace(target, old_content, content)
    elif action == "delete":
        return _delete(target)
    elif action == "list":
        return _list(target)
    else:
        return f"Unknown action '{action}'. Use: read, write, append, replace, delete, list"


# ──────────────────────────────────────────────────────────────────────────────
# INTERNAL HANDLERS
# ──────────────────────────────────────────────────────────────────────────────

def _read(path: Path) -> str:
    """Reads and returns file content, with character capping to protect context window."""
    if not path.exists():
        return f"File not found: {path}"
    if not path.is_file():
        return f"Not a file: {path}"
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        if len(text) > 8000:
            return text[:8000] + f"\n\n... (truncated, {len(text)} chars total)"
        return text
    except Exception as e:
        return f"Error reading file: {e}"


def _write(path: Path, content: str) -> str:
    """Creates or overwrites a file with the provided content."""
    if not content:
        return "Error: no content provided to write"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"✓ Written {len(content)} chars to {path}"
    except Exception as e:
        return f"Error writing file: {e}"


def _append(path: Path, content: str) -> str:
    """Adds content to the end of an existing file."""
    if not content:
        return "Error: no content provided to append"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(content)
        return f"✓ Appended {len(content)} chars to {path}"
    except Exception as e:
        return f"Error appending to file: {e}"


def _replace(path: Path, old: str, new: str) -> str:
    """Performs a search-and-replace operation within a single file."""
    if not path.exists() or not path.is_file():
        return f"Error: File not found {path}"
    if not old:
        return "Error: old_content is required for replace action"
    try:
        text = path.read_text(encoding="utf-8")
        if old not in text:
            return "Error: old_content not found in file"
        new_text = text.replace(old, new)
        path.write_text(new_text, encoding="utf-8")
        return f"✓ Replaced occurrences of text in {path}"
    except Exception as e:
        return f"Error replacing in file: {e}"


def _delete(path: Path) -> str:
    """Permanently removes a file or directory tree."""
    if not path.exists():
        return f"Error: Path not found {path}"
    try:
        if path.is_file() or path.is_symlink():
            path.unlink()
            return f"✓ Deleted file {path}"
        elif path.is_dir():
            shutil.rmtree(path)
            return f"✓ Deleted directory {path} and its contents"
    except Exception as e:
        return f"Error deleting {path}: {e}"


def _list(path: Path) -> str:
    """Lists the contents of a directory with file/folder icons and metadata."""
    if not path.exists():
        return f"Path not found: {path}"
    if not path.is_dir():
        return f"Not a directory: {path}"
    try:
        entries = sorted(path.iterdir())
        if not entries:
            return f"Directory is empty: {path}"

        lines = []
        for entry in entries[:50]:
            if entry.is_dir():
                lines.append(f"  📁 {entry.name}/")
            else:
                size = entry.stat().st_size
                lines.append(f"  📄 {entry.name} ({size} bytes)")

        header = f"Contents of {path} ({len(entries)} items):\n"
        if len(entries) > 50:
            lines.append(f"  ... and {len(entries) - 50} more")
        return header + "\n".join(lines)
    except Exception as e:
        return f"Error listing directory: {e}"
