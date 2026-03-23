"""Tool: get_time — Returns current date and time."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from app.tools.base import BaseTool


class GetTimeTool(BaseTool):
    name = "get_time"
    description = (
        "Returns the current date and time. "
        "Use when the user asks about the time, date, day of week, or year."
    )
    parameters_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "timezone": {
                "type": "string",
                "description": "Timezone name (e.g. 'UTC', 'US/Eastern'). Defaults to UTC.",
            }
        },
        "required": [],
    }

    async def execute(self, timezone_name: str = "UTC", **kwargs: Any) -> Dict[str, Any]:
        try:
            import zoneinfo
            tz = zoneinfo.ZoneInfo(timezone_name)
        except Exception:
            tz = timezone.utc

        now = datetime.now(tz)
        return {
            "datetime": now.isoformat(),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "day_of_week": now.strftime("%A"),
            "timezone": str(tz),
        }
