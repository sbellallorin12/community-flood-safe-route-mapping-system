"""Shared operation results, validation messages and notifications."""
from dataclasses import dataclass
from typing import Any

MSG_ACCESS_DENIED = "Access denied"
ROUTE_REMINDER = ("Calculated from entered road reports only. Demo routes are illustrative; "
                  "check official advisories and actual conditions before traveling.")

@dataclass
class OperationResult:
    ok: bool
    message: str
    data: Any = None

def format_time(value):
    return str(value) if value else "No report"
