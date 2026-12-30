"""Command line: uv run python -m comply_wiki_ciso [--previous FOLDER] [--out FOLDER]"""

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

from .libraries import build_libraries
from .release import NOTES, ReleaseError, next_release, read_release, release_notes
from .site import SiteDataError, read_site


def main() -> int:
    parser = argparse.ArgumentParser(prog="comply_wiki_ciso", description=__doc__)
    parser.add_argument("--previous", type=Path, help="folder with the files of the last release")
    parser.add_argument("--out", type=Path, default=Path("dist"), help="folder for the new files")
    options = parser.parse_args()

    previous = read_release(options.previous) if options.previous else {}
    if options.previous and not previous:
        parser.error(f"{options.previous} has no YAML files")
    try:
        files, changes = next_release(
            build_libraries(read_site()), previous, datetime.now(UTC).date()
        )
    except (SiteDataError, ReleaseError, OSError) as error:
        print(error, file=sys.stderr)
        return 1

    options.out.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (options.out / name).write_text(text, encoding="utf-8")
    notes = options.out / NOTES
    notes.unlink(missing_ok=True)
    if changes:
        notes.write_text(release_notes(changes), encoding="utf-8")
    for change in changes:
        print(f"{change.file}: version {change.version}")
    print(f"{len(files)} files in {options.out}, {len(changes)} new or changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
