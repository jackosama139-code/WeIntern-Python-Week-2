# Expense Tracker

A command-line Python application that records daily expenses, groups them by category and produces spending summaries. Data is saved in a CSV file, so it is still there the next time the program is started.

## Objective

Let a user record expenses (amount, category, description, date), view them in a table, filter them, and see monthly summaries, total spending and the percentage each category contributes.

## Features

- Add an expense with **amount, category, description and date** (every field is validated)
- View all expenses in a formatted table
- Filter by **category** (case-insensitive)
- Filter by **date range** (both dates included)
- **Monthly summary** grouped by category (one month, or every month)
- **Total spending** and the **percentage of each category**
- **Save and load** with a CSV file (automatic save after every new expense, plus manual save / reload)
- Numbered menu that keeps running until you choose `0`
- Optional pie chart saved as a PNG (needs `matplotlib`)

## Technologies

| Item | Used for |
|---|---|
| Python 3 (developed with 3.12) | language |
| `dataclasses` | the `Expense` record |
| `csv` | saving and loading |
| `datetime` | date validation and date-range checks |
| `collections.defaultdict` | category totals and monthly totals |
| `argparse`, `pathlib`, `shutil`, `os` | optional `--file` argument, paths, backup copy, safe file replace |
| `matplotlib` (optional) | pie chart, menu option 7 only |

No other libraries are needed. The table is formatted manually (the `tabulate` package is not required).

## Project structure

```
expense_tracker/
|-- main.py          menu loop and all user interaction
|-- models.py        Expense dataclass and the CSV column order
|-- validators.py    checks and cleans amounts, dates, months and text
|-- file_handler.py  load_expenses() / save_expenses() for the CSV file
|-- reports.py       filtering, totals, percentages, table formatting, pie chart
|-- expenses.csv     sample data (18 expenses, 7 categories, Oct-Dec 2026)
`-- README.md
```

## Installation

1. Install Python 3 from <https://www.python.org/downloads/> (tick "Add Python to PATH" on Windows).
2. Open a terminal in this folder (`expense_tracker`).
3. Nothing else is required. For the optional pie chart: `pip install matplotlib`.

## How to run

```
python main.py
```

On Windows you can also use `py main.py`. To use a different data file:

```
python main.py --file my_expenses.csv
```

If the file does not exist it is created when the first expense is saved.

## Menu

| Option | Action |
|---|---|
| 1 | Add expense |
| 2 | View all expenses |
| 3 | Filter expenses by category |
| 4 | Filter expenses by date range |
| 5 | Monthly summary by category |
| 6 | Total spending and category percentages |
| 7 | Save pie chart (optional) |
| 8 | Save expenses to file |
| 9 | Reload expenses from file |
| 0 | Exit |

At any prompt inside "Add expense" or a filter you can type `cancel` to go back.

## Usage examples

Add an expense (menu option 1). Wrong answers are explained and asked again:

```
Amount: abc
  Invalid input: 'abc' is not a valid amount (use digits only, e.g. 250 or 99.50)  (or type 'cancel' to go back)
Amount: -50
  Invalid input: amount cannot be negative  (or type 'cancel' to go back)
Amount: 275.50
Category: Food
Description: Team lunch
Date (YYYY-MM-DD, press Enter for today): 2026-12-15
  Expense added.
  Saved 19 expense(s) to expenses.csv
```

Filter by date range (option 4): enter `2026-11-01` and `2026-11-30`.

## Sample output

Option 6 with the supplied `expenses.csv`:

```
Category           Total   Share
-------------  ---------  ------
Shopping        3,849.00   29.6%
Bills           3,419.00   26.3%
Transport       2,550.00   19.6%
Health            980.00    7.5%
Food              916.25    7.0%
Entertainment     700.00    5.4%
Education         599.00    4.6%
TOTAL          13,013.25  100.0%
```

Option 5 for `2026-11`:

```
Category          Total   Share
-------------  --------  ------
Shopping       1,350.00   30.4%
Bills            999.00   22.5%
Transport        850.00   19.2%
Education        599.00   13.5%
Food             385.50    8.7%
Entertainment    250.00    5.6%
TOTAL          4,433.50  100.0%
```

Percentages are rounded to one decimal place, so the individual shares can add up to 99.9 or 100.1; the TOTAL row always shows 100.0%.

## CSV file format

```
amount,category,description,date
120.00,Food,Lunch at college canteen,2026-10-05
```

Dates use `YYYY-MM-DD`. The file can be opened and edited in Excel or Notepad.

## Error handling

| Situation | What the program does |
|---|---|
| Amount empty, text, negative, zero, `nan`/`inf`, more than 2 decimals | explains the problem and asks again |
| Invalid or impossible date (`2026-02-30`, `31/12/2026`) | explains the format and asks again |
| Empty category or description | asks again |
| Start date after end date | shows a message, nothing is filtered |
| Unknown category / month with no data | "No expenses to show" style message |
| Data file missing | starts empty; the file is created on first save |
| Data file empty | starts empty |
| Data file has bad rows | good rows are loaded, bad rows are listed and skipped, and the original file is first copied to `expenses.csv.bak` so nothing is lost |
| Data file has the wrong header or is not a text/CSV file | the program stops with an error and does **not** touch the file |
| File cannot be saved (for example it is open in Excel) | warning is shown, data stays in memory, saving is retried on exit |
| No expenses (division by zero risk) | percentages are `0.0%`, total is `0.00` |
| Input stream closed / Ctrl+C | exits cleanly |
| `matplotlib` not installed | tells you how to install it; the rest of the program works |

Saving writes a temporary file first and then replaces `expenses.csv`, so a failure while saving cannot leave a half-written file.

## Testing

Run these checks yourself and note the result. The sample file already contains 18 expenses across 7 categories, which satisfies the "at least 10 entries" requirement.

| # | Test | Expected result |
|---|---|---|
| 1 | Start the program | "Loaded 18 expense(s)." |
| 2 | Option 2 | 18 rows, total 13,013.25 |
| 3 | Option 3, category `food` | 5 rows, total 916.25 |
| 4 | Option 4, `2026-11-01` to `2026-11-30` | 7 rows, total 4,433.50 |
| 5 | Option 5, month `2026-11` | table above, total 4,433.50 |
| 6 | Option 6 | table above, shares add up to about 100% |
| 7 | Option 1 with invalid values, then valid values | each error explained; expense saved |
| 8 | Exit, start again, option 2 | the new expense is still listed (persistence) |
| 9 | Start with `--file missing.csv`, option 2 | "No expenses to show." |
| 10 | Option 4 with start after end | error message |

## Screenshots

- ### Screenshot 1 :-
![Screenshot](../screenshots/Expense_Tracker_working1.png)


- ### Screenshot 2 :-
![Screenshot](../screenshots/Expense_Tracker_working2.png)


- ### Screenshot 3 :-
![Screenshot](../screenshots/Expense_Tracker_working3.png)


- ### Screenshot 4 :-
![Screenshot](../screenshots/Expense_Tracker_working4.png)


- ### Screenshot 5 :-
![Screenshot](../screenshots/Expense_Tracker_working5.png)


- ### Screenshot 6 :-
![Screenshot](../screenshots/Expense_Tracker_working6.png)

