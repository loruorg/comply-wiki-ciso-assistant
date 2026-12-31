from datetime import date

import pytest
from openpyxl import Workbook
from site_data import load

from comply_wiki_ciso import workbooks
from comply_wiki_ciso.site import SiteDataError, read_site

TODAY = date(2027, 1, 4)


@pytest.fixture
def alpha(monkeypatch: pytest.MonkeyPatch) -> Workbook:
    monkeypatch.setattr(workbooks, "LABELS", {"alpha": "SMB", "beta": "SMB US"})
    books = workbooks.build_workbooks(read_site(load), TODAY)
    assert list(books) == ["comply-wiki-alpha.xlsx", "comply-wiki-beta.xlsx"]
    return books["comply-wiki-alpha.xlsx"]


def rows(book: Workbook, sheet: str) -> list[tuple[object, ...]]:
    return list(book[sheet].iter_rows(values_only=True))


def meta_of(book: Workbook, sheet: str) -> dict[object, object]:
    return {key: value for key, value in rows(book, sheet)}


def test_the_items_keep_the_ids_of_the_release_files(alpha: Workbook) -> None:
    meta = meta_of(alpha, "framework_meta")
    assert meta["base_urn"] == "urn:comply-wiki:risk:req_node:alpha"
    assert meta["urn"] == "urn:comply-wiki:risk:framework:alpha"
    header, *nodes = rows(alpha, "framework_content")
    assert header == workbooks.NODE_COLUMNS
    assert nodes[1] == (
        "x",
        2,
        "mfa",
        "mfa",
        "Sign-in with MFA",
        "Required state: Enforced\n\nSee [the guide](https://comply.wiki/alpha).",
        "Clause: A1.1\n\nWarning: legal or financial exposure\n\n"
        "[Sign-in with MFA on comply.wiki](https://comply.wiki/alpha#alpha--mfa)",
        "checklist",
    )


def test_only_items_and_titles_are_in_the_workbook(alpha: Workbook) -> None:
    _, *nodes = rows(alpha, "framework_content")
    assert [node[2] for node in nodes] == [
        "section.access",
        "mfa",
        "access",
        "branch.incident",
        "section.breach",
        "tell-buyers",
    ]
    assert [node[5] for node in nodes if node[0] is None] == [None, None, None]


def test_the_library_names_its_source(alpha: Workbook) -> None:
    meta = meta_of(alpha, "library_meta")
    assert "https://comply.wiki/alpha" in str(meta["description"])
    assert "https://comply.wiki/terms" in str(meta["copyright"])
    assert (meta["publication_date"], meta["labels"]) == ("2027-01-04", "SMB")


def test_a_framework_without_labels_is_an_error() -> None:
    with pytest.raises(SiteDataError, match="alpha, beta"):
        workbooks.build_workbooks(read_site(load), TODAY)
