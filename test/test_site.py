from typing import Any

import pytest
from site_data import load

from comply_wiki_ciso.site import SiteDataError, read_site


def changed(name: str, change: dict[str, Any]) -> Any:  # noqa: ANN401 - JSON
    def get(asked: str) -> Any:  # noqa: ANN401 - JSON
        return load(asked) | change if asked == name else load(asked)

    return get


def test_reads_all_frameworks_and_only_places_with_an_item() -> None:
    site = read_site(load)
    assert [framework.slug for framework in site.frameworks] == ["alpha", "beta"]
    assert site.frameworks[0].item_ids == {"mfa", "access", "tell-buyers"}
    assert [len(control.places) for control in site.controls] == [2, 2, 1]


def test_refuses_a_file_that_lost_items() -> None:
    with pytest.raises(SiteDataError, match="alpha has 3 items and says it has 4"):
        read_site(changed("alpha", {"itemCount": 4}))


def test_refuses_an_item_id_that_is_there_twice() -> None:
    procedures = load("beta")["procedures"] * 2
    with pytest.raises(SiteDataError, match="uses an item id twice: all-controls"):
        read_site(changed("beta", {"procedures": procedures, "itemCount": 2}))


def test_refuses_an_id_that_a_urn_cannot_keep() -> None:
    procedures = load("beta")["procedures"]
    procedures[0]["items"][0]["id"] = "All.Controls"
    with pytest.raises(SiteDataError, match="cannot be part of a URN"):
        read_site(changed("beta", {"procedures": procedures}))


def test_refuses_a_crosswalk_to_an_unknown_item() -> None:
    control = {"label": "X", "frameworks": [{"slug": "alpha", "cite": "1", "item": "gone"}]}
    with pytest.raises(SiteDataError, match="alpha/gone"):
        read_site(changed("crosswalk", {"controls": [control]}))


def test_names_a_missing_field() -> None:
    with pytest.raises(SiteDataError, match="new shape: KeyError\\('controls'\\)"):
        read_site(lambda name: {} if name == "crosswalk" else load(name))
