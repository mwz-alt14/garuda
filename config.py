"""
config.py — Garuda configuration management and setup wizard.
"""

import json
import getpass
from pathlib import Path

# We import rich here since config handles the setup wizard UI
try:
    from rich.console import Console
    from rich.prompt import Prompt, Confirm
    from rich.panel import Panel
    from rich import box
    console = Console()
except ImportError:
    # Fallback if rich isn't installed yet, though it should be
    console = None

CONFIG_DIR = Path(__file__).parent
CONFIG_PATH = CONFIG_DIR / "config.json"

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURATION SETTINGS
# ──────────────────────────────────────────────────────────────────────────────

DEFAULTS = {
    "provider": "ollama",
    "model": "granite4.1:3b",
    "base_url": "http://localhost:11434",
    "api_key": "",
    "timeout": 300,
    "temperature": 0.3,
    "max_tokens": 1024,
    "max_history_turns": 10,
    "efficiency_mode": True,
    "skill_registry_url": "https://raw.githubusercontent.com/garuda-agent/skills/main/registry.json"
}


# ──────────────────────────────────────────────────────────────────────────────
# CORE CONFIGURATION LOGIC
# ──────────────────────────────────────────────────────────────────────────────

def load() -> dict:
    """Load config. Runs setup wizard if file doesn't exist."""
    if not CONFIG_PATH.exists():
        if console:
            return run_setup_wizard()
        else:
            save(DEFAULTS)
            return dict(DEFAULTS)

    try:
        with open(CONFIG_PATH, "r") as f:
            user_cfg = json.load(f)
        return {**DEFAULTS, **user_cfg}
    except (json.JSONDecodeError, IOError):
        print("[config] Error reading config.json, using defaults.")
        return dict(DEFAULTS)


def save(cfg: dict) -> None:
    """Write config dict to disk."""
    try:
        with open(CONFIG_PATH, "w") as f:
            json.dump(cfg, f, indent=2)
    except IOError as e:
        if console:
            console.print(f"[red]Error saving config: {e}[/red]")
        else:
            print(f"Error saving config: {e}")


def get(key: str, fallback=None):
    return load().get(key, fallback)


def set_value(key: str, value) -> dict:
    cfg = load()
    
    # Type cast values based on defaults
    if isinstance(DEFAULTS.get(key), bool) and isinstance(value, str):
        value = value.lower() in ("true", "1", "yes", "y")
    elif isinstance(DEFAULTS.get(key), int):
        try: value = int(value)
        except ValueError: pass
    elif isinstance(DEFAULTS.get(key), float):
        try: value = float(value)
        except ValueError: pass
    
    cfg[key] = value
    save(cfg)
    return cfg

# ──────────────────────────────────────────────────────────────────────────────
# MODEL DISCOVERY UTILITIES
# ──────────────────────────────────────────────────────────────────────────────

def _fetch_ollama_models(base_url: str) -> list[str]:
    import urllib.request
    try:
        req = urllib.request.Request(f"{base_url.rstrip('/')}/api/tags")
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
        return [m["name"] for m in data.get("models", [])]
    except Exception:
        return []


def _fetch_openai_models(base_url: str, api_key: str) -> list[str]:
    import urllib.request
    try:
        url = f"{base_url.rstrip('/')}/models"
        headers = {}
        if api_key:
            headers['Authorization'] = f'Bearer {api_key}'
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=8) as response:
            data = json.loads(response.read().decode())
        
        models = [m["id"] for m in data.get("data", []) if "id" in m]
        # Keep list reasonable for massive providers
        if len(models) > 100:
            models = models[:100]
        return sorted(models)
    except Exception:
        return []


