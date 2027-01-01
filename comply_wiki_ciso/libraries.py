"""Turns the checklists and the crosswalk into CISO Assistant libraries."""

from collections import defaultdict
from itertools import permutations
from typing import Any

from .site import Framework, Item, Note, Section, Site

type Library = dict[str, Any]

PACKAGER = "comply-wiki"
PROVIDER = "comply.wiki"
COPYRIGHT = (
    "© comply.wiki. The text is under https://comply.wiki/terms: use, copy and adapt it in your "
    "own work, client work included. Do not sell it or present it as yours."
)
NOTICE = "A reference, not legal advice. A finished checklist does not make a company compliant."
CROSSWALK = "crosswalk"

STANDING_WORK = "checklist"
INCIDENTS = "incident"
INCIDENTS_TITLE = "Incidents and changes"
GROUPS: list[dict[str, Any]] = [
    {
        "ref_id": STANDING_WORK,
        "name": "Checklist",
        "description": "The standing work.",
        "default_selected": True,
    },
    {
        "ref_id": INCIDENTS,
        "name": INCIDENTS_TITLE,
        "description": "The steps for an incident, a failed audit or a significant change. "
        "Add this group to an audit when you need them.",
    },
]

ADVICE = "Advice from comply.wiki. No clause is behind this item."

SEVERITY = {
    "warning": "Warning: legal or financial exposure",
    "caution": "Caution: an expensive mistake",
}


def urn(kind: str, name: str) -> str:
    return f"urn:{PACKAGER}:risk:{kind}:{name}"


def item_urn(slug: str, item: str) -> str:
    return f"{urn('req_node', slug)}:{item}"


def build_libraries(site: Site) -> dict[str, Library]:
    """Each library by the name of its file, without version and date."""
    libraries = {file_name(f.slug): library_of(f) for f in site.frameworks}
    libraries[file_name(CROSSWALK)] = _crosswalk(site)
    return libraries


def file_name(name: str) -> str:
    return f"{PACKAGER}-{name}.yaml"


def _library(name: str, title: str, description: str, objects: dict[str, Any]) -> Library:
    return {
        "urn": urn("library", name),
        "locale": "en",
        "ref_id": f"{PACKAGER}-{name}",
        "name": title,
        "description": description,
        "copyright": COPYRIGHT,
        "provider": PROVIDER,
        "packager": PACKAGER,
        "objects": objects,
    }


def library_of(framework: Framework) -> Library:
    """The checklist of one framework, without version and date."""
    title = f"{framework.designation} checklist for SaaS"
    description = f"When you need it: {framework.condition}\n\n{framework.url}\n\n{NOTICE}"
    nodes: list[dict[str, Any]] = []
    if framework.scope:
        nodes.append(_branch(framework.slug, "scope", "Scope", STANDING_WORK))
        nodes[0]["description"] = _paragraphs(*map(_note, framework.scope))
    for section in framework.sections:
        if not section.incident:
            nodes += _section(framework.slug, section, depth=1)
    if incidents := [section for section in framework.sections if section.incident]:
        nodes.append(_branch(framework.slug, "incident", INCIDENTS_TITLE, INCIDENTS))
        branch = nodes[-1]["urn"]
        for section in incidents:
            nodes += _section(framework.slug, section, depth=2, parent=branch)
    return _library(
        framework.slug,
        title,
        description,
        {
            "framework": {
                "urn": urn("framework", framework.slug),
                "ref_id": f"{PACKAGER}-{framework.slug}",
                "name": title,
                "description": description,
                "implementation_groups_definition": GROUPS,
                "requirement_nodes": nodes,
            }
        },
    )


def _branch(slug: str, name: str, title: str, group: str) -> dict[str, Any]:
    """A node that the site does not have. Its prefix keeps it apart from sections and items."""
    return {
        "urn": item_urn(slug, f"branch.{name}"),
        "assessable": False,
        "depth": 1,
        "name": title,
        "implementation_groups": [group],
    }


def _section(
    slug: str, section: Section, depth: int, parent: str | None = None
) -> list[dict[str, Any]]:
    group = [INCIDENTS if section.incident else STANDING_WORK]
    section_urn = item_urn(slug, f"section.{section.id}")
    head: dict[str, Any] = {"urn": section_urn, "assessable": False, "depth": depth}
    if parent:
        head["parent_urn"] = parent
    head["name"] = section.title
    if description := _paragraphs(section.intro, *map(_note, section.notes)):
        head["description"] = description
    head["implementation_groups"] = group
    return [
        head,
        *(
            {
                "urn": item_urn(slug, item.id),
                "assessable": True,
                "depth": depth + 1,
                "parent_urn": section_urn,
                "ref_id": item.id,
                "name": item.name,
                "description": _description(item),
                "annotation": _annotation(item),
                "implementation_groups": group,
            }
            for item in section.items
        ),
    ]


def _description(item: Item) -> str:
    return _paragraphs(f"Required state: {item.state}", item.detail)


def _annotation(item: Item) -> str:
    return _paragraphs(
        f"Clause: {item.cite}" if item.cite else ADVICE,
        SEVERITY.get(item.severity) if item.severity else None,
        f"[{item.name} on comply.wiki]({item.url})",
    )


def _note(note: Note) -> str:
    title = f"{note.title}. " if note.title else ""
    return f"{note.kind.capitalize()}: {title}{note.body}"


def _paragraphs(*texts: str | None) -> str:
    return "\n\n".join(text for text in texts if text)


def _crosswalk(site: Site) -> Library:
    titles = {framework.slug: framework.designation for framework in site.frameworks}
    order = {slug: index for index, slug in enumerate(titles)}
    shared: dict[tuple[str, str], dict[tuple[str, str], list[str]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for control in site.controls:
        for source, target in permutations(control.places, 2):
            if source.slug != target.slug:
                shared[source.slug, target.slug][source.item, target.item].append(
                    f"{control.label} ({source.cite} and {target.cite})"
                )
    sets = [
        {
            "urn": urn("req_mapping_set", f"{source}-to-{target}"),
            "ref_id": f"{PACKAGER}-{source}-to-{target}",
            "name": f"{titles[source]} to {titles[target]}",
            "description": "Checklist items that share a control.",
            "source_framework_urn": urn("framework", source),
            "target_framework_urn": urn("framework", target),
            "requirement_mappings": [
                {
                    "source_requirement_urn": item_urn(source, source_item),
                    "target_requirement_urn": item_urn(target, target_item),
                    # The crosswalk says that one control serves both items. It does not say that
                    # one item covers the other.
                    "relationship": "intersect",
                    "rationale": "functional",
                    "annotation": f"Shared control: {'; '.join(controls)}",
                }
                for (source_item, target_item), controls in items.items()
            ],
        }
        for (source, target), items in sorted(
            shared.items(), key=lambda entry: (order[entry[0][0]], order[entry[0][1]])
        )
    ]
    # No `dependencies`: CISO Assistant would refuse an update until all the checklists are there.
    return _library(
        CROSSWALK,
        "Shared controls between the SaaS checklists",
        "Maps the comply.wiki checklists to each other, so an audit in one starts the audit in the "
        f"next.\n\nhttps://comply.wiki/crosswalk\n\n{NOTICE}",
        {"requirement_mapping_sets": sets},
    )
