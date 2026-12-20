# WeIntern Pvt Ltd - Python Development Internship - Week 2 Assignment

Three command-line Python projects built for the Week 2 Assignment Handbook (Python Development).

| # | Project | Folder | What it does |
|---|---|---|---|
| 1 | Expense Tracker | `expense_tracker/` | Records expenses, filters them, shows monthly summaries, totals and category percentages, saves to CSV |
| 2 | File Organizer | `file_organizer/` | Sorts the files of a folder into Images / Documents / Videos / Music / Code / Others, with logging and a dry-run mode |
| 3 | Web Scraper | `web_scraper/` | Scrapes book data from several pages of books.toscrape.com into a CSV file, respecting robots.txt |

Each folder has its own `README.md` with features, usage examples, error handling and a test checklist.

## Folder structure

```
WeIntern_Week2_Python_Assignment/
|-- expense_tracker/
|   |-- main.py  models.py  validators.py  file_handler.py  reports.py
|   |-- expenses.csv
|   `-- README.md
|-- file_organizer/
|   |-- file_organizer.py  create_sample_files.py
|   |-- organizer.log
|   `-- README.md
|-- web_scraper/
|   |-- scraper.py
|   |-- scraped_books.csv        (created when you run the scraper)
|   `-- README.md
|-- screenshots/                  (screenshots of each project)
|-- requirements.txt
|-- .gitignore
`-- README.md                     (this file)
```

## Requirements

- Python 3 (developed with 3.12)
- Expense Tracker and File Organizer: standard library only
- Web Scraper: `pip install -r requirements.txt` (installs `requests` and `beautifulsoup4`)
- Optional: `matplotlib` for the Expense Tracker pie chart

## Quick start

```
# 1. Expense Tracker
cd expense_tracker
python main.py

# 2. File Organizer
cd ../file_organizer
python create_sample_files.py
python file_organizer.py "sample_files" --dry-run
python file_organizer.py "sample_files"

# 3. Web Scraper
cd ../web_scraper
pip install -r ../requirements.txt
python scraper.py --max-pages 2
```

On Windows use `py` in place of `python` if `python` is not recognised, and `\` instead of `/` in paths.

## Handbook requirements at a glance

| Handbook requirement | Where |
|---|---|
| Expense entries with amount, category, description, date; table view; filters; monthly summary; total and percentages; CSV save/load; numbered menu; 10+ test entries | `expense_tracker/` (sample file has 18 entries) |
| Scan folder, categorise, move, duplicate counter, skip subfolders and hidden files, log to `organizer.log`, `--dry-run`, summary | `file_organizer/` |
| 2+ pages, 4+ fields, CSV, HTTP error and missing-field handling, request delay, robots.txt | `web_scraper/` |
| Screenshots | `screenshots/` |

## Notes

- All code was written specifically for this assignment, using only the Python standard library plus `requests` and `beautifulsoup4`. No code was copied from other projects.
- Data files and logs are stored next to the scripts; no personal paths are hard-coded.

## Screenshots

- All screenshots of outputs and working are displayed in their respective task folders readme file , and present in Screenshots folder .
