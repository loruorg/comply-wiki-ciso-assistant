# comply.wiki for CISO Assistant

Builds the CISO Assistant libraries from https://comply.wiki/api. The YAML files are release assets, never committed.

- `comply_wiki_ciso/site.py` reads and checks the JSON, `libraries.py` makes the libraries, `release.py` sets the
  versions and writes the notes.
- CISO Assistant ties an answer to the URN of its item. Never change how a URN is made: an update would delete the
  answers of every user.
- The crosswalk library names no `dependencies`. With them, CISO Assistant refuses its update until every checklist is
  there.
- The relationship of a mapping is always `intersect`. The site does not say that one item covers another.
- `.github/workflows/release.yml` runs each Monday. It makes the release `v<N+1>` when a library changed. A change in
  this code that changes the files also gives each file a higher version.

Before a push: the commands under "Develop" in the README.
