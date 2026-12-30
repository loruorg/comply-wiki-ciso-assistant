"""Gives each library its version and writes the files and notes of a release."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from .libraries import Library

NOTES = "notes.md"


class ReleaseError(Exception):
    """The new files cannot follow the last release."""


@dataclass(frozen=True)
class Change:
    file: str
    name: str
    version: int
    added: tuple[str, ...]
    changed: tuple[str, ...]
    removed: tuple[str, ...]


class _Dumper(yaml.SafeDumper):
    """Keeps lists inside their key and text of several lines readable."""

    def increase_indent(self, flow: bool = False, indentless: bool = False) -> None:
        super().increase_indent(flow, False)

    def ignore_aliases(self, data: object) -> bool:
        return True


def _text(dumper: yaml.SafeDumper, value: str) -> yaml.ScalarNode:
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_Dumper.add_representer(str, _text)


def dump(library: Library) -> str:
    return yaml.dump(library, Dumper=_Dumper, allow_unicode=True, sort_keys=False, width=100)


def read_release(folder: Path) -> dict[str, str]:
    return {path.name: path.read_text(encoding="utf-8") for path in folder.glob("*.yaml")}


def next_release(
    libraries: Mapping[str, Library], previous: Mapping[str, str], today: date
) -> tuple[dict[str, str], list[Change]]:
    """The files of the next release and what changed. An unchanged library keeps its file."""
    if gone := sorted(previous.keys() - libraries.keys()):
        raise ReleaseError(
            f"comply.wiki no longer has {', '.join(gone)}. If that is right, make a release "
            "without these files by hand."
        )
    files: dict[str, str] = {}
    changes: list[Change] = []
    for file, library in libraries.items():
        old = yaml.safe_load(previous[file]) if file in previous else None
        if old and _content(old) == library:
            files[file] = previous[file]
            continue
        version = old["version"] + 1 if old else 1
        files[file] = dump(_stamp(library, version, today))
        changes.append(_change(file, library, version, old))
    return files, changes


def _stamp(library: Library, version: int, today: date) -> Library:
    stamped: Library = {}
    for key, value in library.items():
        stamped[key] = value
        if key == "copyright":
            stamped |= {"version": version, "publication_date": today}
    return stamped


def _content(library: Library) -> Library:
    return {k: v for k, v in library.items() if k not in ("version", "publication_date")}


def _change(file: str, library: Library, version: int, old: Library | None) -> Change:
    new_nodes, old_nodes = _requirements(library), _requirements(old or {})
    return Change(
        file=file,
        name=library["name"],
        version=version,
        added=tuple(ref for ref in new_nodes if ref not in old_nodes) if old else (),
        changed=tuple(
            ref for ref, node in new_nodes.items() if ref in old_nodes and old_nodes[ref] != node
        ),
        removed=tuple(ref for ref in old_nodes if ref not in new_nodes),
    )


def _requirements(library: Library) -> dict[str, dict[str, Any]]:
    framework = library.get("objects", {}).get("framework", {})
    return {
        node["ref_id"]: node for node in framework.get("requirement_nodes", []) if "ref_id" in node
    }


def release_notes(changes: list[Change]) -> str:
    lines = [
        "Upload a file under Catalog, Libraries. If you have an older version of it, click the "
        "update arrow in its row afterwards. Your answers stay.",
        "",
        "| File | Version |",
        "| --- | --- |",
        *(f"| {change.file} | {change.version} |" for change in changes),
        "",
    ]
    for change in changes:
        for label, refs in (
            ("new", change.added),
            ("changed", change.changed),
            ("removed", change.removed),
        ):
            if refs:
                lines.append(f"- {change.name}, {label}: {', '.join(f'`{ref}`' for ref in refs)}")
    if any(change.removed for change in changes):
        lines += [
            "",
            "CISO Assistant deletes the answers of a removed item when you update. Export the "
            "audit first if you need them.",
        ]
    lines += ["", "The text is under https://comply.wiki/terms."]
    return "\n".join(lines) + "\n"
