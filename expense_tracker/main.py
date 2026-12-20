"""Expense Tracker - command-line application.

Run with:  python main.py
Optional:  python main.py --file other_expenses.csv

This file only deals with the user (menus, prompts, messages).
  models.py        - the Expense data structure
  validators.py    - checks and cleans what the user types
  file_handler.py  - loads and saves the CSV file
  reports.py       - filtering, totals, percentages and table formatting
"""

import argparse
import sys
from datetime import date
from pathlib import Path

import file_handler
import reports
import validators
from models import Expense

# The data file lives next to this script, so no personal path is hard-coded.
DEFAULT_DATA_FILE = Path(__file__).resolve().parent / "expenses.csv"

MENU = """
==================== EXPENSE TRACKER ====================
  1. Add expense
  2. View all expenses
  3. Filter expenses by category
  4. Filter expenses by date range
  5. Monthly summary by category
  6. Total spending and category percentages
  7. Save pie chart of spending 
  8. Save expenses to file
  9. Reload expenses from file
  0. Exit
=========================================================="""


# ------------------------------------------------------------ input helpers
def ask(prompt, parser):
    """Ask until `parser` accepts the answer. Typing 'cancel' returns None."""
    while True:
        text = input(prompt).strip()
        if text.lower() == "cancel":
            return None
        try:
            return parser(text)
        except ValueError as err:
            print(f"  Invalid input: {err}  (or type 'cancel' to go back)")


def parse_date_or_today(text):
    """Like validators.parse_date, but an empty answer means today."""
    if not text:
        return date.today()
    return validators.parse_date(text)


def parse_any_text(text):
    """Accept any non-empty category name for filtering."""
    return validators.parse_category(text)


# --------------------------------------------------------- menu operations
def add_expense(expenses):
    """Prompt for one expense, validate every field and append it.

    Returns the new Expense, or None if the user cancelled.
    """
    print("\n--- Add expense --- (type 'cancel' at any prompt to go back)")

    amount = ask("Amount: ", validators.parse_amount)
    if amount is None:
        return None

    existing = reports.list_categories(expenses)
    if existing:
        print("  Existing categories: " + ", ".join(existing))
    category = ask("Category: ", validators.parse_category)
    if category is None:
        return None

    description = ask("Description: ", validators.parse_description)
    if description is None:
        return None

    day = ask("Date (YYYY-MM-DD, press Enter for today): ", parse_date_or_today)
    if day is None:
        return None

    expense = Expense(amount, category, description, day)
    expenses.append(expense)
    return expense


def view_expenses(expenses, title="All expenses"):
    """Print the given expenses as a table with a count and subtotal."""
    print(f"\n--- {title} ---")
    if not expenses:
        print("No expenses to show.")
        return
    print(reports.format_expense_table(expenses))
    print(f"\n{len(expenses)} expense(s), total {reports.total_spending(expenses):,.2f}")


def menu_filter_by_category(expenses):
    """Ask for a category and show the matching expenses."""
    if not expenses:
        print("\nNo expenses recorded yet.")
        return
    print("\nCategories: " + ", ".join(reports.list_categories(expenses)))
    category = ask("Category to show: ", parse_any_text)
    if category is None:
        return
    matches = reports.filter_by_category(expenses, category)
    view_expenses(matches, f"Category: {category}")


def menu_filter_by_date_range(expenses):
    """Ask for a start and end date and show the matching expenses."""
    if not expenses:
        print("\nNo expenses recorded yet.")
        return
    start = ask("Start date (YYYY-MM-DD): ", validators.parse_date)
    if start is None:
        return
    end = ask("End date   (YYYY-MM-DD): ", validators.parse_date)
    if end is None:
        return
    try:
        matches = reports.filter_by_date_range(expenses, start, end)
    except ValueError as err:
        print(f"  Cannot filter: {err}")
        return
    view_expenses(matches, f"Expenses from {start} to {end}")


def menu_monthly_summary(expenses):
    """Show spending per category for one month, or for every month."""
    if not expenses:
        print("\nNo expenses recorded yet.")
        return
    months = reports.monthly_totals(expenses)
    print("\nMonths with data: " + ", ".join(sorted(months)))
    month = ask("Month (YYYY-MM), or press Enter for every month: ",
                lambda text: validators.parse_month(text) if text else "")
    if month is None:
        return

    if month == "":
        chosen = sorted(months)
    elif month in months:
        chosen = [month]
    else:
        print(f"  No expenses recorded in {month}.")
        return

    for month_key in chosen:
        print(f"\n--- Summary for {month_key} ---")
        print(reports.format_category_summary(months[month_key]))


