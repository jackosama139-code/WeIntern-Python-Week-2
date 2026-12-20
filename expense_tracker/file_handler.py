"""Saving and loading expenses with the csv module.

Design goals:
  * A missing or empty file is normal (first run) and gives an empty list.
  * A file we cannot understand is never overwritten: we stop with an error.
  * Bad rows are skipped, reported, and the original file is backed up
    first so no data is lost when the clean file is saved later.
  * Saving writes to a temporary file first, then swaps it in, so a crash
    in the middle of a save cannot leave a half-written expenses file.
"""

import csv
import os
import shutil
from pathlib import Path

import validators
from models import CSV_FIELDS, Expense


class DataFileError(Exception):
    """The data file cannot be read or written safely."""


def load_expenses(path):
    """Read expenses from a CSV file.

    Returns (expenses, problems):
      expenses - list of Expense objects for every valid row
      problems - list of human-readable messages for rows that were skipped
    """
    path = Path(path)
    if not path.exists():
        return [], []  # first run: nothing saved yet

    expenses = []
    problems = []
    try:
        # utf-8-sig quietly removes the BOM that Excel adds when saving CSV.
        with open(path, newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                return [], []  # empty file

            header = [name.strip().lower() for name in reader.fieldnames if name]
            if header != CSV_FIELDS:
                raise DataFileError(
                    f"{path.name} does not have the expected header "
                    f"({','.join(CSV_FIELDS)}). It was left untouched - "
                    "fix or rename it and start again."
                )
            reader.fieldnames = header  # use the cleaned names for lookups

            for row in reader:
                line_number = reader.line_num
                values = [row.get(field) for field in CSV_FIELDS]
                if all(value is None or not value.strip() for value in values):
                    continue  # completely blank line
                if None in values or None in row:
                    problems.append(f"Row {line_number} skipped: wrong number of columns")
                    continue
                try:
                    expenses.append(_row_to_expense(row))
                except ValueError as err:
                    problems.append(f"Row {line_number} skipped: {err}")
    except UnicodeDecodeError:
        raise DataFileError(f"{path.name} is not a readable text/CSV file.") from None
    except csv.Error as err:
        raise DataFileError(f"{path.name} is not valid CSV: {err}") from err
    except OSError as err:
        raise DataFileError(f"Cannot read {path}: {err}") from err

    if problems:
        problems.append(_make_backup(path))
    return expenses, problems


def _row_to_expense(row):
    """Validate one CSV row and build an Expense (raises ValueError)."""
    return Expense(
        amount=validators.parse_amount(row["amount"]),
        category=validators.parse_category(row["category"]),
        description=validators.parse_description(row["description"]),
        date=validators.parse_date(row["date"]),
    )


def _make_backup(path):
    """Copy the original file to <name>.bak; return a message about it."""
    backup_path = path.with_name(path.name + ".bak")
    try:
        shutil.copy2(path, backup_path)
    except OSError as err:
        return f"WARNING: could not create a backup copy ({err})"
    return f"A backup of the original file was saved as {backup_path.name}"


def save_expenses(path, expenses):
    """Write all expenses to a CSV file (header + one line per expense)."""
    path = Path(path)
    temp_path = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(temp_path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(CSV_FIELDS)
            for expense in expenses:
                writer.writerow(expense.to_row())
        os.replace(temp_path, path)  # swap the finished file into place
    except OSError as err:
        try:
            temp_path.unlink()
        except OSError:
            pass
        raise DataFileError(f"Could not save to {path}: {err}") from err
