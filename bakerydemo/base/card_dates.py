"""Read legacy card dates without changing stored page content."""

import re
from collections.abc import Mapping
from datetime import date


def split_legacy_card_date(value):
    if not isinstance(value, Mapping) or "date" in value:
        return value
    number = value.get("number")
    if not isinstance(number, str):
        return value
    match = re.fullmatch(r"(\d{4})([-/]?)(\d{2})\2(\d{2})", number.strip())
    if not match:
        return value
    try:
        old_date = date(int(match[1]), int(match[3]), int(match[4]))
    except ValueError:
        return value
    return {**value, "number": "", "date": old_date}
