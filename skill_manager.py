"""
skill_manager.py — Install, update, and remove skills from a remote registry.
Fetches registry.json, downloads .py files into skills/, validates them.
"""

import json
import importlib
import urllib.request
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich import box

import config
import skills

console = Console()
SKILLS_DIR = Path(__file__).parent / "skills"


# ──────────────────────────────────────────────────────────────────────────────
# REGISTRY UTILITIES
# ──────────────────────────────────────────────────────────────────────────────

def _fetch_registry() -> list[dict]:
    """Retrieves the global skill registry from the configured URL."""
    cfg = config.load()
    url = cfg.get("skill_registry_url", "")
    if not url:
        console.print("  [red]No skill_registry_url configured.[/red]")
        return []

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Garuda-Agent/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
        return data.get("skills", [])
    except urllib.error.URLError as e:
        console.print(f"  [red]Network error fetching registry: {e.reason}[/red]")
        return []
    except json.JSONDecodeError:
        console.print("  [red]Invalid registry format (not valid JSON).[/red]")
        return []
    except Exception as e:
        console.print(f"  [red]Error fetching registry: {e}[/red]")
        return []


def _download_skill(url: str) -> str | None:
    """Downloads the source code of a specific skill module."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Garuda-Agent/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode()
    except Exception as e:
        console.print(f"  [red]Download failed: {e}[/red]")
        return None


def _validate_skill_source(source: str, name: str) -> bool:
    """Ensures the downloaded module contains necessary exports (TOOL and run)."""
    if "TOOL" not in source:
        console.print(f"  [red]'{name}' is missing TOOL definition.[/red]")
        return False
    if "def run(" not in source:
        console.print(f"  [red]'{name}' is missing run() function.[/red]")
        return False
    return True


def _find_in_registry(registry: list[dict], name: str) -> dict | None:
    """Helper to locate a skill metadata entry by its unique name."""
    for entry in registry:
        if entry.get("name") == name:
            return entry
    return None


# ──────────────────────────────────────────────────────────────────────────────
# PUBLIC INTERFACE
# ──────────────────────────────────────────────────────────────────────────────

def install_skill(name: str) -> None:
    """Installs a new skill from the remote registry into the local skills/ directory."""
    console.print(f"  [dim]Fetching skill registry...[/dim]")
    registry = _fetch_registry()
    if not registry:
        console.print("  [yellow]Registry is empty or unreachable.[/yellow]")
        return

    entry = _find_in_registry(registry, name)
    if not entry:
        console.print(f"  [red]Skill '{name}' not found in registry.[/red]")
        available = [s["name"] for s in registry]
        if available:
            console.print(f"  Available: {', '.join(available)}")
        return

    # Check for existing installation to prevent accidental overwrites
    target = SKILLS_DIR / f"{name}.py"
    if target.exists():
        console.print(f"  [yellow]'{name}' is already installed. Use /update to update it.[/yellow]")
        return

    url = entry.get("url", "")
    if not url:
        console.print(f"  [red]No download URL for '{name}'.[/red]")
        return

    console.print(f"  [dim]Downloading {name} v{entry.get('version', '?')}...[/dim]")
    source = _download_skill(url)
    if source is None:
        return

    if not _validate_skill_source(source, name):
        return

    try:
        target.write_text(source, encoding="utf-8")
    except IOError as e:
        console.print(f"  [red]Error writing skill file: {e}[/red]")
        return

    # Trigger a hot-reload of the skills registry
    skills.discover()

    desc = entry.get("description", "")
    console.print(f"  [green]✓ Installed '{name}'[/green] — {desc}")
    console.print(f"  [dim]by {entry.get('author', 'unknown')} · v{entry.get('version', '?')}[/dim]")


def update_skill(name: str) -> None:
    """Updates an existing skill by pulling the latest version from the registry."""
    target = SKILLS_DIR / f"{name}.py"
    if not target.exists():
        console.print(f"  [red]'{name}' is not installed. Use /install first.[/red]")
        return

    # Built-in skills are immutable and cannot be updated via registry
    if name in skills.BUILTIN_SKILLS:
        console.print(f"  [yellow]'{name}' is a built-in skill and cannot be updated from registry.[/yellow]")
        return

    console.print(f"  [dim]Fetching skill registry...[/dim]")
    registry = _fetch_registry()
    if not registry:
        return

    entry = _find_in_registry(registry, name)
    if not entry:
        console.print(f"  [red]Skill '{name}' not found in registry.[/red]")
        return

    url = entry.get("url", "")
    if not url:
        console.print(f"  [red]No download URL for '{name}'.[/red]")
        return

    console.print(f"  [dim]Downloading {name} v{entry.get('version', '?')}...[/dim]")
    source = _download_skill(url)
    if source is None:
        return

    if not _validate_skill_source(source, name):
        return

    # Calculate line delta for user feedback
    old_lines = target.read_text().count("\n")
    new_lines = source.count("\n")
    diff = new_lines - old_lines
    diff_str = f"+{diff}" if diff > 0 else str(diff)

    try:
        target.write_text(source, encoding="utf-8")
    except IOError as e:
        console.print(f"  [red]Error writing skill file: {e}[/red]")
        return

    skills.discover()
    console.print(f"  [green]✓ Updated '{name}'[/green] to v{entry.get('version', '?')} ({diff_str} lines)")


def remove_skill(name: str) -> None:
    """Deletes a skill module and removes it from the active session."""
    if name in skills.BUILTIN_SKILLS:
        console.print(f"  [yellow]'{name}' is a built-in skill and cannot be removed.[/yellow]")
        return

    target = SKILLS_DIR / f"{name}.py"
    if not target.exists():
        console.print(f"  [red]Skill '{name}' not found.[/red]")
        return

    try:
        target.unlink()
    except IOError as e:
        console.print(f"  [red]Error removing skill: {e}[/red]")
        return

    skills.discover()
    console.print(f"  [green]✓ Removed '{name}'[/green]")


def list_registry() -> None:
    """Fetches and displays all community skills available for installation."""
    console.print("  [dim]Fetching skill registry...[/dim]")
    registry = _fetch_registry()
    if not registry:
        console.print("  [yellow]No skills found in registry.[/yellow]")
        return

    installed = {e["module"] for e in skills.get_registry().values()}

    table = Table(box=box.SIMPLE, padding=(0, 2))
    table.add_column("Skill", style="bold magenta")
    table.add_column("Version", style="dim")
    table.add_column("Status", style="")
    table.add_column("Description", style="dim")

    for s in registry:
        name = s.get("name", "?")
        version = s.get("version", "?")
        desc = s.get("description", "")[:60]
        status = "[green]installed[/green]" if name in installed else ""
        table.add_row(name, version, status, desc)

    console.print(table)
