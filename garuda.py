#!/usr/bin/env python3
"""
garuda.py — CLI entry point for Garuda agent framework.
Rich terminal UI with slash commands, Markdown rendering,
skill management, and interactive provider/model switching.
"""

import sys
import time
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import config
import memory
import agent
import skills
import skill_manager
from provider import list_ollama_models

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich import box

try:
    from prompt_toolkit import PromptSession
    from prompt_toolkit.completion import Completer, Completion
    from prompt_toolkit.formatted_text import HTML
    HAS_PROMPT_TOOLKIT = True
except ImportError:
    HAS_PROMPT_TOOLKIT = False

console = Console()

# Custom Bali Batik-style box pattern (inspired by Kawung/Parang geometry)
BATIK_BOX = box.Box(
    "❖◈◈❖\n"
    "◈ ◈◈\n"
    "❖◈◈❖\n"
    "❖◈◈❖\n"
    "❖◈◈❖\n"
    "❖◈◈❖\n"
    "◈ ◈◈\n"
    "❖◈◈❖\n"
)

# ── Banner ───────────────────────────────────────────────────────

def show_banner(cfg: dict, loaded: list):
    # Indonesian flag theme: Merah Putih (Red top, White bottom)
    ascii_art = (
        "  [bright_red]██████   █████  ██████[/] [bright_red] ██    ██ ██████   █████ [/]\n"
        " [bright_red]██       ██   ██ ██   ██[/][bright_red] ██    ██ ██   ██ ██   ██[/]\n"
        " [bright_red]██   ███ ███████ ██████[/] [bright_red] ██    ██ ██   ██ ███████[/]\n"
        " [white]██    ██ ██   ██ ██   ██[/][white] ██    ██ ██   ██ ██   ██[/]\n"
        "  [white]██████  ██   ██ ██   ██[/][white]  ██████  ██████  ██   ██[/]"
    )

    mode_text = "[bold yellow]efficiency ⚡[/bold yellow]" if cfg.get("efficiency_mode") else "[bold blue]full 🧠[/bold blue]"
    
    info_block = (
        f"  [dim]model:[/dim]    [bold white]{cfg['model']}[/bold white]\n"
        f"  [dim]provider:[/dim] [bold cyan]{cfg.get('provider_name', cfg['provider'])}[/bold cyan]\n"
        f"  [dim]skills:[/dim]   [bold green]{len(loaded)} active[/bold green]\n"
        f"  [dim]mode:[/dim]     {mode_text}"
    )

    # Use a grid to align the ascii art and the info block seamlessly
    grid = Table.grid(expand=False, padding=(0, 4))
    grid.add_column()
    grid.add_column(justify="left", vertical="bottom")
    grid.add_row(ascii_art, info_block)

    # Wrap in a Batik-style panel with a golden/brown earthy hue
    console.print(Panel(grid, border_style="#B8860B", box=BATIK_BOX, padding=(1, 2)))
    console.print("  Type [bold]/help[/bold] for commands or just start chatting.\n", style="dim")


# ── Slash commands ───────────────────────────────────────────────

def cmd_help():
    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("Command", style="bold cyan", min_width=20)
    table.add_column("Description", style="dim")
    table.add_row("/help", "Show this help")
    table.add_row("/model", "List and switch models")
    table.add_row("/setup", "Run setup wizard (provider/API)")
    table.add_row("/skills", "List loaded skills")
    table.add_row("/install <name>", "Install skill from registry")
    table.add_row("/update <name>", "Update an installed skill")
    table.add_row("/remove <name>", "Remove an installed skill")
    table.add_row("/registry", "Browse available skills")
    table.add_row("/memory", "Show saved facts")
    table.add_row("/forget", "Clear conversation history")
    table.add_row("/config", "View or edit configuration")
    table.add_row("/verbose", "Toggle verbose output (tool calls/reasoning)")
    table.add_row("/exit", "Quit Garuda")
    console.print(table)


def cmd_model():
    cfg = config.load()
    if cfg["provider"] != "ollama":
        console.print(f"  Model switching is for Ollama. Current provider: [bold]{cfg['provider']}[/bold]", style="yellow")
        new_model = Prompt.ask("  Enter model name (or Enter to cancel)", default="")
        if new_model:
            config.set_value("model", new_model)
            console.print(f"  [green]✓ Switched to {new_model}[/green]")
        return

    console.print("  [dim]Fetching models from Ollama...[/dim]")
    models = list_ollama_models(cfg.get("base_url"))
    if not models:
        console.print("  [red]No models found. Is Ollama running?[/red]")
        return

    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
    table.add_column("#", style="bold", min_width=4)
    table.add_column("Model", style="cyan")
    for i, name in enumerate(models, 1):
        marker = " [green]◀[/green]" if name == cfg["model"] else ""
        table.add_row(str(i), f"{name}{marker}")
    console.print(table)

    choice = Prompt.ask("  Pick a number or type name (Enter to cancel)", default="")
    if not choice:
        return
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(models):
            config.set_value("model", models[idx])
            console.print(f"  [green]✓ Switched to {models[idx]}[/green]")
        else:
            console.print("  [red]Invalid choice.[/red]")
    except ValueError:
        if choice in models:
            config.set_value("model", choice)
            console.print(f"  [green]✓ Switched to {choice}[/green]")
        else:
            console.print("  [red]Model not found.[/red]")


