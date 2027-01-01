import re
from typing import Any

import pytest
from site_data import load

from comply_wiki_ciso.libraries import Library, build_libraries
from comply_wiki_ciso.site import read_site

# The pattern that CISO Assistant checks a library URN with.
URN = re.compile(
    r"^urn:([a-zA-Z0-9_-]+):([a-zA-Z0-9_-]+):([a-zA-Z0-9_-]+)(?::([a-zA-Z0-9_-]+))?"
    r":([0-9A-Za-z\[\]\(\)\-\._:]+)$"
)


@pytest.fixture
def libraries() -> dict[str, Library]:
    return build_libraries(read_site(load))


def nodes(library: Library) -> dict[str, dict[str, Any]]:
    return {
        node["urn"].removeprefix("urn:comply-wiki:risk:req_node:"): node
        for node in library["objects"]["framework"]["requirement_nodes"]
    }


def test_one_file_for_each_framework_and_one_for_the_crosswalk(
    libraries: dict[str, Library],
) -> None:
    assert list(libraries) == [
        "comply-wiki-alpha.yaml",
        "comply-wiki-beta.yaml",
        "comply-wiki-crosswalk.yaml",
    ]
    for library in libraries.values():
        assert URN.match(library["urn"])
        assert "https://comply.wiki/terms" in library["copyright"]


def test_an_item_is_an_assessable_requirement(libraries: dict[str, Library]) -> None:
    assert nodes(libraries["comply-wiki-alpha.yaml"])["alpha:mfa"] == {
        "urn": "urn:comply-wiki:risk:req_node:alpha:mfa",
        "assessable": True,
        "depth": 2,
        "parent_urn": "urn:comply-wiki:risk:req_node:alpha:section.access",
        "ref_id": "mfa",
        "name": "Sign-in with MFA",
        "description": "Required state: Enforced\n\nSee [the guide](https://comply.wiki/alpha).",
        "annotation": "Clause: A1.1\n\nWarning: legal or financial exposure\n\n"
        "[Sign-in with MFA on comply.wiki](https://comply.wiki/alpha#alpha--mfa)",
        "implementation_groups": ["checklist"],
    }


def test_an_item_without_a_clause_says_that_it_is_advice(libraries: dict[str, Library]) -> None:
    alpha = nodes(libraries["comply-wiki-alpha.yaml"])
    assert alpha["alpha:access"]["annotation"] == (
        "Advice from comply.wiki. No clause is behind this item.\n\n"
        "[Access list on comply.wiki](https://comply.wiki/alpha#alpha--access)"
    )


def test_incident_steps_have_their_own_branch_and_group(libraries: dict[str, Library]) -> None:
    alpha = nodes(libraries["comply-wiki-alpha.yaml"])
    branch = alpha["alpha:branch.incident"]
    breach = alpha["alpha:section.breach"]
    step = alpha["alpha:tell-buyers"]
    assert [node["depth"] for node in (branch, breach, step)] == [1, 2, 3]
    assert (breach["parent_urn"], step["parent_urn"]) == (branch["urn"], breach["urn"])
    assert step["implementation_groups"] == ["incident"]
    assert "beta:branch.incident" not in nodes(libraries["comply-wiki-beta.yaml"])


def test_notes_are_in_the_text_that_the_audit_tree_shows(libraries: dict[str, Library]) -> None:
    library = libraries["comply-wiki-alpha.yaml"]
    alpha = nodes(library)
    assert alpha["alpha:section.access"]["description"] == (
        "Do this first.\n\nNote: Skip this for test accounts."
    )
    scope = library["objects"]["framework"]["requirement_nodes"][0]
    assert scope == {
        "urn": "urn:comply-wiki:risk:req_node:alpha:branch.scope",
        "assessable": False,
        "depth": 1,
        "name": "Scope",
        "implementation_groups": ["checklist"],
        "description": "Warning: Resellers count too. Alpha 1 binds them.",
    }
    assert "beta:branch.scope" not in nodes(libraries["comply-wiki-beta.yaml"])
    assert "description" not in alpha["alpha:section.breach"]


def test_a_section_and_an_item_with_one_id_stay_apart(libraries: dict[str, Library]) -> None:
    alpha = nodes(libraries["comply-wiki-alpha.yaml"])
    assert {"alpha:access", "alpha:section.access"} <= alpha.keys()
    assert len(alpha) == len(
        libraries["comply-wiki-alpha.yaml"]["objects"]["framework"]["requirement_nodes"]
    )


def test_the_crosswalk_maps_both_ways_and_names_each_shared_control(
    libraries: dict[str, Library],
) -> None:
    library = libraries["comply-wiki-crosswalk.yaml"]
    there, back = library["objects"]["requirement_mapping_sets"]
    assert there["source_framework_urn"] == "urn:comply-wiki:risk:framework:alpha"
    assert there["target_framework_urn"] == "urn:comply-wiki:risk:framework:beta"
    assert there["requirement_mappings"] == [
        {
            "source_requirement_urn": "urn:comply-wiki:risk:req_node:alpha:mfa",
            "target_requirement_urn": "urn:comply-wiki:risk:req_node:beta:all-controls",
            "relationship": "intersect",
            "rationale": "functional",
            "annotation": "Shared control: MFA (A1.1 and Art. 5); SSO (A1.2 and Art. 6)",
        }
    ]
    assert back["requirement_mappings"][0]["source_requirement_urn"].endswith("beta:all-controls")
    assert "dependencies" not in library
