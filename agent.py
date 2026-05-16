"""
agent.py — Core agent loop with tool calling and fallback parsing.
Handles think→act→observe cycle. Includes a text-based fallback
parser for small models with weak instruction following.
"""

import json
import re
import time
from datetime import datetime

import config
import memory
import provider
import skills
from rich.console import Console

console = Console()
MAX_ITERATIONS = 10  # Higher limit to allow self-correction retries

# ──────────────────────────────────────────────────────────────────────────────
# SYSTEM PROMPTS
# ──────────────────────────────────────────────────────────────────────────────

SYSTEM_FULL = (
    "You are Garuda, a persistent and self-improving AI agent. Date: {date}.\n"
    "You have tools available. Use them when you need real information. "
    "If you don't know a fact, ALWAYS use tools to search for it.\n\n"
    "CRITICAL RULES:\n"
    "1. NEVER give up. If a tool call fails or returns an error, analyze why, "
    "adjust your approach, and retry with corrected parameters.\n"
    "2. When you solve a problem or learn something important, use the "
    "'memorize_fact' tool to save it permanently so you never forget.\n"
    "3. If you discover you need a capability that doesn't exist, use the "
    "'create_skill' tool to build it.\n"
    "4. Think step by step. Be concise. Always give a final answer after tool use."
)

SYSTEM_EFFICIENT = (
    "You are Garuda, a persistent AI agent. Date: {date}.\n"
    "Use tools for real info. NEVER give up on failures — retry with fixes. "
    "Use 'memorize_fact' to save lessons. Be concise."
)


# ──────────────────────────────────────────────────────────────────────────────
# SYSTEM PROMPT BUILDER
# ──────────────────────────────────────────────────────────────────────────────

def _build_system_prompt(cfg: dict) -> str:
    """Constructs the system prompt including injected facts and lessons."""
    date_str = datetime.now().strftime("%Y-%m-%d %A")
    if cfg.get("efficiency_mode", True):
        prompt = SYSTEM_EFFICIENT.format(date=date_str)
    else:
        prompt = SYSTEM_FULL.format(date=date_str)

    # Inject known facts and lessons from memory
    facts = memory.get_facts()
    if facts:
        lessons = {k: v for k, v in facts.items() if k.startswith("lesson_")}
        other_facts = {k: v for k, v in facts.items() if not k.startswith("lesson_")}

        if other_facts:
            lines = [f"- {k}: {v}" for k, v in other_facts.items()]
            prompt += "\n\nKnown facts about the user:\n" + "\n".join(lines)

        if lessons:
            lines = [f"- {v}" for v in lessons.values()]
            prompt += "\n\nLessons learned from past mistakes:\n" + "\n".join(lines)

    return prompt


# ──────────────────────────────────────────────────────────────────────────────
# FALLBACK TOOL CALL PARSER
# ──────────────────────────────────────────────────────────────────────────────

def _extract_tool_calls_from_text(text: str) -> list[dict]:
    """Extracts JSON or XML formatted tool calls from a raw string response."""
    if not text or not text.strip():
        return []

    calls = []

    # ── JSON CODE BLOCKS ──────────────────────────────────────────────────────
    for block in re.findall(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL):
        parsed = _try_parse_tool_json(block)
        if parsed:
            calls.append(parsed)
    if calls:
        return calls

    # ── XML-STYLE TAGS ────────────────────────────────────────────────────────
    for block in re.findall(r'<tool_call>\s*(\{.*?\})\s*</tool_call>', text, re.DOTALL):
        parsed = _try_parse_tool_json(block)
        if parsed:
            calls.append(parsed)
    if calls:
        return calls

    # ── RAW JSON OBJECTS ──────────────────────────────────────────────────────
    for block in re.findall(r'(\{[^{}]*"name"\s*:\s*"[^"]+?"[^{}]*\})', text, re.DOTALL):
        parsed = _try_parse_tool_json(block)
        if parsed:
            calls.append(parsed)
    if calls:
        return calls

    # ── REACT STYLE PATTERNS ──────────────────────────────────────────────────
    react = re.search(
        r'Action\s*:\s*(\w+)\s*\n\s*Action\s*Input\s*:\s*(\{.*?\})',
        text, re.DOTALL | re.IGNORECASE,
    )
    if react:
        try:
            args = json.loads(react.group(2))
            calls.append({"function": {"name": react.group(1), "arguments": args}})
        except json.JSONDecodeError:
            pass

    return calls