def cmd_setup():
    """Re-run the provider setup portion of the wizard."""
    console.print("  [dim]Re-running provider setup...[/dim]\n")
    # Delete config to trigger wizard, but save non-provider keys
    old_cfg = config.load()
    config.CONFIG_PATH.unlink(missing_ok=True)
    new_cfg = config.run_setup_wizard()
    # Preserve non-provider settings from old config
    for key in ("max_history_turns", "skill_registry_url"):
        if key not in new_cfg or new_cfg[key] == config.DEFAULTS.get(key):
            new_cfg[key] = old_cfg.get(key, config.DEFAULTS.get(key))
    config.save(new_cfg)


def cmd_skills(loaded: list):
    if not loaded:
        console.print("  No skills loaded.", style="yellow")
        return
    table = Table(box=box.SIMPLE, padding=(0, 2))
    table.add_column("Skill", style="bold magenta", min_width=16)
    table.add_column("Type", style="dim", min_width=10)
    table.add_column("Description", style="dim")
    for s in loaded:
        kind = "built-in" if s.get("builtin") else "[cyan]installed[/cyan]"
        table.add_row(s["name"], kind, s["description"][:70])
    console.print(table)


def cmd_memory_show():
    facts = memory.load_facts()
    if not facts:
        console.print("  No saved facts yet.", style="dim")
        return
    table = Table(box=box.SIMPLE, padding=(0, 2))
    table.add_column("Key", style="bold cyan")
    table.add_column("Value")
    for k, v in facts.items():
        table.add_row(k, str(v)[:100])
    console.print(table)


def cmd_forget():
    if Confirm.ask("  Clear all conversation history?", default=False):
        memory.clear_history()
        console.print("  [green]✓ History cleared.[/green]")


def cmd_config():
    cfg = config.load()
    table = Table(box=box.SIMPLE, padding=(0, 2))
    table.add_column("Key", style="bold cyan", min_width=22)
    table.add_column("Value")
    for k, v in cfg.items():
        display = "••••••••" if k == "api_key" and v else str(v)
        table.add_row(k, display)
    console.print(table)

    key = Prompt.ask("\n  Edit a key (Enter to cancel)", default="")
    if not key or key not in cfg:
        if key and key not in cfg:
            console.print(f"  [red]Unknown key: {key}[/red]")
        return
    value = Prompt.ask(f"  New value for [bold]{key}[/bold]")
    config.set_value(key, value)
    console.print(f"  [green]✓ {key} updated[/green]")


# ── Autocomplete ──────────────────────────────────────────────────

class SlashCommandCompleter:
    # Dummy class for when prompt_toolkit isn't installed
    pass

if HAS_PROMPT_TOOLKIT:
    class SlashCommandCompleter(Completer):
        commands = {
            "/help": "Show all commands",
            "/setup": "Reconfigure provider/model",
            "/provider": "Reconfigure provider/model",
            "/model": "Quick model switch",
            "/skills": "Show active skills",
            "/verbose": "Toggle verbose output",
            "/install": "Install a skill",
            "/update": "Update a skill",
            "/remove": "Remove a skill",
            "/registry": "List available skills",
            "/memory": "Show stored memory",
            "/forget": "Clear memory",
            "/exit": "Quit Garuda",
            "/quit": "Quit Garuda"
        }
        
        def get_completions(self, document, complete_event):
            text = document.text_before_cursor
            if text.startswith("/") and " " not in text:
                for cmd, desc in self.commands.items():
                    if cmd.startswith(text):
                        yield Completion(
                            cmd,
                            start_position=-len(text),
                            display=cmd,
                            display_meta=desc
                        )

# ──────────────────────────────────────────────────────────────────────────────
# MAIN EXECUTION LOOP
# ──────────────────────────────────────────────────────────────────────────────

_last_interrupt = 0.0

