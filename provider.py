"""
provider.py — Unified LLM provider interface.
Supports Ollama, Groq, Claude, OpenAI, and any OpenAI-compatible endpoint.
Exposes one chat() function that returns (content, tool_calls).
"""

import json
import os
from config import load as load_config


class ProviderError(Exception):
    pass


# ──────────────────────────────────────────────────────────────────────────────
# OLLAMA PROVIDER
# ──────────────────────────────────────────────────────────────────────────────

def _chat_ollama(messages, tools, cfg):
    """Handler for Ollama local provider."""
    try:
        import ollama
    except ImportError:
        raise ProviderError("Install ollama: pip install ollama")

    client = ollama.Client(host=cfg.get("base_url", "http://localhost:11434"))
    kwargs = {
        "model": cfg["model"],
        "messages": messages,
        "options": {
            "temperature": cfg.get("temperature", 0.3),
            "num_predict": cfg.get("max_tokens", 1024),
        },
    }
    if tools:
        kwargs["tools"] = tools

    try:
        resp = client.chat(**kwargs)
    except Exception as e:
        raise ProviderError(f"Ollama error: {e}")

    msg = resp.get("message", {}) if isinstance(resp, dict) else resp.message
    
    # ── RESPONSE NORMALIZATION ────────────────────────────────────────────────
    content = ""
    tool_calls = []
    if isinstance(msg, dict):
        content = msg.get("content", "") or ""
        tool_calls = msg.get("tool_calls", []) or []
    else:
        content = getattr(msg, "content", "") or ""
        tool_calls = getattr(msg, "tool_calls", []) or []

    return content, _normalize_tool_calls(tool_calls)


def list_ollama_models(base_url: str = None) -> list[str]:
    """Fetches available models from the Ollama instance."""
    try:
        import ollama
        client = ollama.Client(host=base_url or "http://localhost:11434")
        resp = client.list()
        models = resp.get("models", []) if isinstance(resp, dict) else getattr(resp, "models", [])
        return [m["name"] if isinstance(m, dict) else m.model for m in models]
    except Exception:
        return []


# ──────────────────────────────────────────────────────────────────────────────
# ANTHROPIC (CLAUDE) PROVIDER
# ──────────────────────────────────────────────────────────────────────────────

def _chat_claude(messages, tools, cfg):
    """Handler for Anthropic Claude provider."""
    try:
        import anthropic
    except ImportError:
        raise ProviderError("Install anthropic: pip install anthropic")

    api_key = cfg.get("api_key") or os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise ProviderError("No Anthropic API key. Set in config or ANTHROPIC_API_KEY env var.")

    # ── MESSAGE PRE-PROCESSING ───────────────────────────────────────────────
    system_text = ""
    chat_msgs = []
    for m in messages:
        if m["role"] == "system":
            system_text += m["content"] + "\n"
        else:
            chat_msgs.append({"role": m["role"], "content": m["content"]})

    # ── TOOL DEFINITION CONVERSION ────────────────────────────────────────────
    claude_tools = []
    for t in tools:
        fn = t.get("function", t)
        claude_tools.append({
            "name": fn["name"],
            "description": fn.get("description", ""),
            "input_schema": fn.get("parameters", {"type": "object", "properties": {}}),
        })

    try:
        client = anthropic.Anthropic(api_key=api_key)
        kwargs = {
            "model": cfg.get("model", "claude-3-5-haiku-latest"),
            "max_tokens": cfg.get("max_tokens", 1024),
            "temperature": cfg.get("temperature", 0.3),
            "messages": chat_msgs,
        }
        if system_text.strip():
            kwargs["system"] = system_text.strip()
        if claude_tools:
            kwargs["tools"] = claude_tools
        resp = client.messages.create(**kwargs)
    except Exception as e:
        raise ProviderError(f"Claude error: {e}")

    content = ""
    tool_calls = []
    for block in resp.content:
        if block.type == "text":
            content += block.text
        elif block.type == "tool_use":
            tool_calls.append({
                "function": {"name": block.name, "arguments": block.input}
            })

    return content, tool_calls


# ──────────────────────────────────────────────────────────────────────────────
# OPENAI COMPATIBLE PROVIDERS
# ──────────────────────────────────────────────────────────────────────────────

