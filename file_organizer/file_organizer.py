"""File Organizer - sort the files of one folder into category sub-folders.

Examples:
    python file_organizer.py "sample_files" --dry-run     (preview only)
    python file_organizer.py "sample_files"               (really move files)

Rules followed by the program:
  * Only files directly inside the source folder are handled.
  * Sub-folders, hidden files and symbolic links are skipped.
  * A file is never overwritten: if the name is taken, a counter is added
    (report.pdf -> report_1.pdf -> report_2.pdf ...).
  * Every move, skip and error is written to organizer.log.
  * --dry-run shows what would happen and changes nothing on disk.
"""

import argparse
import logging
import os
import shutil
import stat
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# CATEGORY CONFIGURATION - edit this dictionary to customise the sorting.
#   * Key   = name of the folder that will be created.
#   * Value = the file extensions (lower case, with a leading dot) that belong
#             in that folder.
# Any extension not listed here goes to DEFAULT_CATEGORY.
# ---------------------------------------------------------------------------
CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".tiff", ".ico", ".heic"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx",
                  ".ppt", ".pptx", ".csv", ".md"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"],
    "Music": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"],
    "Code": [".py", ".js", ".ts", ".html", ".css", ".java", ".c", ".cpp", ".h", ".cs",
             ".php", ".rb", ".go", ".json", ".xml", ".sql", ".sh", ".bat"],
}
DEFAULT_CATEGORY = "Others"

DEFAULT_LOG_FILE = Path(__file__).resolve().parent / "organizer.log"

logger = logging.getLogger("organizer")


def build_extension_lookup(categories):
    """Turn {folder: [extensions]} into {extension: folder} for fast lookups."""
    lookup = {}
    for folder, extensions in categories.items():
        for extension in extensions:
            extension = extension.lower()
            if extension in lookup:
                raise ValueError(
                    f"Extension {extension} is listed in both "
                    f"'{lookup[extension]}' and '{folder}'. Fix CATEGORIES."
                )
            lookup[extension] = folder
    return lookup


EXTENSION_LOOKUP = build_extension_lookup(CATEGORIES)


# ------------------------------------------------------------ small helpers
def get_category(path):
    """Return the category folder name for a file, based on its extension."""
    return EXTENSION_LOOKUP.get(path.suffix.lower(), DEFAULT_CATEGORY)


def is_hidden(path):
    """True for dot-files (Linux/macOS) and files with the Windows hidden flag."""
    if path.name.startswith("."):
        return True
    try:
        attributes = os.stat(path, follow_symlinks=False).st_file_attributes
    except (AttributeError, OSError):
        return False  # attribute only exists on Windows
    return bool(attributes & stat.FILE_ATTRIBUTE_HIDDEN)


def is_same_file(path_a, path_b):
    """True if both paths point at the very same file on disk."""
    try:
        return os.path.samefile(path_a, path_b)
    except OSError:
        return False  # one of them does not exist (or is a broken link)


def unique_destination(folder, filename, planned):
    """Return a destination path that does not exist yet.

    If `filename` is taken, a counter is inserted before the extension:
    photo.jpg -> photo_1.jpg -> photo_2.jpg ...
    `planned` holds paths already chosen during this run, so a dry run
    predicts the same names as a real run.
    """
    candidate = folder / filename
    stem, suffix = Path(filename).stem, Path(filename).suffix
    counter = 1
    while os.path.lexists(candidate) or os.path.normcase(str(candidate)) in planned:
        candidate = folder / f"{stem}_{counter}{suffix}"
        counter += 1
    planned.add(os.path.normcase(str(candidate)))
    return candidate


def setup_logging(log_file, write_to_file):
    """Console shows plain messages; the log file adds time and level.

    In dry-run mode nothing is written to the log file, so organizer.log
    only ever describes things that really happened.
    """
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.propagate = False

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(console)

    if write_to_file:
        file_handler = logging.FileHandler(log_file, mode="a", encoding="utf-8")
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s")
        )
        logger.addHandler(file_handler)


# -------------------------------------------------------------- main logic
class Summary:
    """Counters for the final report."""

    def __init__(self):
        self.moved = {}            # category -> number of files
        self.renamed = 0           # files that got a counter in their name
        self.skipped = {"subfolder": 0, "hidden": 0, "symlink": 0,
                        "protected": 0, "other": 0}
        self.errors = 0

    @property
    def total_moved(self):
        return sum(self.moved.values())