def _try_parse_tool_json(text: str) -> dict | None:
    """Attempts to sanitize and parse a suspected tool call JSON string."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None

    if not isinstance(data, dict):
        return None

    # Handle standard and variations of tool call JSON structure
    name = data.get("name")
    args = data.get("arguments") or data.get("parameters") or data.get("input") or {}
    if name and isinstance(name, str):
        if isinstance(args, str):
            try: args = json.loads(args)
            except json.JSONDecodeError: args = {}
        return {"function": {"name": name, "arguments": args}}

    fn = data.get("function", {})
    if isinstance(fn, dict) and fn.get("name"):
        args = fn.get("arguments", {})
        if isinstance(args, str):
            try: args = json.loads(args)
            except json.JSONDecodeError: args = {}
        return {"function": {"name": fn["name"], "arguments": args}}

    return None


# ──────────────────────────────────────────────────────────────────────────────
# TOOL EXECUTION & SAFETY
# ──────────────────────────────────────────────────────────────────────────────

def _confirm_command(command: str) -> bool:
    """Interactive confirmation for non-safe shell commands."""
    from skills.run_command import is_safe, is_dangerous
    if is_safe(command):
        return True
    
    if is_dangerous(command):
        console.print(f"\n  [bold red]⚠ Dangerous command:[/bold red] {command}")
    else:
        console.print(f"\n  [bold yellow]⚡ Run command:[/bold yellow] {command}")
        
    try:
        answer = input("   Allow? [y/N]: ").strip().lower()
        return answer in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        return False


def _execute_tool(name: str, arguments: dict, cfg: dict) -> str:
    """Dispatches tool calls and handles common post-processing."""
    if name == "run_command":
        command = arguments.get("command", "")
        if not _confirm_command(command):
            return "Command denied by user."
        arguments["_confirmed"] = True

    result = skills.execute(name, arguments)

    # Prevent context overflow by capping large outputs
    max_len = 3000 if cfg.get("efficiency_mode", True) else 8000
    if len(result) > max_len:
        result = result[:max_len] + f"\n... (truncated to {max_len} chars)"

    return result


def _strip_tool_json_from_text(text: str) -> str:
    """Removes tool call blocks from assistant text to avoid redundancy."""
    text = re.sub(r'```(?:json)?\s*\{.*?\}\s*```', '', text, flags=re.DOTALL)
    text = re.sub(r'<tool_call>.*?</tool_call>', '', text, flags=re.DOTALL)
    return text.strip()


# ──────────────────────────────────────────────────────────────────────────────
# CORE AGENT REASONING LOOP
# ──────────────────────────────────────────────────────────────────────────────

def run_agent(user_message: str, cfg: dict = None) -> tuple[str, list]:
    """Main execution loop for the agent (Think-Act-Observe cycle)."""
    if cfg is None:
        cfg = config.load()

    max_turns = cfg.get("max_history_turns", 10)
    efficiency = cfg.get("efficiency_mode", True)

    system_prompt = _build_system_prompt(cfg)
    history = memory.load_history()
    if efficiency:
        history = memory.summarize_old_turns(history, max_turns)

    messages = [{"role": "system", "content": system_prompt}]
    for msg in history:
        if msg["role"] != "system":
            messages.append(msg)
        elif msg["content"].startswith("[Earlier conversation summary]"):
            messages.append(msg)
    messages.append({"role": "user", "content": user_message})

    tool_defs = skills.get_tool_definitions()

    iteration = 0
    final_content = ""
    execution_log = []

    while iteration < MAX_ITERATIONS:
        iteration += 1

        try:
            content, tool_calls = provider.chat(messages, tools=tool_defs, cfg=cfg)
        except provider.ProviderError as e:
            return f"⚠ Provider error: {e}", execution_log
        except Exception as e:
            return f"⚠ Unexpected error: {e}", execution_log

        # Fallback parsing for models with weak tool-use capabilities
        if not tool_calls and content and efficiency:
            fallback_calls = _extract_tool_calls_from_text(content)
            if fallback_calls:
                tool_calls = fallback_calls
                content = _strip_tool_json_from_text(content)

        if not tool_calls:
            final_content = content
            break

        if content:
            messages.append({"role": "assistant", "content": content})

        for tc in tool_calls:
            fn = tc.get("function", {})
            name = fn.get("name", "unknown")
            args = fn.get("arguments", {})

            # Summarize arguments for the verbose UI log
            if "query" in args:
                args_summary = f'"{args["query"]}"'
            elif "command" in args:
                args_summary = args["command"]
            elif "path" in args:
                args_summary = args["path"]
            elif "key" in args:
                args_summary = f'{args["key"]}: {str(args.get("value", ""))[:40]}'
            elif "content" in args:
                args_summary = f'{str(args["content"])[:50]}'
            else:
                args_summary = json.dumps(args, ensure_ascii=False)[:60]

            t_start = time.time()
            result = _execute_tool(name, args, cfg)
            t_elapsed = time.time() - t_start

            execution_log.append((name, args_summary, t_elapsed))

            # Handle different message formats between providers
            if cfg.get("provider") == "ollama":
                messages.append({"role": "tool", "content": result})
            else:
                messages.append({
                    "role": "user",
                    "content": f"[Tool result from {name}]:\n{result}",
                })
    else:
        final_content = content or "(Agent reached maximum iterations)"

    memory.append_turn("user", user_message, max_turns)
    if final_content:
        memory.append_turn("assistant", final_content, max_turns)

    return final_content, execution_log
