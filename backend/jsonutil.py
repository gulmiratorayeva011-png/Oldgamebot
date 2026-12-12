import json
from datetime import date, datetime
from decimal import Decimal


def _default(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return int(value)
    raise TypeError(type(value).__name__)


def dumps(data) -> str:
    return json.dumps(data, default=_default, ensure_ascii=False)
