"""Runs the built libraries through a CISO Assistant that you can throw away.

uv run test/live.py dist --url http://localhost:8000 --email EMAIL --password PASSWORD

It loads each library and gives it to the checks of the library builder, audits SOC 2, maps the
audit to ISO 27001, then updates the SOC 2 library and checks that the answers are still there.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import yaml

SOC2, ISO = "comply-wiki-soc-2.yaml", "comply-wiki-iso-27001.yaml"
CROSSWALK = "comply-wiki-crosswalk.yaml"
ANSWERS = {
    "sso-mfa": {"result": "compliant", "status": "done", "observation": "SSO for all apps."},
    "risk-assessment": {
        "result": "compliant",
        "status": "done",
        "observation": "Reviewed with the owners.",
    },
    "access-reviews": {"result": "non_compliant", "status": "to_do"},
}


class Api:
    def __init__(self, url: str, email: str, password: str) -> None:
        self.url = f"{url.rstrip('/')}/api"
        self.token = ""
        session = self.post("_allauth/app/v1/auth/login", {"email": email, "password": password})
        self.token = session["meta"]["access_token"]

    def get(self, path: str, **query: str) -> Any:  # noqa: ANN401 - JSON
        return self._send("GET", f"{path}?{urlencode(query)}" if query else path)

    def post(self, path: str, body: dict[str, Any]) -> Any:  # noqa: ANN401 - JSON
        return self._send("POST", path, json.dumps(body).encode())

    def patch(self, path: str, body: dict[str, Any]) -> Any:  # noqa: ANN401 - JSON
        return self._send("PATCH", path, json.dumps(body).encode())

    def upload(self, name: str, text: str) -> Any:  # noqa: ANN401 - JSON
        disposition = {"Content-Disposition": f"attachment; filename={name}"}
        return self._send("POST", "stored-libraries/upload/", text.encode(), disposition)

    def draft(self, name: str, text: str) -> str:
        """Imports a file in the library builder, whose checks are stricter than an upload."""
        boundary = "comply-wiki-boundary"
        body = (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
            f'filename="{name}"\r\nContent-Type: application/yaml\r\n\r\n'
            f"{text}\r\n--{boundary}--\r\n"
        )
        headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
        return str(self._send("POST", "library-drafts/import-yaml/", body.encode(), headers)["id"])

    def one(self, path: str, **query: str) -> Any:  # noqa: ANN401 - JSON
        results = self.get(path, **query)["results"]
        if len(results) != 1:
            sys.exit(f"::error::{len(results)} results in {path} for {query}")
        return results[0]

    def _send(
        self,
        method: str,
        path: str,
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> Any:  # noqa: ANN401 - JSON
        request = urllib.request.Request(f"{self.url}/{path}", body, method=method)
        for key, value in ({"Content-Type": "application/json"} | (headers or {})).items():
            request.add_header(key, value)
        if self.token:
            request.add_header("Authorization", f"Token {self.token}")
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return json.loads(response.read() or b"null")
        except urllib.error.HTTPError as error:
            sys.exit(f"::error::{method} {path}: {error.code} {error.read().decode()[:500]}")


def check(ok: bool, what: str) -> None:
    if not ok:
        sys.exit(f"::error::{what}")
    print(f"ok: {what}")


def dump(library: dict[str, Any]) -> str:
    return yaml.safe_dump(library, allow_unicode=True, sort_keys=False)


def urns(libraries: dict[str, dict[str, Any]]) -> list[str]:
    return [library["urn"] for library in libraries.values()]


def loaded(api: Api, library: dict[str, Any]) -> Any:  # noqa: ANN401 - JSON
    return api.one("loaded-libraries/", urn=library["urn"])


def load(api: Api, text: str) -> None:
    library = yaml.safe_load(text)
    api.upload(f"{library['ref_id']}.yaml", text)
    version = loaded(api, library)["version"]
    check(version == library["version"], f"{library['ref_id']} is loaded")


def update(api: Api, library: dict[str, Any]) -> None:
    api.upload(f"{library['ref_id']}.yaml", dump(library))
    old = loaded(api, library)
    check(old["version"] < library["version"], f"{library['ref_id']}: the upload waits")
    api.get(f"loaded-libraries/{old['id']}/update/")
    version = loaded(api, library)["version"]
    check(version == library["version"], f"{library['ref_id']}: the update is applied")


def validate(api: Api, name: str, library: dict[str, Any]) -> None:
    draft = api.draft(name, dump(library))
    errors = api.get(f"library-drafts/{draft}/validate/")["errors"]
    check(not errors, f"the library builder finds no error in {name} {errors[:3] or ''}")


def items(library: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        node for node in library["objects"]["framework"]["requirement_nodes"] if node["assessable"]
    ]


def answers(api: Api, audit: str) -> dict[str, dict[str, Any]]:
    """The assessments of the items in an audit, by the end of their URN."""
    found = api.get("requirement-assessments/", compliance_assessment=audit, limit="500")["results"]
    details = [api.get(f"requirement-assessments/{entry['id']}/") for entry in found]
    return {
        entry["requirement"]["urn"].rsplit(":", 1)[1]: entry
        for entry in details
        if entry["assessable"]
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("--url", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    options = parser.parse_args()

    texts = {path.name: path.read_text(encoding="utf-8") for path in options.dist.glob("*.yaml")}
    libraries = {name: yaml.safe_load(text) for name, text in texts.items()}
    api = Api(options.url, options.email, options.password)

    # The crosswalk first, and its update without any checklist: a user has some of them only.
    crosswalk = libraries.pop(CROSSWALK)
    load(api, texts[CROSSWALK])
    update(api, crosswalk | {"version": crosswalk["version"] + 1})

    for name in libraries:
        load(api, texts[name])
    for name, library in libraries.items():
        validate(api, name, library)
    # The builder wants dependencies. The file has none, because an update would then need them all.
    validate(api, CROSSWALK, crosswalk | {"dependencies": urns(libraries)})

    folder = api.post("folders/", {"name": "comply.wiki test"})["id"]
    perimeter = api.post("perimeters/", {"name": "SaaS", "folder": folder})["id"]

    def audit(name: str, **more: str) -> str:
        ref_id = libraries[name]["objects"]["framework"]["ref_id"]
        frameworks = api.get("frameworks/", limit="500")["results"]
        created = api.post(
            "compliance-assessments/",
            {
                "name": libraries[name]["name"],
                "folder": folder,
                "perimeter": perimeter,
                "framework": next(entry["id"] for entry in frameworks if entry["ref_id"] == ref_id),
                "selected_implementation_groups": ["checklist"],
                **more,
            },
        )
        return str(created["id"])

    soc2 = audit(SOC2)
    before = answers(api, soc2)
    check(len(before) == len(items(libraries[SOC2])), "the SOC 2 audit has every item")
    for item, answer in ANSWERS.items():
        api.patch(f"requirement-assessments/{before[item]['id']}/", answer)

    control = api.post("applied-controls/", {"name": "Risk register", "folder": folder})["id"]
    risk = f"requirement-assessments/{before['risk-assessment']['id']}/"
    api.patch(risk, {"applied_controls": [control]})

    mapped = answers(api, audit(ISO, baseline=soc2))["risk-results"]
    check(mapped["result"] == "partially_compliant", "a shared control gives a partial result")
    controls = [entry["id"] for entry in mapped["applied_controls"]]
    check(controls == [control], "the applied control came over to ISO 27001")
    check(not mapped["observation"], "the observation stays in the SOC 2 audit")

    newer = yaml.safe_load(texts[SOC2])
    newer["version"] += 1
    newer["publication_date"] += timedelta(days=7)
    nodes = newer["objects"]["framework"]["requirement_nodes"]
    changed = next(node for node in nodes if node.get("ref_id") == "sso-mfa")
    changed["description"] = "Required state: A newer text"
    position = nodes.index(changed)
    base = newer["objects"]["framework"]["urn"].replace(":framework:", ":req_node:")
    nodes.insert(position, changed | {"urn": f"{base}:new-item", "ref_id": "new-item"})
    update(api, newer)

    after = answers(api, soc2)
    check(after.keys() == before.keys() | {"new-item"}, "the audit has the new item")
    text = after["sso-mfa"]["requirement"]["description"]
    check(text == changed["description"], "the audit shows the new text")
    for item, answer in ANSWERS.items():
        kept = {key: after[item][key] for key in answer}
        check(kept == answer, f"the answer to {item} is still there")


if __name__ == "__main__":
    main()
