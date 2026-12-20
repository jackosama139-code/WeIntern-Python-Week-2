"""Input validation helpers.

Every parse_* function either returns a clean value or raises ValueError
with a short, user-friendly message. The menu code simply prints that
message and asks again, so validation rules live in exactly one place.
"""

import re
from datetime import datetime

DATE_FORMAT = "%Y-%m-%d"
MONTH_FORMAT = "%Y-%m"

MAX_AMOUNT = 10_000_000
MAX_CATEGORY_LENGTH = 30
MAX_DESCRIPTION_LENGTH = 80
MIN_YEAR = 2000
MAX_YEAR = 2100

# Digits with an optional decimal part of at most two places: 250, 99.5, 12.75
# Using [0-9] (not \d) and a strict pattern rejects things float() would
# silently accept, such as "nan", "inf", "1e5" or "1_000".
_AMOUNT_PATTERN = re.compile(r"[0-9]+(\.[0-9]{1,2})?")


def parse_amount(text):
    """Convert text to a positive amount with at most two decimal places."""
    text = text.strip()
    if not text:
        raise ValueError("amount cannot be empty")
    if text.startswith("-"):
        raise ValueError("amount cannot be negative")
    if not _AMOUNT_PATTERN.fullmatch(text):
        raise ValueError(
            f"'{text}' is not a valid amount (use digits only, e.g. 250 or 99.50)"
        )
    value = float(text)
    if value <= 0:
        raise ValueError("amount must be greater than zero")
    if value > MAX_AMOUNT:
        raise ValueError(f"amount cannot be more than {MAX_AMOUNT:,}")
    return value


def parse_date(text):
    """Convert 'YYYY-MM-DD' text to a datetime.date."""
    text = text.strip()
    if not text:
        raise ValueError("date cannot be empty")
    try:
        parsed = datetime.strptime(text, DATE_FORMAT).date()
    except ValueError:
        raise ValueError(
            f"'{text}' is not a valid date (use YYYY-MM-DD, e.g. 2026-12-31)"
        ) from None
    if not MIN_YEAR <= parsed.year <= MAX_YEAR:
        raise ValueError(f"year must be between {MIN_YEAR} and {MAX_YEAR}")
    return parsed


def parse_month(text):
    """Convert 'YYYY-MM' text to a normalised 'YYYY-MM' string."""
    text = text.strip()
    if not text:
        raise ValueError("month cannot be empty")
    try:
        parsed = datetime.strptime(text, MONTH_FORMAT)
    except ValueError:
        raise ValueError(
            f"'{text}' is not a valid month (use YYYY-MM, e.g. 2026-11)"
        ) from None
    if not MIN_YEAR <= parsed.year <= MAX_YEAR:
        raise ValueError(f"year must be between {MIN_YEAR} and {MAX_YEAR}")
    return parsed.strftime(MONTH_FORMAT)


def _clean_text(text, field_name, max_length):
    """Trim, collapse repeated spaces and check a required text field."""
    cleaned = " ".join(text.split())
    if not cleaned:
        raise ValueError(f"{field_name} cannot be empty")
    if len(cleaned) > max_length:
        raise ValueError(f"{field_name} cannot be longer than {max_length} characters")
    return cleaned


def parse_category(text):
    """Return a tidy category name, e.g. '  food ' -> 'Food'.

    Normalising the case means 'food' and 'FOOD' are counted as one category.
    """
    return _clean_text(text, "category", MAX_CATEGORY_LENGTH).capitalize()


def parse_description(text):
    """Return a tidy, non-empty description."""
    return _clean_text(text, "description", MAX_DESCRIPTION_LENGTH)
