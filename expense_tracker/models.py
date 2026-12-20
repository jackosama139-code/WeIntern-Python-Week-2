"""Data model for the Expense Tracker.

An expense is stored as a small dataclass so every part of the program
(validation, saving, reporting) uses the same clear structure.
"""

import datetime
from dataclasses import dataclass

# Column order used in the CSV file. Keeping it in one place means the
# reader and the writer can never disagree about the layout.
CSV_FIELDS = ["amount", "category", "description", "date"]


@dataclass
class Expense:
    """One spending entry."""

    amount: float
    category: str
    description: str
    date: datetime.date

    def to_row(self):
        """Return the values in CSV_FIELDS order, ready for csv.writer."""
        return [
            f"{self.amount:.2f}",
            self.category,
            self.description,
            self.date.isoformat(),
        ]