def menu_total_and_percentages(expenses):
    """Show the grand total and each category's share of it."""
    print("\n--- Total spending and category percentages ---")
    if not expenses:
        print("No expenses recorded yet. Total spending: 0.00")
        return
    print(reports.format_category_summary(reports.totals_by_category(expenses)))


def menu_pie_chart(expenses, data_file):
    """Save a pie chart PNG next to the data file (optional feature)."""
    if not expenses:
        print("\nNo expenses recorded yet, so there is nothing to plot.")
        return
    image_path = data_file.with_name("spending_pie_chart.png")
    try:
        reports.save_pie_chart(reports.totals_by_category(expenses), image_path)
    except ImportError:
        print("\nmatplotlib is not installed. This feature is optional.")
        print("Install it with:  pip install matplotlib")
        return
    except OSError as err:
        print(f"\nCould not save the chart: {err}")
        return
    print(f"\nPie chart saved to: {image_path}")


def save_now(expenses, data_file):
    """Save to disk. Returns True on success, False if saving failed."""
    try:
        file_handler.save_expenses(data_file, expenses)
    except file_handler.DataFileError as err:
        print(f"  WARNING: {err}")
        print("  Your expenses are still in memory - try saving again later.")
        return False
    print(f"  Saved {len(expenses)} expense(s) to {data_file.name}")
    return True


def reload_from_file(data_file):
    """Load from disk and return the list, or None if loading failed."""
    try:
        expenses, problems = file_handler.load_expenses(data_file)
    except file_handler.DataFileError as err:
        print(f"  ERROR: {err}")
        return None
    for message in problems:
        print(f"  NOTE: {message}")
    print(f"  Loaded {len(expenses)} expense(s) from {data_file.name}")
    return expenses


def confirm(question):
    """Ask a yes/no question; anything except y/yes counts as no."""
    return input(f"{question} (y/n): ").strip().lower() in ("y", "yes")


# --------------------------------------------------------------- main loop
def run_menu(expenses, data_file):
    """Show the menu until the user chooses 0. Returns True if unsaved data remains."""
    unsaved = False
    try:
        while True:
            print(MENU)
            choice = input("Choose an option (0-9): ").strip()

            if choice == "1":
                if add_expense(expenses) is not None:
                    print("  Expense added.")
                    unsaved = not save_now(expenses, data_file)
            elif choice == "2":
                view_expenses(expenses)
            elif choice == "3":
                menu_filter_by_category(expenses)
            elif choice == "4":
                menu_filter_by_date_range(expenses)
            elif choice == "5":
                menu_monthly_summary(expenses)
            elif choice == "6":
                menu_total_and_percentages(expenses)
            elif choice == "7":
                menu_pie_chart(expenses, data_file)
            elif choice == "8":
                unsaved = not save_now(expenses, data_file)
            elif choice == "9":
                if unsaved and not confirm("  Unsaved changes will be lost. Continue?"):
                    continue
                loaded = reload_from_file(data_file)
                if loaded is not None:
                    expenses[:] = loaded  # replace contents, keep same list object
                    unsaved = False
            elif choice == "0":
                break
            else:
                print("  Please enter a number from 0 to 9.")
    except (EOFError, KeyboardInterrupt):
        print("\n  Input closed.")
    return unsaved


def main():
    parser = argparse.ArgumentParser(description="Simple command-line expense tracker.")
    parser.add_argument(
        "--file",
        type=Path,
        default=DEFAULT_DATA_FILE,
        help="CSV file to load and save (default: expenses.csv next to main.py)",
    )
    args = parser.parse_args()
    data_file = args.file.expanduser()

    # Keep odd characters from crashing the console on Windows code pages.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    try:
        expenses, problems = file_handler.load_expenses(data_file)
    except file_handler.DataFileError as err:
        print(f"ERROR: {err}")
        return 1

    print(f"Data file: {data_file}")
    for message in problems:
        print(f"  NOTE: {message}")
    print(f"Loaded {len(expenses)} expense(s).")

    unsaved = run_menu(expenses, data_file)
    if unsaved:
        print("Trying to save your changes before exiting...")
        save_now(expenses, data_file)
    print("Goodbye!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
