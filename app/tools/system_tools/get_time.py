"""Tool: get_time — Returns current date and time."""

from __future__ import annotations

from datetime import datetime, timezone as dt_timezone
from typing import Any, Dict, Optional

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

    async def execute(self, timezone: Optional[str] = None, **kwargs: Any) -> Dict[str, Any]:
        tz_name = timezone or kwargs.get("timezone_name") or "UTC"
        try:
            import zoneinfo
            tz = zoneinfo.ZoneInfo(tz_name)
        except Exception:
            tz = dt_timezone.utc

        now = datetime.now(tz)
        return {
            "datetime": now.isoformat(),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "day_of_week": now.strftime("%A"),
            "timezone": str(tz),
        }
