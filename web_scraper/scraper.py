"""Web Scraper - collect book data from books.toscrape.com into a CSV file.

books.toscrape.com is a practice website built for scraping.

Examples:
    python scraper.py                       (first 5 pages = 100 books)
    python scraper.py --max-pages 2         (quick test, 40 books)
    python scraper.py --max-pages 50        (the whole catalogue, 1000 books)
    python scraper.py --delay 2 --output my_books.csv

How it works:
  1. Download and read robots.txt; stop if it forbids scraping the pages.
  2. Download a catalogue page, pause, and parse every book on it.
  3. Follow the page's real "next" link until there is none (or the page
     limit is reached).
  4. Save everything to a CSV file and check the file we just wrote.
"""

import argparse
import csv
import logging
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

START_URL = "https://books.toscrape.com/"
USER_AGENT = "WeInternWeek2Scraper/1.0 (educational internship project)"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "scraped_books.csv"

# Order of the CSV columns.
FIELDNAMES = ["title", "price_gbp", "rating", "availability", "product_url"]
MISSING = "N/A"  # fallback written when a field cannot be found

# The site stores the star rating as a CSS class word, e.g. "star-rating Three".
RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

logger = logging.getLogger("scraper")


class ScrapeError(Exception):
    """A page could not be downloaded."""


class RobotsError(Exception):
    """robots.txt forbids scraping, or could not be checked safely."""


