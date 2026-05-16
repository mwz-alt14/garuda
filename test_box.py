from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

console = Console()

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

console.print(Panel("Hello\nWorld", box=BATIK_BOX, border_style="yellow"))
