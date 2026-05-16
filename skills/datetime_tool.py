"""
datetime_tool.py — Current date, time, day of week, timezone.
"""

from datetime import datetime, timezone

TOOL = {
    "name": "get_datetime",
    "description": "Get the current date, time, day of week, and timezone.",
    "parameters": {
        "type": "object",
        "properties": {},
        "required": [],
    },
}


def run(**kwargs) -> str:
    now = datetime.now()
    utc_now = datetime.now(timezone.utc)
    return (
        f"Date: {now.strftime('%Y-%m-%d')}\n"
        f"Time: {now.strftime('%H:%M:%S')}\n"
        f"Day:  {now.strftime('%A')}\n"
        f"TZ:   {now.astimezone().tzname()}\n"
        f"UTC:  {utc_now.strftime('%Y-%m-%d %H:%M:%S')}"
    )
