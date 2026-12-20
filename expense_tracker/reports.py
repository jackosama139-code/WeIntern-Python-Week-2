"""Filtering, calculations and text formatting for expense reports.

Nothing in this module reads input or touches files, so every function
can be tested on its own with a plain list of Expense objects.
"""

from collections import defaultdict

DESCRIPTION_WIDTH = 32
CATEGORY_WIDTH = 16


# ---------------------------------------------------------------- filtering
def filter_by_category(expenses, category):
    """Return expenses whose category matches (ignoring upper/lower case)."""
    wanted = category.strip().lower()
    return [e for e in expenses if e.category.lower() == wanted]


def filter_by_date_range(expenses, start, end):
    """Return expenses dated from start to end, both days included."""
    if start > end:
        raise ValueError("start date cannot be after the end date")
    return [e for e in expenses if start <= e.date <= end]


def list_categories(expenses):
    """Return the sorted, unique category names in use."""
    return sorted({e.category for e in expenses})


# ------------------------------------------------------------ calculations
def total_spending(expenses):
    """Return the sum of all amounts, rounded to 2 decimals."""
    return round(sum(e.amount for e in expenses), 2)


def totals_by_category(expenses):
    """Return {category: total} for the given expenses."""
    totals = defaultdict(float)
    for expense in expenses:
        totals[expense.category] += expense.amount
    return {category: round(amount, 2) for category, amount in totals.items()}


def monthly_totals(expenses):
    """Return {'YYYY-MM': {category: total}} using nested defaultdicts."""
    months = defaultdict(lambda: defaultdict(float))
    for expense in expenses:
        month_key = expense.date.strftime("%Y-%m")
        months[month_key][expense.category] += expense.amount
    return {
        month: {category: round(amount, 2) for category, amount in categories.items()}
        for month, categories in months.items()
    }


def category_percentages(totals):
    """Return {category: percent of the grand total}.

    If the grand total is zero (no data) every percentage is 0.0 instead of
    raising a ZeroDivisionError.
    """
    grand_total = sum(totals.values())
    if grand_total == 0:
        return {category: 0.0 for category in totals}
    return {
        category: round(amount / grand_total * 100, 1)
        for category, amount in totals.items()
    }


# -------------------------------------------------------------- formatting
def _format_grid(headers, rows, right_aligned):
    """Build a plain-text table. right_aligned = set of column numbers."""
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))

    def render(cells):
        parts = []
        for index, cell in enumerate(cells):
            if index in right_aligned:
                parts.append(cell.rjust(widths[index]))
            else:
                parts.append(cell.ljust(widths[index]))
        return "  ".join(parts).rstrip()

    lines = [render(headers), "  ".join("-" * width for width in widths)]
    lines.extend(render(row) for row in rows)
    return "\n".join(lines)


def _shorten(text, limit):
    """Cut long text so it does not break the table layout."""
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def format_expense_table(expenses):
    """Return the expenses as a table, oldest first."""
    ordered = sorted(expenses, key=lambda e: e.date)  # stable sort
    rows = [
        [
            str(number),
            e.date.isoformat(),
            _shorten(e.category, CATEGORY_WIDTH),
            _shorten(e.description, DESCRIPTION_WIDTH),
            f"{e.amount:,.2f}",
        ]
        for number, e in enumerate(ordered, start=1)
    ]
    headers = ["No.", "Date", "Category", "Description", "Amount"]
    return _format_grid(headers, rows, right_aligned={0, 4})


def format_category_summary(totals):
    """Return a Category / Total / Share table with a TOTAL row."""
    percentages = category_percentages(totals)
    grand_total = round(sum(totals.values()), 2)
    ordered = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    rows = [
        [_shorten(category, CATEGORY_WIDTH), f"{amount:,.2f}", f"{percentages[category]:.1f}%"]
        for category, amount in ordered
    ]
    total_share = "100.0%" if grand_total > 0 else "0.0%"
    rows.append(["TOTAL", f"{grand_total:,.2f}", total_share])
    return _format_grid(["Category", "Total", "Share"], rows, right_aligned={1, 2})


# ------------------------------------------------------- optional pie chart
def save_pie_chart(totals, image_path):
    """Save a pie chart of spending per category as a PNG file.

    matplotlib is optional: it is imported only here, so the rest of the
    program works even when it is not installed (ImportError is raised and
    handled by the caller).
    """
    import matplotlib

    matplotlib.use("Agg")  # draw to a file, no window needed
    import matplotlib.pyplot as plt

    ordered = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    labels = [category for category, _ in ordered]
    amounts = [amount for _, amount in ordered]

    figure, axis = plt.subplots(figsize=(7, 7))
    axis.pie(amounts, labels=labels, autopct="%1.1f%%", startangle=90)
    axis.set_title("Spending by category")
    figure.savefig(image_path, bbox_inches="tight")
    plt.close(figure)
    return image_path