def main():
    """Application entry point: initializes config, skills, and starts the loop."""
    global _last_interrupt

    cfg = config.load()
    skills.discover()
    loaded = skills.list_skills()
    show_banner(cfg, loaded)

    # ── INPUT SESSION SETUP ──────────────────────────────────────────────────
    if HAS_PROMPT_TOOLKIT:
        session = PromptSession(completer=SlashCommandCompleter())
    else:
        session = None

    while True:
        try:
            if session:
                user_input = session.prompt(HTML("<ansiyellow><b>you › </b></ansiyellow>")).strip()
            else:
                user_input = console.input("[bold bright_yellow]you › [/]").strip()
            _last_interrupt = 0.0
        except KeyboardInterrupt:
            now = time.time()
            if now - _last_interrupt < 2.0:
                console.print("\n  Goodbye! 🦅", style="bright_yellow")
                break
            _last_interrupt = now
            console.print("\n  [dim]Press Ctrl+C again to exit[/dim]")
            continue
        except EOFError:
            console.print("\n  Goodbye! 🦅", style="bright_yellow")
            break

        if not user_input:
            continue

        # ── SLASH COMMAND PARSING ─────────────────────────────────────────────
        parts = user_input.split(maxsplit=1)
        cmd = parts[0].lower() if user_input.startswith("/") else ""
        arg = parts[1].strip() if len(parts) > 1 else ""

        if cmd in ("/exit", "/quit"):
            console.print("  Goodbye! 🦅", style="bright_yellow")
            break
        elif cmd in ("/help", "/"):
            cmd_help(); continue
        elif cmd == "/model":
            cmd_model()
            cfg = config.load(); continue
        elif cmd in ("/setup", "/provider"):
            cmd_setup()
            cfg = config.load(); continue
        elif cmd == "/skills":
            cmd_skills(loaded); continue
        elif cmd == "/install":
            if not arg:
                console.print("  Usage: /install <skillname>", style="yellow")
            else:
                skill_manager.install_skill(arg)
                skills.discover(); loaded = skills.list_skills()
            continue
        elif cmd == "/update":
            if not arg:
                console.print("  Usage: /update <skillname>", style="yellow")
            else:
                skill_manager.update_skill(arg)
                skills.discover(); loaded = skills.list_skills()
            continue
        elif cmd == "/remove":
            if not arg:
                console.print("  Usage: /remove <skillname>", style="yellow")
            else:
                skill_manager.remove_skill(arg)
                skills.discover(); loaded = skills.list_skills()
            continue
        elif cmd == "/registry":
            skill_manager.list_registry(); continue
        elif cmd == "/memory":
            cmd_memory_show(); continue
        elif cmd == "/forget":
            cmd_forget(); continue
        elif cmd == "/config":
            cmd_config()
            cfg = config.load(); continue
        elif cmd == "/verbose":
            cfg["verbose"] = not cfg.get("verbose", False)
            config.set_value("verbose", cfg["verbose"])
            console.print(f"  [bold green]Verbose mode:[/bold green] {'ON' if cfg['verbose'] else 'OFF'}")
            continue
        elif cmd.startswith("/"):
            console.print(f"  Unknown command: {cmd}. Type /help", style="red")
            continue

        # ── AGENT REASONING ───────────────────────────────────────────────────
        console.print()
        start = time.time()

        try:
            with console.status("  [bold red]Garuda[/bold red] [bold white]is thinking...[/bold white]", spinner="bouncingBar", spinner_style="bold red"):
                response, execution_log = agent.run_agent(user_input, cfg)
        except KeyboardInterrupt:
            console.print("\n  [yellow]Cancelled.[/yellow]")
            continue

        elapsed = time.time() - start

        # ── VERBOSE LOGGING (TOOL CALLS) ──────────────────────────────────────
        if execution_log and cfg.get("verbose", False):
            for name, args_summary, duration in execution_log:
                clean_args = args_summary.replace("\n", " ")
                if len(clean_args) > 50:
                    clean_args = clean_args[:47] + "..."
                
                line = f"  [cyan]{name:<15}[/cyan] [white]{clean_args:<50}[/white] [dim]{duration:>5.1f}s[/dim]"
                console.print(line)
            console.print()

        # ── RESPONSE RENDERING ────────────────────────────────────────────────
        if response:
            # Detect and handle thinking process (COT) blocks
            think_match = re.search(r"<think>(.*?)</think>", response, re.DOTALL | re.IGNORECASE)
            if think_match:
                think_content = think_match.group(1).strip()
                answer_content = re.sub(r"<think>.*?</think>", "", response, flags=re.DOTALL | re.IGNORECASE).strip()
                
                if think_content and cfg.get("verbose", False):
                    console.print(Panel(
                        Markdown(think_content),
                        border_style="#B8860B",
                        box=BATIK_BOX,
                        padding=(1, 2),
                        title="[bold bright_red]garuda[/bold bright_red] [dim](thinking)[/dim]",
                        title_align="left",
                    ))
            else:
                answer_content = response.strip()

            if answer_content:
                console.print(Panel(
                    Markdown(answer_content),
                    border_style="#B8860B",
                    box=BATIK_BOX,
                    padding=(1, 2),
                    title=f"[bold bright_red]garuda[/bold bright_red] [dim]({elapsed:.1f}s)[/dim]",
                    title_align="left",
                ))
        else:
            console.print("  [dim](no response)[/dim]")

        console.print()


if __name__ == "__main__":
    main()
