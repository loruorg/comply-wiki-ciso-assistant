from copy import deepcopy
from datetime import date

import pytest
import yaml
from site_data import load

from comply_wiki_ciso.libraries import Library, build_libraries
from comply_wiki_ciso.release import ReleaseError, next_release, release_notes
from comply_wiki_ciso.site import read_site

FIRST, LATER = date(2027, 1, 4), date(2027, 1, 11)
ALPHA = "comply-wiki-alpha.yaml"


@pytest.fixture
def libraries() -> dict[str, Library]:
    return build_libraries(read_site(load))


def test_the_first_release_has_version_1(libraries: dict[str, Library]) -> None:
    files, changes = next_release(libraries, {}, FIRST)
    library = yaml.safe_load(files[ALPHA])
    assert (library["version"], library["publication_date"]) == (1, FIRST)
    assert len(changes) == len(files) == 3
    assert "removed" not in release_notes(changes)


def test_the_same_text_keeps_the_same_files(libraries: dict[str, Library]) -> None:
    files, _ = next_release(libraries, {}, FIRST)
    assert next_release(libraries, files, LATER) == (files, [])


def test_only_a_changed_library_gets_a_higher_version(libraries: dict[str, Library]) -> None:
    files, _ = next_release(libraries, {}, FIRST)
    newer = deepcopy(libraries)
    nodes = newer[ALPHA]["objects"]["framework"]["requirement_nodes"]
    items = {node["ref_id"]: node for node in nodes if "ref_id" in node}
    items["mfa"]["description"] = "Required state: Enforced for all"
    items["access"] |= {"urn": "urn:comply-wiki:risk:req_node:alpha:people", "ref_id": "people"}

    after, changes = next_release(newer, files, LATER)

    assert [name for name in files if files[name] != after[name]] == [ALPHA]
    library = yaml.safe_load(after[ALPHA])
    assert (library["version"], library["publication_date"]) == (2, LATER)
    [change] = changes
    assert (change.added, change.changed, change.removed) == (("people",), ("mfa",), ("access",))
    assert "deletes the answers of a removed item" in release_notes(changes)


def test_a_library_cannot_disappear(libraries: dict[str, Library]) -> None:
    files, _ = next_release(libraries, {}, FIRST)
    del libraries[ALPHA]
    with pytest.raises(ReleaseError, match=ALPHA):
        next_release(libraries, files, LATER)