def _prompt_model_selection(models: list[str], default: str) -> str:
    if not models:
        return Prompt.ask("Model name (or type custom name)", default=default)
    
    for i, m in enumerate(models, 1):
        console.print(f"  [#DAA520]{i}.[/] {m}")
    m_choice = Prompt.ask("Pick a model number or type the full name", default="1")
    try:
        idx = int(m_choice) - 1
        if 0 <= idx < len(models):
            return models[idx]
        return m_choice
    except ValueError:
        return m_choice


# ──────────────────────────────────────────────────────────────────────────────
# SETUP WIZARD
# ──────────────────────────────────────────────────────────────────────────────

def run_setup_wizard() -> dict:
    """First-time setup interactive wizard."""
    cfg = dict(DEFAULTS)
    
    # Custom Bali Batik-style box pattern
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

    banner = (
        "  [bright_red]██████   █████  ██████[/] [bright_red] ██    ██ ██████   █████ [/]\n"
        " [bright_red]██       ██   ██ ██   ██[/][bright_red] ██    ██ ██   ██ ██   ██[/]\n"
        " [bright_red]██   ███ ███████ ██████[/] [bright_red] ██    ██ ██   ██ ███████[/]\n"
        " [white]██    ██ ██   ██ ██   ██[/][white] ██    ██ ██   ██ ██   ██[/]\n"
        "  [white]██████  ██   ██ ██   ██[/][white]  ██████  ██████  ██   ██[/]\n"
        "\n  [dim]Welcome to Garuda. Let's get you set up.[/dim]"
    )
    console.print(Panel(banner, border_style="#DAA520", box=BATIK_BOX))
    
    # ── CATEGORY SELECTION ────────────────────────────────────────────────────
    console.print("\n[bold #DAA520]Step 1: Choose your AI Provider Category[/bold #DAA520]")
    console.print("  [#DAA520]1.[/] Local & Desktop (Ollama, LM Studio)")
    console.print("  [#DAA520]2.[/] Global Cloud (OpenAI, Anthropic, Gemini, Groq, xAI)")
    console.print("  [#DAA520]3.[/] Aggregators (OpenRouter, Hugging Face, Novita)")
    console.print("  [#DAA520]4.[/] Asia-Pacific (DeepSeek, Qwen, Kimi, MiniMax, StepFun)")
    console.print("  [#DAA520]5.[/] Custom / Enterprise (Azure, Custom Endpoint)")
    
    cat = Prompt.ask("Pick a category", choices=["1", "2", "3", "4", "5"], default="1")
    
    sub_menus = {
        "1": [
            ("Ollama", "ollama", "http://localhost:11434"),
            ("LM Studio", "custom", "http://localhost:1234/v1")
        ],
        "2": [
            ("OpenAI", "openai", ""),
            ("Anthropic / Claude", "claude", ""),
            ("Google Gemini", "custom", "https://generativelanguage.googleapis.com/v1beta/openai/"),
            ("Groq", "groq", "https://api.groq.com/openai/v1"),
            ("xAI (Grok)", "custom", "https://api.x.ai/v1")
        ],
        "3": [
            ("OpenRouter", "custom", "https://openrouter.ai/api/v1"),
            ("Hugging Face", "custom", "https://api-inference.huggingface.co/v1/"),
            ("Novita AI", "custom", "https://api.novita.ai/v3/openai")
        ],
        "4": [
            ("DeepSeek", "custom", "https://api.deepseek.com/v1"),
            ("Qwen (DashScope)", "custom", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
            ("Kimi / Moonshot", "custom", "https://api.moonshot.cn/v1"),
            ("MiniMax", "custom", "https://api.minimax.chat/v1"),
            ("StepFun", "custom", "https://api.stepfun.com/v1")
        ],
        "5": [
            ("Azure OpenAI", "azure", ""),
            ("Custom Endpoint", "custom", "")
        ]
    }
    
    options = sub_menus[cat]
    console.print(f"\n[bold #DAA520]Select Provider[/bold #DAA520]")
    for i, (name, _, _) in enumerate(options, 1):
        console.print(f"  [#DAA520]{i}.[/] {name}")
    
    choice_idx = int(Prompt.ask("Pick a number", choices=[str(i) for i in range(1, len(options)+1)], default="1")) - 1
    selected_name, provider_type, default_url = options[choice_idx]
    
    cfg["provider"] = provider_type
    cfg["provider_name"] = selected_name
    if default_url:
        cfg["base_url"] = default_url

    # ── PROVIDER CONFIGURATION ────────────────────────────────────────────────
    console.print(f"\n[bold #DAA520]Step 2: Configure {selected_name}[/bold #DAA520]")
    
    if cfg["provider"] == "ollama":
        cfg["base_url"] = Prompt.ask("Ollama base URL", default=cfg.get("base_url", DEFAULTS["base_url"]))
        console.print("[dim]Fetching available models...[/dim]")
        models = _fetch_ollama_models(cfg["base_url"])
        cfg["model"] = _prompt_model_selection(models, DEFAULTS["model"])
            
    elif cfg["provider"] == "groq":
        cfg["api_key"] = getpass.getpass("Groq API Key: ")
        console.print("[dim]Fetching available models...[/dim]")
        models = _fetch_openai_models("https://api.groq.com/openai/v1", cfg["api_key"])
        cfg["model"] = _prompt_model_selection(models, "llama-3.1-8b-instant")
        
    elif cfg["provider"] == "claude":
        cfg["api_key"] = getpass.getpass("Anthropic API Key: ")
        cfg["model"] = Prompt.ask("Model", default="claude-3-5-haiku-latest")
        
    elif cfg["provider"] == "openai":
        cfg["api_key"] = getpass.getpass("OpenAI API Key: ")
        console.print("[dim]Fetching available models...[/dim]")
        models = _fetch_openai_models("https://api.openai.com/v1", cfg["api_key"])
        cfg["model"] = _prompt_model_selection(models, "gpt-4o-mini")
        
    elif cfg["provider"] == "azure":
        cfg["base_url"] = Prompt.ask("Azure Endpoint (e.g. https://my-resource.openai.azure.com/)")
        cfg["api_key"] = getpass.getpass("Azure API Key: ")
        cfg["model"] = Prompt.ask("Deployment Name (Model)")
        cfg["azure_api_version"] = Prompt.ask("API Version", default="2024-02-15-preview")
        
    elif cfg["provider"] == "custom":
        if not cfg.get("base_url"):
            cfg["base_url"] = Prompt.ask("Base URL")
        cfg["api_key"] = getpass.getpass(f"{selected_name} API Key (leave empty for local): ")
        
        console.print("[dim]Fetching available models...[/dim]")
        models = _fetch_openai_models(cfg["base_url"], cfg["api_key"])
        
        default_m = "gemini-2.5-flash" if selected_name == "Google Gemini" else "deepseek-chat" if selected_name == "DeepSeek" else ""
        cfg["model"] = _prompt_model_selection(models, default_m)

    # ── OPTIMIZATION SETTINGS ─────────────────────────────────────────────────
    console.print("\n[bold #DAA520]Step 3: Optimization[/bold #DAA520]")
    cfg["efficiency_mode"] = Confirm.ask("Running on CPU / low RAM? Enable efficiency mode?", default=True)

    # ── SUMMARY & SAVE ────────────────────────────────────────────────────────
    console.print("\n[bold #DAA520]Summary[/bold #DAA520]")
    console.print(f"Provider: {cfg['provider']}")
    console.print(f"Model:    {cfg['model']}")
    console.print(f"Mode:     {'Efficiency' if cfg['efficiency_mode'] else 'Full'}")
    
    if Confirm.ask("\nSave and start Garuda?", default=True):
        save(cfg)
        console.print("[green]Garuda is ready. 🦅[/green]\n")
    else:
        console.print("[#DAA520]Setup aborted. Defaults will be used in memory.[/#DAA520]")
        
    return cfg
