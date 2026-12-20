# Web Scraper - Books to Scrape

A Python scraper that collects structured book data from <https://books.toscrape.com/> (a website built for scraping practice) and saves it as a clean CSV file. It follows the site's pagination, checks `robots.txt` first, pauses between requests and handles errors without crashing.

## Objective

Extract data from a multi-page public website into a CSV file that is ready for analysis, while following ethical scraping practice.

## Target website

**Books to Scrape** - `https://books.toscrape.com/`. A fictional bookstore with 1000 books spread over 50 catalogue pages, intended for practising scraping. Prices and ratings on this site are random sample data.

## Fields extracted (per book)

| CSV column | Example | Where it comes from |
|---|---|---|
| `title` | `A Light in the Attic` | `title` attribute of the link in `h3 > a` (the visible text is shortened with "...", the attribute holds the full title) |
| `price_gbp` | `51.77` | text of `p.price_color`, currency symbol removed (prices are in GBP) |
| `rating` | `3` | the word in the class of `p.star-rating` (`One` ... `Five`) converted to 1-5 |
| `availability` | `In stock` | text of `p.availability` |
| `product_url` | `https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html` | `href` of the same link, made absolute with `urljoin` |

Each book is one `<article class="product_pod">` on the catalogue page. If an element is missing, the field is filled with `N/A` and a warning is printed; the book is still saved.

## Pagination logic

1. Start at the first catalogue page.
2. Download the page, read every `article.product_pod`.
3. Look for the page's real **Next** link (`li.next > a`). Its `href` is relative (for example `page-2.html`), so it is converted to a full URL with `urljoin` using the current page's URL.
4. Pause, download that page, and repeat.
5. Stop when there is no Next link (last page), when `--max-pages` pages have been scraped, when a page was already visited (loop protection), or when the next link points to another website.

By default 5 pages (100 books) are scraped. Use `--max-pages 50` or `--max-pages 0` for the whole catalogue.

## Features

- Multi-page scraping by following the real Next link (at least 2 pages; 5 by default)
- 5 fields per book, saved to CSV (UTF-8 with BOM so Excel shows symbols correctly)
- **robots.txt** is downloaded and obeyed before any page is requested
- **Request delay** (`--delay`, default 1 second) before every request; a `Crawl-delay` in robots.txt is respected too
- Identifying **User-Agent**
- HTTP error, timeout and connection error handling, with limited retries for temporary errors
- Missing fields get a fallback value (`N/A`)
- Duplicate books are removed
- The saved CSV is read back and checked (header, row count, duplicates, complete fields)

## Technologies

| Library | Used for |
|---|---|
| `requests` | HTTP requests (with a session, timeout and User-Agent) |
| `beautifulsoup4` | parsing HTML with CSS selectors (`select`, `select_one`) |
| `csv` | writing and checking the output file |
| `time` | `time.sleep()` delay |
| `urllib.robotparser`, `urllib.parse` | reading robots.txt, building URLs |
| `argparse`, `logging`, `pathlib`, `re` | command-line options, messages, paths, price parsing |

## Project structure

```
web_scraper/
|-- scraper.py         the scraper
|-- scraped_books.csv  output file (created when you run the scraper)
`-- README.md
```

## Installation

```
pip install -r ../requirements.txt
```

(or `pip install requests beautifulsoup4`). Python 3 is required.

## How to run

Open a terminal in this folder (`web_scraper`):

```
python scraper.py                      # 5 pages, 100 books, 1 s delay
python scraper.py --max-pages 2        # quick test
python scraper.py --max-pages 0        # every page (about 50 pages, about 1-2 minutes)
python scraper.py --delay 2 --output my_books.csv
```

On Windows you can use `py scraper.py`.

| Option | Default | Meaning |
|---|---|---|
| `--start-url` | `https://books.toscrape.com/` | where to start |
| `--max-pages` | `5` | pages to scrape, `0` = all |
| `--delay` | `1.0` | seconds to wait before each request |
| `--timeout` | `10` | seconds to wait for a server response |
| `--retries` | `2` | extra attempts after a temporary error |
| `--output` | `scraped_books.csv` next to the script | output file |

Exit codes: `0` success, `1` nothing could be scraped (for example robots.txt forbids it or the first page failed), `2` wrong options, `3` some data saved but the run stopped early because of an error.

## Output format

Messages while running look like this (numbers depend on the live site):

```
INFO    robots.txt read from https://books.toscrape.com/robots.txt
INFO    Page 1: <n> books found, <n> new  (https://books.toscrape.com/)
INFO    Page 2: <n> books found, <n> new  (https://books.toscrape.com/catalogue/page-2.html)
INFO    Saved <n> books to .../scraped_books.csv
INFO    CSV check: <n> rows, <n> with all fields complete, 0 with gaps.
```

CSV layout:

```
title,price_gbp,rating,availability,product_url
A Light in the Attic,51.77,3,In stock,https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html
```

## Ethical scraping

- The target site is made for scraping practice.
- `robots.txt` is read first. The scraper refuses to run if it forbids the pages (or if it cannot be checked because of a 401/403/5xx error or a network problem).
- A delay is applied before every request, and the number of pages is limited by default.
- The User-Agent says who is calling: `WeInternWeek2Scraper/1.0 (educational internship project)`.
- No login, CAPTCHA or protection is bypassed, and the scraper never leaves the starting website.

## Error handling

| Situation | Behaviour |
|---|---|
| robots.txt forbids the page | stops; data already collected is saved |
| robots.txt missing (404) | allowed, noted in the log |
| robots.txt gives 401/403/5xx or cannot be reached | refuses to scrape (cannot verify) |
| HTTP 404 / other 4xx | not retried; run stops, earlier pages are saved |
| HTTP 429 / 5xx, timeout, connection error | retried (growing pause), then the run stops and earlier pages are saved |
| First page fails | clear error message, no CSV written |
| Missing price / rating / title / link | `N/A` plus a warning, the rest of the book is kept |
| Same book listed twice | saved once |
| Page with no books | warning that the layout may have changed |
| Next link loops or leaves the site | stops |
| Output file cannot be written | friendly error |


| # | Test | Expected result |
|---|---|---|
| 1 | Open `https://books.toscrape.com/robots.txt` in a browser | read the rules; the scraper uses the same file |
| 2 | `python scraper.py --max-pages 2` | two "Page ..." lines, a CSV with the books of two pages, "CSV check ... 0 with gaps" |
| 3 | Open `scraped_books.csv` | header row plus one row per book, 5 filled columns |
| 4 | `python scraper.py --max-pages 3` | three pages, all URLs different |
| 5 | `python scraper.py --start-url https://books.toscrape.com/no-such-page.html` | "Cannot scrape ... HTTP error 404", no CSV written |
| 6 | Turn off your internet and run it | "Cannot scrape: could not download .../robots.txt ..." |

## Screenshots

- ### Screenshot 1 :-
![Screenshot](../screenshots/Web_Scraper_working.png)


- ### Screenshot 2 :-
![Screenshot](../screenshots/Web_Scraper_Csv_output.png)


- ### Screenshot 3 :-
![Screenshot](../screenshots/Website_Image.png)