def organize(source, dry_run, protected_paths=()):
    """Sort the files directly inside `source`. Returns a Summary."""
    summary = Summary()
    planned = set()
    protected = {os.path.normcase(str(Path(p).resolve())) for p in protected_paths}

    try:
        entries = sorted(source.iterdir(), key=lambda p: p.name.lower())
    except PermissionError:
        logger.error("ERROR   | Permission denied while reading %s", source)
        summary.errors += 1
        return summary
    except OSError as err:
        logger.error("ERROR   | Cannot read %s: %s", source, err)
        summary.errors += 1
        return summary

    for entry in entries:
        try:
            # Order matters: check symlinks before is_dir(), because a link
            # to a folder would otherwise be reported as a folder.
            if entry.is_symlink():
                summary.skipped["symlink"] += 1
                logger.info("SKIPPED | %s (symbolic link)", entry.name)
            elif entry.is_dir():
                summary.skipped["subfolder"] += 1
                logger.info("SKIPPED | %s (subfolder)", entry.name)
            elif is_hidden(entry):
                summary.skipped["hidden"] += 1
                logger.info("SKIPPED | %s (hidden file)", entry.name)
            elif os.path.normcase(str(entry.resolve())) in protected:
                summary.skipped["protected"] += 1
                logger.info("SKIPPED | %s (this script or its log file)", entry.name)
            elif not entry.is_file():
                summary.skipped["other"] += 1
                logger.info("SKIPPED | %s (not a regular file)", entry.name)
            else:
                move_one_file(entry, source, dry_run, planned, summary)
        except PermissionError:
            summary.errors += 1
            logger.error("ERROR   | %s (permission denied)", entry.name)
        except OSError as err:
            summary.errors += 1
            logger.error("ERROR   | %s (%s)", entry.name, err)
    return summary


def move_one_file(entry, source, dry_run, planned, summary):
    """Work out where one file belongs and move it (or just report it)."""
    category = get_category(entry)
    target_folder = source / category

    # Never move a file onto itself (this can only happen if the category
    # folder is a link that points back at the source folder). Checked
    # before duplicate handling, which would otherwise rename the file.
    if is_same_file(target_folder / entry.name, entry):
        summary.skipped["other"] += 1
        logger.info("SKIPPED | %s (already in place)", entry.name)
        return

    destination = unique_destination(target_folder, entry.name, planned)
    renamed = destination.name != entry.name
    note = " (renamed: name already taken)" if renamed else ""
    label = "WOULD MOVE" if dry_run else "MOVED"

    if not dry_run:
        os.makedirs(target_folder, exist_ok=True)
        shutil.move(str(entry), str(destination))

    summary.moved[category] = summary.moved.get(category, 0) + 1
    if renamed:
        summary.renamed += 1
    logger.info("%s | %s -> %s/%s%s", label, entry.name, category, destination.name, note)


def print_summary(summary, source, dry_run):
    """Log the final report."""
    title = "DRY-RUN SUMMARY (nothing was moved)" if dry_run else "SUMMARY"
    verb = "would be moved" if dry_run else "moved"
    logger.info("")
    logger.info("=" * 50)
    logger.info("%s for %s", title, source)
    logger.info("=" * 50)
    logger.info("Files %s: %d", verb, summary.total_moved)
    for category in list(CATEGORIES) + [DEFAULT_CATEGORY]:
        if category in summary.moved:
            logger.info("  %-10s %d", category, summary.moved[category])
    logger.info("Renamed because of duplicate names: %d", summary.renamed)
    skipped_total = sum(summary.skipped.values())
    logger.info("Skipped: %d (subfolders %d, hidden %d, links %d, protected %d, other %d)",
                skipped_total, summary.skipped["subfolder"], summary.skipped["hidden"],
                summary.skipped["symlink"], summary.skipped["protected"],
                summary.skipped["other"])
    logger.info("Errors: %d", summary.errors)
    logger.info("=" * 50)


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Sort the files in a folder into Images, Documents, Videos, "
                    "Music, Code and Others sub-folders."
    )
    parser.add_argument("source", help="folder whose files should be organised")
    parser.add_argument("--dry-run", action="store_true",
                        help="show what would happen without moving any file")
    parser.add_argument("--log-file", type=Path, default=DEFAULT_LOG_FILE,
                        help="where to write the log (default: organizer.log next to this script)")
    return parser.parse_args()


def main():
    args = parse_arguments()

    # Keep odd file names from crashing the console on Windows code pages.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    source = Path(args.source).expanduser()
    if not source.exists():
        print(f"ERROR: the folder '{source}' does not exist.")
        return 1
    if not source.is_dir():
        print(f"ERROR: '{source}' is a file, not a folder.")
        return 1
    source = source.resolve()

    log_file = args.log_file.expanduser()
    try:
        setup_logging(log_file, write_to_file=not args.dry_run)
    except OSError as err:
        print(f"ERROR: cannot open the log file '{log_file}': {err}")
        return 1

    mode = "DRY RUN - no files will be moved" if args.dry_run else "LIVE RUN"
    logger.info("Organising: %s  [%s]", source, mode)

    # The script and the log file must never be sorted, even if the user
    # points the tool at the folder that contains them.
    summary = organize(source, args.dry_run,
                       protected_paths=[Path(__file__), log_file])
    print_summary(summary, source, args.dry_run)
    return 3 if summary.errors else 0


if __name__ == "__main__":
    sys.exit(main())
