# comply.wiki for CISO Assistant

Builds the CISO Assistant libraries from https://comply.wiki/api. The YAML files are release assets, never committed.

- `comply_wiki_ciso/site.py` reads and checks the JSON, `libraries.py` makes the libraries, `release.py` sets the
  versions and writes the notes.
- `comply_wiki_ciso/workbooks.py` makes the Excel files for the libraries that ship with CISO Assistant: they go in its
  `tools/excel/comply-wiki`, and its `tools/convert_library_v2.py` makes the YAML files from them. Raise `VERSION` when
  their text changes. The IDs are the same as in the release files, so the crosswalk file works with both.
  Their converter writes the labels in random order: in their repository, commit only the files whose text changed. A
  workbook has no intros and notes of the site, so an item must be correct when it is read alone.
- CISO Assistant ties an answer to the URN of its item. Never change how a URN is made: an update would delete the
  answers of every user.
- The crosswalk library names no `dependencies`. With them, CISO Assistant refuses its update until every checklist is
  there.
- The relationship of a mapping is always `intersect`. The site does not say that one item covers another.
- `.github/workflows/release.yml` runs each Monday. It makes the release `v<N+1>` when a library changed. A change in
  this code that changes the files also gives each file a higher version.

Before a push: the commands under "Develop" in the README.
