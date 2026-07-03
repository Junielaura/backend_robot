from datetime import datetime, date
from typing import Any


def format_date(dt: Any, fmt: str = '%d/%m/%Y') -> str:
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt)
    return dt.strftime(fmt)


def format_datetime(dt: Any, fmt: str = '%d/%m/%Y %H:%M') -> str:
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt)
    return dt.strftime(fmt)


def paginate(page: int, per_page: int, total: int) -> dict:
    return {
        'page': page,
        'per_page': per_page,
        'total': total,
        'pages': (total + per_page - 1) // per_page if total > 0 else 0,
        'has_next': page * per_page < total,
        'has_prev': page > 1,
    }
