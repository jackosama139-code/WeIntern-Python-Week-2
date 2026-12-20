# File Organizer

A command-line Python tool that sorts the files of one folder into category sub-folders (Images, Documents, Videos, Music, Code, Others) based on their file extensions.

## Objective

Tidy a cluttered folder automatically, safely and repeatably: no file is ever overwritten, every action is logged, and a dry-run mode shows what would happen before anything is moved.

## Features

- Takes the **source folder** as a command-line argument
- Sorts files into **Images, Documents, Videos, Music, Code, Others**
- Creates the category folders automatically
- **Duplicate names** get a counter: `resume.pdf` -> `resume_1.pdf` -> `resume_2.pdf` (extension kept, existing files never overwritten)
- **Skips subfolders, hidden files** (names starting with `.` and files with the Windows "hidden" attribute) and symbolic links
- Never moves the script itself or its log file, even if they are inside the source folder
- Logs every move, skip and error to **organizer.log**
- **`--dry-run`**: shows the plan and changes nothing (no files moved, no folders created, nothing written to the log)
- Prints a **summary report** at the end
- Category mapping is a plain dictionary at the top of the script, easy to customise

## Technologies

Python 3 standard library only (developed with 3.12): `os`, `shutil`, `pathlib`, `logging`, `argparse` (plus `sys` and `stat`). No installation of extra packages is needed.

## Project structure

```
file_organizer/
|-- file_organizer.py        the tool
|-- create_sample_files.py   helper that builds a messy test folder
|-- organizer.log            log written by the tool (appended on every real run)
`-- README.md
```

## How to run

Open a terminal in this folder (`file_organizer`).

**1. Create a test folder** (21 small placeholder files, one hidden file and one subfolder):

```
python create_sample_files.py
```

**2. Preview first** (nothing changes):

```
python file_organizer.py "sample_files" --dry-run
```

**3. Organise for real:**

```
python file_organizer.py "sample_files"
```

**4. Test duplicate names:** add new files whose names are already used, then organise again:

```
python create_sample_files.py sample_files --duplicates
python file_organizer.py "sample_files"
```

On Windows you can use `py` instead of `python`. Any folder can be used instead of `sample_files`, for example `"C:\Users\You\Downloads"` - run `--dry-run` first.

### Command-line options

| Option | Meaning |
|---|---|
| `source` | folder to organise (required) |
| `--dry-run` | preview only; nothing is moved, created or logged to file |
| `--log-file PATH` | write the log somewhere else (default: `organizer.log` next to the script) |

### Exit codes

`0` success, `1` problem with the folder or log file, `2` wrong command-line usage, `3` finished but some files could not be moved (see the log).

## Sample output

```
Organising: /path/to/sample_files  [DRY RUN - no files will be moved]
SKIPPED | .hidden_settings (hidden file)
WOULD MOVE | backup.zip -> Others/backup.zip
WOULD MOVE | banner.gif -> Images/banner.gif
...
SKIPPED | old_projects (subfolder)
...
==================================================
DRY-RUN SUMMARY (nothing was moved) for /path/to/sample_files
==================================================
Files would be moved: 19
  Images     4
  Documents  4
  Videos     2
  Music      2
  Code       4
  Others     3
Renamed because of duplicate names: 0
Skipped: 2 (subfolders 1, hidden 1, links 0, protected 0, other 0)
Errors: 0
==================================================
```

A duplicate looks like this:

```
MOVED | resume.pdf -> Documents/resume_1.pdf (renamed: name already taken)
```

In `organizer.log` every line also has a timestamp and level:

```
2026-12-16 08:28:45,169 | INFO    | MOVED | backup.zip -> Others/backup.zip
```

## Category configuration guide

At the top of `file_organizer.py` is the dictionary that controls everything:

```python
CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ...],
    "Documents": [".pdf", ".docx", ".txt", ...],
    "Videos": [...],
    "Music": [...],
    "Code": [...],
}
DEFAULT_CATEGORY = "Others"
```

- **Add an extension:** put it (lower case, with the dot) in the list of the right category, e.g. add `".epub"` to `"Documents"`.
- **Add a new category:** add a new key, e.g. `"Archives": [".zip", ".rar", ".7z"]`. Its folder is created automatically. If you do this, remove `.zip` from any other list first.
- **Rename a folder:** change the key, e.g. `"Music"` -> `"Audio"`.
- **Rules:** extensions are matched ignoring upper/lower case (`.JPG` = `.jpg`); an extension can belong to only one category (the script stops with a clear message otherwise); anything not listed, and files without an extension, go to `Others`. For names like `archive.tar.gz` only the last part (`.gz`) is used.

## Error handling and edge cases

| Situation | Behaviour |
|---|---|
| Source folder does not exist / is a file | friendly error, exit code 1 |
| Source folder cannot be read | error logged, exit code 3 |
| One file cannot be moved (permission denied, in use, ...) | error logged, file stays where it is, the other files continue |
| A name is already taken in the target folder | counter added, nothing overwritten |
| Counter name also taken (`resume_1.pdf` exists) | next free counter is used |
| A file is named like a category folder (e.g. a file called `Images`) | that one move fails with a logged error; the file is not lost, run again |
| Symbolic links | skipped |
| Hidden files, subfolders | skipped (and logged) |
| Destination is the file itself | skipped ("already in place") |
| Log file cannot be opened | friendly error, exit code 1 |
| Odd characters in file names | handled; console output never crashes |

Running the tool twice on the same folder is safe: already-sorted files are in sub-folders, which are skipped.

## Testing

Use `create_sample_files.py` and run these checks yourself:

| # | Test | Expected result |
|---|---|---|
| 1 | `--dry-run` on the sample folder | 19 files listed as "WOULD MOVE"; folder contents unchanged; no category folders appear |
| 2 | Real run | Images 4, Documents 4, Videos 2, Music 2, Code 4, Others 3 |
| 3 | Check `.hidden_settings` and `old_projects` | still in place, untouched |
| 4 | `create_sample_files.py sample_files --duplicates`, run again | `resume_1.pdf`, `holiday_photo_1.jpg`, `script_1.py`; originals unchanged |
| 5 | Open `organizer.log` | one MOVED line per file, SKIPPED lines, timestamps |
| 6 | `python file_organizer.py does_not_exist` | "the folder ... does not exist" |
| 7 | Run the real command a second time | 0 files moved |

## Screenshots

- ### Screenshot 1 :-
![Screenshot](../screenshots/file_organizer_file_creation_and_dryrun.png)


- ### Screenshot 2 :-
![Screenshot](../screenshots/file_organizer_file_organized.png)