# ------------------------------------------------------------- robots.txt
def load_robots(session, site_url, timeout):
    """Download and parse robots.txt for the site.

    Rules used (same as the common crawler conventions):
      * 404 / 410  -> no robots.txt exists, so everything is allowed.
      * 401 / 403  -> access is restricted, so we do not scrape.
      * 5xx or a network error -> we cannot tell what is allowed, so we stop
        instead of guessing.
    """
    parts = urlparse(site_url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    parser = RobotFileParser()
    parser.set_url(robots_url)

    try:
        response = session.get(robots_url, timeout=timeout)
    except requests.RequestException as err:
        raise RobotsError(f"could not download {robots_url}: {err}") from err

    if response.status_code in (404, 410):
        logger.info("No robots.txt found (HTTP %d): no crawling restrictions.",
                    response.status_code)
        parser.parse([])
    elif response.status_code in (401, 403):
        raise RobotsError(f"{robots_url} returned HTTP {response.status_code}: "
                          "access is restricted")
    elif response.status_code >= 400:
        raise RobotsError(f"{robots_url} returned HTTP {response.status_code}")
    else:
        parser.parse(response.text.splitlines())
        logger.info("robots.txt read from %s", robots_url)
    return parser


# ------------------------------------------------------------ downloading
def fetch_page(session, url, timeout, retries, delay):
    """Download one page and return its BeautifulSoup tree.

    Temporary problems (timeouts, connection errors, HTTP 429 and 5xx) are
    retried a few times with a growing pause. Other HTTP errors such as
    404 are final. Raises ScrapeError when the page cannot be fetched.
    """
    last_problem = "unknown error"
    for attempt in range(1, retries + 2):
        try:
            response = session.get(url, timeout=timeout)
            response.raise_for_status()
            # response.content (bytes) lets BeautifulSoup detect the encoding
            # itself; response.text could mis-read the pound sign as "Â£".
            return BeautifulSoup(response.content, "html.parser")
        except requests.HTTPError as err:
            status = err.response.status_code
            last_problem = f"HTTP error {status}"
            if status != 429 and status < 500:
                break  # 404, 403 ... retrying will not help
        except requests.Timeout:
            last_problem = f"timed out after {timeout} seconds"
        except requests.ConnectionError as err:
            last_problem = f"connection problem ({err.__class__.__name__})"
        except requests.RequestException as err:
            last_problem = f"request failed ({err.__class__.__name__})"
            break

        if attempt <= retries:
            wait = max(delay, 1.0) * attempt
            logger.warning("%s on %s - retrying in %.1f s (attempt %d of %d)",
                           last_problem, url, wait, attempt, retries)
            time.sleep(wait)
    raise ScrapeError(f"{url}: {last_problem}")


# ---------------------------------------------------------------- parsing
def parse_price(text):
    """'£51.77' -> '51.77'. Returns MISSING when no number is found."""
    match = re.search(r"\d+(?:\.\d+)?", text or "")
    return match.group(0) if match else MISSING


def parse_rating(tag):
    """Read the rating (1-5) from the class names of <p class="star-rating Three">."""
    if tag is not None:
        for css_class in tag.get("class", []):
            if css_class in RATING_WORDS:
                return str(RATING_WORDS[css_class])
    return MISSING


def parse_book(card, page_url):
    """Turn one <article class="product_pod"> into a dictionary.

    Every field falls back to MISSING if its HTML element is absent, so one
    odd book never stops the whole run.
    """
    link = card.select_one("h3 a")
    price_tag = card.select_one("p.price_color")
    availability_tag = card.select_one("p.availability")

    # The visible link text is shortened ("A Light in the ..."); the full
    # title is stored in the link's title attribute.
    title = MISSING
    product_url = MISSING
    if link is not None:
        title = link.get("title") or link.get_text(strip=True) or MISSING
        if link.get("href"):
            product_url = urljoin(page_url, link["href"])  # relative -> absolute

    book = {
        "title": title,
        "price_gbp": parse_price(price_tag.get_text(strip=True)) if price_tag else MISSING,
        "rating": parse_rating(card.select_one("p.star-rating")),
        "availability": (" ".join(availability_tag.get_text().split())
                         if availability_tag else MISSING) or MISSING,
        "product_url": product_url,
    }
    missing = [name for name, value in book.items() if value == MISSING]
    if missing:
        logger.warning("Book %r is missing: %s", title, ", ".join(missing))
    return book


def parse_page(soup, page_url):
    """Return the list of books found on one catalogue page."""
    return [parse_book(card, page_url) for card in soup.select("article.product_pod")]


def find_next_url(soup, page_url):
    """Return the absolute URL of the 'next' page, or None on the last page."""
    next_link = soup.select_one("li.next > a")
    if next_link is None or not next_link.get("href"):
        return None
    return urljoin(page_url, next_link["href"])


# ---------------------------------------------------------------- scraping
def scrape(start_url, max_pages, delay, timeout, retries):
    """Scrape pages by following 'next' links. Returns (books, stopped_early)."""
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    robots = load_robots(session, start_url, timeout)
    crawl_delay = robots.crawl_delay(USER_AGENT)
    if crawl_delay and crawl_delay > delay:
        logger.info("robots.txt asks for a crawl delay of %s s - using it.", crawl_delay)
        delay = float(crawl_delay)

    site_host = urlparse(start_url).netloc
    books = []
    seen = set()  # duplicate check
    visited_pages = set()  # protects against a "next" link loop
    url = start_url
    page_number = 0
    stopped_early = False

    while url and (max_pages == 0 or page_number < max_pages):
        if url in visited_pages:
            logger.warning("Page %s was already visited - stopping.", url)
            break
        if urlparse(url).netloc != site_host:
            logger.warning("Next link leaves the site (%s) - stopping.", url)
            break
        if not robots.can_fetch(USER_AGENT, url):
            if page_number == 0:
                raise RobotsError(f"robots.txt does not allow fetching {url}")
            logger.warning("robots.txt does not allow %s - stopping.", url)
            stopped_early = True
            break

        time.sleep(delay)  # be polite: pause before every request
        page_number += 1
        visited_pages.add(url)
        try:
            soup = fetch_page(session, url, timeout, retries, delay)
        except ScrapeError as err:
            if page_number == 1:
                raise
            logger.error("Giving up on this page: %s", err)
            stopped_early = True
            break

        page_books = parse_page(soup, url)
        new_count = 0
        for book in page_books:
            key = book["product_url"] if book["product_url"] != MISSING \
                else f"{book['title']}|{book['price_gbp']}"
            if key in seen:
                continue  # same book listed twice
            seen.add(key)
            books.append(book)
            new_count += 1
        logger.info("Page %d: %d books found, %d new  (%s)",
                    page_number, len(page_books), new_count, url)
        if not page_books:
            logger.warning("No books found on this page - the layout may have changed.")

        url = find_next_url(soup, url)

    return books, stopped_early


# ------------------------------------------------------------------- output
def save_csv(books, output_path):
    """Write the books to a CSV file (UTF-8 with BOM so Excel opens it correctly)."""
    with open(output_path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(books)


def verify_csv(output_path):
    """Read the saved file back and check it. Returns True if it looks valid."""
    with open(output_path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        header_ok = reader.fieldnames == FIELDNAMES
        rows = list(reader)

    problems = []
    if not header_ok:
        logger.error("CSV check failed: unexpected header row")
        return False  # the column checks below would not make sense
    if not rows:
        problems.append("no data rows")

    urls = [row["product_url"] for row in rows]
    if len(set(urls)) != len(urls):
        problems.append("duplicate product URLs")

    incomplete = 0
    for row in rows:
        rating_ok = row["rating"] in {"1", "2", "3", "4", "5"}
        price_ok = re.fullmatch(r"\d+(\.\d+)?", row["price_gbp"] or "") is not None
        if MISSING in row.values() or not rating_ok or not price_ok:
            incomplete += 1

    logger.info("CSV check: %d rows, %d with all fields complete, %d with gaps.",
                len(rows), len(rows) - incomplete, incomplete)
    for problem in problems:
        logger.error("CSV check failed: %s", problem)
    return not problems


# --------------------------------------------------------------------- main
def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Scrape book data from books.toscrape.com into a CSV file.")
    parser.add_argument("--start-url", default=START_URL,
                        help=f"first page to scrape (default: {START_URL})")
    parser.add_argument("--max-pages", type=int, default=5,
                        help="how many pages to scrape; 0 = all pages (default: 5)")
    parser.add_argument("--delay", type=float, default=1.0,
                        help="seconds to wait before each request (default: 1.0)")
    parser.add_argument("--timeout", type=float, default=10.0,
                        help="seconds to wait for a response (default: 10)")
    parser.add_argument("--retries", type=int, default=2,
                        help="extra attempts after a temporary error (default: 2)")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="CSV file to write (default: scraped_books.csv next to scraper.py)")
    args = parser.parse_args()

    if args.max_pages < 0:
        parser.error("--max-pages cannot be negative")
    if args.delay < 0 or args.timeout <= 0 or args.retries < 0:
        parser.error("--delay and --retries cannot be negative; --timeout must be positive")
    if urlparse(args.start_url).scheme not in ("http", "https"):
        parser.error("--start-url must begin with http:// or https://")
    return args


def main():
    args = parse_arguments()
    logging.basicConfig(level=logging.INFO, format="%(levelname)-7s %(message)s")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    if args.delay < 0.5:
        logger.warning("A delay below 0.5 s is not polite to a public server.")

    try:
        books, stopped_early = scrape(args.start_url, args.max_pages, args.delay,
                                      args.timeout, args.retries)
    except (RobotsError, ScrapeError) as err:
        logger.error("Cannot scrape: %s", err)
        return 1
    except KeyboardInterrupt:
        logger.error("Stopped by the user.")
        return 1

    if not books:
        logger.error("No books were collected, so no CSV file was written.")
        return 1

    try:
        save_csv(books, args.output)
    except OSError as err:
        logger.error("Could not write %s: %s", args.output, err)
        return 1
    logger.info("Saved %d books to %s", len(books), args.output)

    valid = verify_csv(args.output)
    if not valid:
        return 1
    if stopped_early:
        logger.warning("The run ended early because of an error - the CSV is partial.")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