def _chat_openai_compat(messages, tools, cfg):
    """Universal handler for OpenAI, Groq, and DeepSeek endpoints."""
    try:
        from openai import OpenAI
    except ImportError:
        raise ProviderError("Install openai: pip install openai")

    api_key = cfg.get("api_key") or os.environ.get("OPENAI_API_KEY", "not-needed")
    base_url = cfg.get("base_url", "")

    # ── PROVIDER-SPECIFIC DEFAULTS ────────────────────────────────────────────
    provider = cfg.get("provider", "openai")
    if provider == "groq":
        base_url = "https://api.groq.com/openai/v1"
        api_key = cfg.get("api_key") or os.environ.get("GROQ_API_KEY", "")
    elif provider == "openai" and not base_url:
        base_url = "https://api.openai.com/v1"

    if not api_key:
        raise ProviderError(f"No API key for {provider}. Set in config or env var.")

    client = OpenAI(api_key=api_key, base_url=base_url if base_url else None)

    kwargs = {
        "model": cfg["model"],
        "messages": messages,
        "temperature": cfg.get("temperature", 0.3),
        "max_tokens": cfg.get("max_tokens", 1024),
    }
    if tools:
        kwargs["tools"] = tools

    try:
        resp = client.chat.completions.create(**kwargs)
    except Exception as e:
        raise ProviderError(f"{provider} API error: {e}")

    msg = resp.choices[0].message
    content = msg.content or ""
    raw_calls = msg.tool_calls or []

    # ── TOOL CALL EXTRACTION ──────────────────────────────────────────────────
    tool_calls = []
    for tc in raw_calls:
        args = tc.function.arguments
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                args = {}
        tool_calls.append({"function": {"name": tc.function.name, "arguments": args}})

    return content, tool_calls


# ──────────────────────────────────────────────────────────────────────────────
# AZURE OPENAI PROVIDER
# ──────────────────────────────────────────────────────────────────────────────

def _chat_azure(messages, tools, cfg):
    """Handler for Azure OpenAI Service."""
    try:
        from openai import AzureOpenAI
    except ImportError:
        raise ProviderError("Install openai: pip install openai")

    api_key = cfg.get("api_key")
    if not api_key:
        raise ProviderError("No Azure API key. Set in config.")

    client = AzureOpenAI(
        api_key=api_key,
        api_version=cfg.get("azure_api_version", "2024-02-15-preview"),
        azure_endpoint=cfg.get("base_url")
    )

    kwargs = {
        "model": cfg["model"],
        "messages": messages,
        "temperature": cfg.get("temperature", 0.3),
        "max_tokens": cfg.get("max_tokens", 1024),
    }
    if tools:
        kwargs["tools"] = tools

    try:
        resp = client.chat.completions.create(**kwargs)
    except Exception as e:
        raise ProviderError(f"Azure API error: {e}")

    msg = resp.choices[0].message
    content = msg.content or ""
    raw_calls = msg.tool_calls or []

    tool_calls = []
    for tc in raw_calls:
        args = tc.function.arguments
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                args = {}
        tool_calls.append({"function": {"name": tc.function.name, "arguments": args}})

    return content, tool_calls


# ──────────────────────────────────────────────────────────────────────────────
# UTILITIES
# ──────────────────────────────────────────────────────────────────────────────

def _normalize_tool_calls(raw_calls) -> list[dict]:
    """Normalize tool calls from any provider into a consistent internal format."""
    result = []
    for tc in raw_calls:
        if isinstance(tc, dict):
            fn = tc.get("function", {})
            args = fn.get("arguments", {})
        else:
            # Model-specific object handling (e.g. Ollama objects)
            fn_obj = getattr(tc, "function", None)
            if fn_obj is None:
                continue
            fn = {"name": getattr(fn_obj, "name", ""), "arguments": getattr(fn_obj, "arguments", {})}
            args = fn["arguments"]

        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                args = {}

        result.append({"function": {"name": fn.get("name", ""), "arguments": args}})
    return result


# ──────────────────────────────────────────────────────────────────────────────
# PUBLIC CHAT INTERFACE
# ──────────────────────────────────────────────────────────────────────────────

PROVIDERS = {
    "ollama": _chat_ollama,
    "claude": _chat_claude,
    "openai": _chat_openai_compat,
    "groq": _chat_openai_compat,
    "custom": _chat_openai_compat,
    "azure": _chat_azure,
}


def chat(messages: list[dict], tools: list[dict] | None = None, cfg: dict | None = None):
    """Dispatches a chat request to the active provider based on configuration."""
    if cfg is None:
        cfg = load_config()

    provider_name = cfg.get("provider", "ollama")
    handler = PROVIDERS.get(provider_name)
    if not handler:
        raise ProviderError(f"Unknown provider '{provider_name}'. Options: {', '.join(PROVIDERS)}")

    return handler(messages, tools or [], cfg)
