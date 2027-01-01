"""Writes the checklists as the Excel files that CISO Assistant builds its shipped libraries from.

uv run python -m comply_wiki_ciso.workbooks FOLDER

https://comply.wiki/terms lets CISO Assistant ship the texts of the items, so a workbook has the
items and the titles of their sections, and no introduction or note of the site.
"""

import argparse
import sys
from collections.abc import Iterable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook

from .libraries import GROUPS, NOTICE, Library, file_name, library_of
from .site import Framework, Site, SiteDataError, read_site

VERSION = 2
COPYRIGHT = (
    "© comply.wiki. Shipped with CISO Assistant under its licenses: https://comply.wiki/terms"
)
# The labels that CISO Assistant accepts:
# product-docs/configuration/libraries/library-labels.md in its repository.
LABELS = {
    "soc-2": "BASELINE SMB",
    "iso-27001": "BASELINE ISO SMB",
    "iso-27701": "ISO PRIVACY SMB",
    "hitrust": "HEALTH SMB",
    "fedramp": "CLOUD GOVERNMENT SMB US",
    "gdpr": "EU PRIVACY SMB",
    "ccpa": "PRIVACY SMB US",
    "hipaa": "HEALTH PRIVACY SMB US",
    "pci-dss": "FINANCE SMB",
    "eu-ai-act": "AI EU SMB",
    "dora": "DORA EU FINANCE RESILIENCE SMB",
    "nist-csf": "BASELINE SMB US",
}
NODE_COLUMNS = (
    "assessable",
    "depth",
    "node_id",
    "ref_id",
    "name",
    "description",
    "annotation",
    "implementation_groups",
)


def build_workbooks(site: Site, today: date) -> dict[str, Workbook]:
    """Each workbook by the name of its file."""
    if missing := [f.slug for f in site.frameworks if f.slug not in LABELS]:
        raise SiteDataError(f"LABELS in workbooks.py has no entry for {', '.join(missing)}")
    return {
        file_name(framework.slug).replace(".yaml", ".xlsx"): _workbook(framework, today)
        for framework in site.frameworks
    }


def _workbook(framework: Framework, today: date) -> Workbook:
    library = library_of(framework)
    source = library["objects"]["framework"]
    description = (
        f"The work behind {framework.designation} for a small SaaS company. Each item names its "
        f"clause, or says that it is advice.\n\nSource: {framework.url}\n\n{NOTICE}"
    )
    same = {"ref_id": library["ref_id"], "name": library["name"], "description": description}
    book = Workbook()
    book.remove(book.worksheets[0])
    _sheet(
        book,
        "library_meta",
        {
            "type": "library",
            "urn": library["urn"],
            "version": VERSION,
            "publication_date": today.isoformat(),
            "locale": library["locale"],
            **same,
            "copyright": COPYRIGHT,
            "provider": library["provider"],
            "packager": library["packager"],
            "labels": LABELS[framework.slug],
        }.items(),
    )
    _sheet(
        book,
        "framework_meta",
        {
            "type": "framework",
            "base_urn": _base_urn(library),
            "urn": source["urn"],
            **same,
            "implementation_groups_definition": "groups",
        }.items(),
    )
    _sheet(book, "framework_content", [NODE_COLUMNS, *_nodes(library)])
    _sheet(book, "groups_meta", {"type": "implementation_groups", "name": "groups"}.items())
    _sheet(
        book,
        "groups_content",
        [
            ("ref_id", "name", "description", "default_selected"),
            *(
                (
                    group["ref_id"],
                    group["name"],
                    group["description"],
                    "x" if group.get("default_selected") else None,
                )
                for group in GROUPS
            ),
        ],
    )
    return book


def _sheet(book: Workbook, title: str, rows: Iterable[Iterable[Any]]) -> None:
    sheet = book.create_sheet(title)
    for row in rows:
        sheet.append(list(row))


def _base_urn(library: Library) -> str:
    return str(library["objects"]["framework"]["urn"]).replace(":framework:", ":req_node:")


def _nodes(library: Library) -> Iterable[tuple[Any, ...]]:
    nodes = library["objects"]["framework"]["requirement_nodes"]
    parents = {node.get("parent_urn") for node in nodes}
    base = f"{_base_urn(library)}:"
    for node in nodes:
        item = node["assessable"]
        if not item and node["urn"] not in parents:
            continue
        yield (
            "x" if item else None,
            node["depth"],
            node["urn"].removeprefix(base),
            node.get("ref_id"),
            node["name"],
            node["description"] if item else None,
            node.get("annotation"),
            ",".join(node["implementation_groups"]),
        )


def main() -> int:
    parser = argparse.ArgumentParser(prog="comply_wiki_ciso.workbooks", description=__doc__)
    parser.add_argument("out", type=Path, help="folder for the workbooks")
    out: Path = parser.parse_args().out
    try:
        workbooks = build_workbooks(read_site(), datetime.now(UTC).date())
        out.mkdir(parents=True, exist_ok=True)
        for name, workbook in workbooks.items():
            workbook.save(out / name)
    except (SiteDataError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{len(workbooks)} workbooks in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
