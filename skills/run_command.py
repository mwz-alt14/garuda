"""
run_command.py — Shell command execution with safety checks.
"""

import subprocess

# ──────────────────────────────────────────────────────────────────────────────
# TOOL DEFINITION
# ──────────────────────────────────────────────────────────────────────────────

TOOL = {
    "name": "run_command",
    "description": "Executes a shell command on the host system and captures its output.",
    "parameters": {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "The shell command to execute.",
            },
            "timeout": {
                "type": "integer",
                "description": "Maximum execution time in seconds (default: 60).",
            },
        },
        "required": ["command"],
    },
}

# ──────────────────────────────────────────────────────────────────────────────
# SAFETY CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

# Destructive patterns that require explicit user confirmation
DANGEROUS_PATTERNS = ("rm -rf", "mkfs", "dd if=", "shutdown", "reboot", "> /dev/")

# Read-only or informational commands that bypass the confirmation gate
SAFE_PREFIXES = (
    "echo", "date", "pwd", "whoami", "uname", "cat", "head", "tail",
    "wc", "ls", "which", "python --version", "node --version",
    "git status", "git log", "git diff", "git branch",
)


def is_dangerous(command: str) -> bool:
    """Detects if a command contains known dangerous patterns."""
    cmd = command.strip().lower()
    return any(pat in cmd for pat in DANGEROUS_PATTERNS)


def is_safe(command: str) -> bool:
    """Checks if a command belongs to a pre-approved list of safe operations."""
    cmd = command.strip().lower()
    return any(cmd.startswith(p) for p in SAFE_PREFIXES)


# ──────────────────────────────────────────────────────────────────────────────
# EXECUTION ENGINE
# ──────────────────────────────────────────────────────────────────────────────

def run(command: str, timeout: int = 60, _confirmed: bool = False, **kwargs) -> str:
    """Executes the command and returns output. Confirmation is handled externally."""
    if is_dangerous(command) and not _confirmed:
        return f"⚠ Dangerous command blocked: {command}"

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

        output = ""
        if result.stdout:
            output += result.stdout
        if result.stderr:
            output += ("\n" if output else "") + f"[stderr] {result.stderr}"
        if result.returncode != 0:
            output += f"\n[exit code: {result.returncode}]"
        
        if not output.strip():
            output = "(command completed with no output)"

        # Truncate large outputs to preserve context window
        if len(output) > 4000:
            output = output[:4000] + f"\n... (truncated, {len(output)} chars total)"

        return output.strip()

    except subprocess.TimeoutExpired:
        return f"Command timed out after {timeout}s: {command}"
    except Exception as e:
        return f"Error running command: {e}"
