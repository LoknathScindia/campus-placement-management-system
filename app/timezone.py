from datetime import timezone
from zoneinfo import ZoneInfo

KOLKATA = ZoneInfo("Asia/Kolkata")


def kolkata_local_to_utc(value):
    """Interpret HTML datetime-local values as Asia/Kolkata before persistence."""
    if value is None:
        return None
    return value.replace(tzinfo=KOLKATA).astimezone(timezone.utc)
