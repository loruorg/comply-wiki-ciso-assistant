"""Reads the JSON files of comply.wiki and checks what the libraries depend on."""

import json
import re
import urllib.request
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

API = "https://comply.wiki/api"
USER_AGENT = "comply-wiki-ciso-assistant/1.0.0"

# An id becomes the end of a URN. CISO Assistant lowercases URNs and ties each answer to one.
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

type Fetch = Callable[[str], Any]


class SiteDataError(Exception):
    """The data of the site cannot become a library."""


@dataclass(frozen=True)
class Item:
    id: str
    name: str
    state: str
    url: str
    cite: str | None
    severity: str | None
    detail: str | None


@dataclass(frozen=True)
class Note:
    """A remark that changes how items apply."""

    kind: str
    title: str | None
    body: str


@dataclass(frozen=True)
class Section:
    id: str
    title: str
    intro: str | None
    notes: tuple[Note, ...]
    incident: bool
    items: tuple[Item, ...]


@dataclass(frozen=True)
class Framework:
    slug: str
    designation: str
    condition: str
    url: str
    scope: tuple[Note, ...]
    sections: tuple[Section, ...]

    @property
    def item_ids(self) -> set[str]:
        return {item.id for section in self.sections for item in section.items}


@dataclass(frozen=True)
class Place:
    """Where one framework asks for a shared control."""

    slug: str
    item: str
    cite: str


@dataclass(frozen=True)
class Control:
    label: str
    places: tuple[Place, ...]


@dataclass(frozen=True)
class Site:
    frameworks: tuple[Framework, ...]
    controls: tuple[Control, ...]


def fetch(name: str) -> Any:  # noqa: ANN401 - JSON
    request = urllib.request.Request(f"{API}/{name}.json", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def read_site(get: Fetch = fetch) -> Site:
    try:
        slugs = [entry["slug"] for entry in get("frameworks")["frameworks"]]
        with ThreadPoolExecutor(4) as pool:
            frameworks = tuple(_framework(data) for data in pool.map(get, slugs))
        controls = tuple(_control(entry) for entry in get("crosswalk")["controls"])
    except (KeyError, TypeError) as error:
        raise SiteDataError(f"The JSON of comply.wiki has a new shape: {error!r}") from error
    known = {(framework.slug, item) for framework in frameworks for item in framework.item_ids}
    for control in controls:
        for place in control.places:
            if (place.slug, place.item) not in known:
                raise SiteDataError(
                    f"The crosswalk names {place.slug}/{place.item}, which no checklist has"
                )
    return Site(frameworks, controls)


def _framework(data: dict[str, Any]) -> Framework:
    framework = Framework(
        slug=_id(data["slug"]),
        designation=data["designation"],
        condition=data["condition"],
        url=data["url"],
        scope=_notes(data["scopeNotes"]),
        sections=tuple(_section(procedure) for procedure in data["procedures"]),
    )
    ids = Counter(item.id for section in framework.sections for item in section.items)
    if repeated := [item for item, count in ids.items() if count > 1]:
        raise SiteDataError(f"{framework.slug} uses an item id twice: {', '.join(repeated)}")
    if ids.total() != data["itemCount"]:
        raise SiteDataError(
            f"{framework.slug} has {ids.total()} items and says it has {data['itemCount']}"
        )
    return framework


def _section(data: dict[str, Any]) -> Section:
    if data["kind"] not in ("checklist", "incident"):
        raise SiteDataError(f"Section {data['id']} is of the unknown kind {data['kind']}")
    return Section(
        id=_id(data["id"]),
        title=data["title"],
        intro=data.get("intro"),
        notes=_notes(data["notes"]),
        incident=data["kind"] == "incident",
        items=tuple(
            Item(
                id=_id(item["id"]),
                name=item["item"],
                state=item["response"],
                url=item["url"],
                cite=item.get("cite"),
                severity=item.get("severity"),
                detail=item.get("detail"),
            )
            for item in data["items"]
        ),
    )


def _notes(data: list[dict[str, Any]]) -> tuple[Note, ...]:
    return tuple(Note(note["kind"], note.get("title"), note["body"]) for note in data)


def _control(data: dict[str, Any]) -> Control:
    # A framework without an item asks for the control in its text only, so there is nothing to map.
    return Control(
        label=data["label"],
        places=tuple(
            Place(slug=entry["slug"], item=entry["item"], cite=entry["cite"])
            for entry in data["frameworks"]
            if entry.get("item")
        ),
    )


def _id(value: str) -> str:
    if not ID.fullmatch(value):
        raise SiteDataError(f"The id {value!r} cannot be part of a URN")
    return value
