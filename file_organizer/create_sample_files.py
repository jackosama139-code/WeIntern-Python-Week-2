"""Create a messy 'sample_files' folder for testing and screenshots.

Usage:
    python create_sample_files.py                 create ./sample_files
    python create_sample_files.py my_folder       create ./my_folder
    python create_sample_files.py sample_files --duplicates
        add new copies of resume.pdf, holiday_photo.jpg and script.py to an
        existing folder, so you can test duplicate-name handling after the
        first organising run.

Every file is tiny and holds placeholder text. An existing file is never
overwritten.
"""

import argparse
import sys
from pathlib import Path

SAMPLE_FILES = [
    # Images
    "holiday_photo.jpg", "profile_picture.PNG", "logo.svg", "banner.gif",
    # Documents
    "resume.pdf", "meeting_notes.txt", "budget.xlsx", "report.docx",
    # Videos
    "lecture_recording.mp4", "trailer.mkv",
    # Music
    "favourite_song.mp3", "podcast_episode.wav",
    # Code
    "script.py", "index.html", "styles.css", "data.json",
    # Others (unknown extension or no extension)
    "setup_installer.exe", "backup.zip", "README_no_extension",
    # Hidden file - the organizer must skip it
    ".hidden_settings",
]
SUBFOLDER_FILES = ["old_projects/notes_inside_subfolder.txt"]  # must be skipped
DUPLICATE_FILES = ["resume.pdf", "holiday_photo.jpg", "script.py"]


def write_placeholder(path):
    """Create one small file unless it already exists."""
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"Sample placeholder for {path.name}\n", encoding="utf-8")
    return True


def main():
    parser = argparse.ArgumentParser(description="Create sample files for the organizer.")
    parser.add_argument("folder", nargs="?", default="sample_files")
    parser.add_argument("--duplicates", action="store_true",
                        help="add files whose names were already used (duplicate test)")
    args = parser.parse_args()
    folder = Path(args.folder)

    if args.duplicates:
        if not folder.is_dir():
            print(f"'{folder}' does not exist. Create it first (without --duplicates).")
            return 1
        created = [name for name in DUPLICATE_FILES if write_placeholder(folder / name)]
        print(f"Added {len(created)} file(s) to '{folder}': {', '.join(created)}")
        return 0

    if folder.exists():
        print(f"'{folder}' already exists - nothing created. "
              "Delete it or choose another name to start fresh.")
        return 1
    count = sum(write_placeholder(folder / name) for name in SAMPLE_FILES + SUBFOLDER_FILES)
    print(f"Created '{folder}' with {count} items (19 files + 1 hidden file + 1 subfolder file).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
