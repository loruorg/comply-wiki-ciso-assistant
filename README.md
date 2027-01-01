# comply.wiki for CISO Assistant

Libraries that put the comply.wiki checklists in [CISO Assistant](https://github.com/intuitem/ciso-assistant-community),
so you can audit your company against the practical work behind SOC 2, ISO 27001 and ten more frameworks.

CISO Assistant has the text of the official frameworks. [comply.wiki](https://comply.wiki) has the work list for a small
SaaS company: what must exist, the state it must be in, how to get there, and the clause behind it. Each item is
an assessable requirement with a link to its place on the site.

![A SOC 2 audit in CISO Assistant with the comply.wiki checklist, items with their required state and result](https://raw.githubusercontent.com/loruorg/comply-wiki-ciso-assistant/main/store/audit.png)

## Install

Download the files you need:

| Framework | File |
| --- | --- |
| SOC 2 | [comply-wiki-soc-2.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-soc-2.yaml) |
| ISO 27001 | [comply-wiki-iso-27001.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-iso-27001.yaml) |
| ISO 27701 | [comply-wiki-iso-27701.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-iso-27701.yaml) |
| HITRUST | [comply-wiki-hitrust.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-hitrust.yaml) |
| FedRAMP | [comply-wiki-fedramp.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-fedramp.yaml) |
| GDPR | [comply-wiki-gdpr.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-gdpr.yaml) |
| CCPA | [comply-wiki-ccpa.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-ccpa.yaml) |
| HIPAA | [comply-wiki-hipaa.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-hipaa.yaml) |
| PCI DSS | [comply-wiki-pci-dss.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-pci-dss.yaml) |
| EU AI Act | [comply-wiki-eu-ai-act.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-eu-ai-act.yaml) |
| DORA | [comply-wiki-dora.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-dora.yaml) |
| NIST CSF 2.0 | [comply-wiki-nist-csf.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-nist-csf.yaml) |
| Shared controls | [comply-wiki-crosswalk.yaml](https://github.com/loruorg/comply-wiki-ciso-assistant/releases/latest/download/comply-wiki-crosswalk.yaml) |

In CISO Assistant, open Catalog, Libraries as an administrator, click the button with the plus sign and upload each file.
The order does not matter.

## Use

Create an audit with the framework "SOC 2 checklist for SaaS". It starts with the standing work. To add the steps for an
incident, a failed audit or a significant change, edit the audit and add the implementation group "Incidents and
changes".

With the shared controls file, one audit gives the next one a start. Open the SOC 2 audit, choose Apply mapping, then Map
to a framework. Choose the ISO 27001 checklist and your domain, and save. An item that shares a control gets the applied
controls and evidence of your SOC 2 item, and at most the result "Partially compliant", because a shared control does
not cover the whole item. Your observations stay in the SOC 2 audit.

## Update

Upload the newer file, then click the green arrow in its row under Catalog, Libraries. Your answers stay, because each
item keeps its ID. The [release notes](https://github.com/loruorg/comply-wiki-ciso-assistant/releases) name each item that
is new, changed or removed. CISO Assistant deletes the answers of a removed item.

## Network use

The files are data, and CISO Assistant sends nothing to comply.wiki. A weekly job in this repository reads
the [public JSON](https://comply.wiki/api/frameworks.json) of the site and makes a release when the text changed.

## Develop

You need [uv](https://docs.astral.sh/uv/) and, for the last command, Docker.

```sh
uv run python -m comply_wiki_ciso
uv run python -m comply_wiki_ciso.workbooks xlsx
uv run ruff format --check
uv run ruff check
uv run mypy
uv run pytest
test/live.sh dist
```

The first command writes the libraries to `dist`. The second writes the checklists to `xlsx` as Excel files in the
[format of CISO Assistant](https://github.com/intuitem/ciso-assistant-community/tree/main/tools). The last one loads the
libraries into the newest CISO Assistant, runs an audit, maps it and updates a library. Questions go to the
[issues](https://github.com/loruorg/comply-wiki-ciso-assistant/issues) or to corrections@comply.wiki.

## Star History

<a href="https://gitdebt.com/loruorg/comply-wiki-ciso-assistant?ref=readme">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.gitdebt.com/api/repos/loruorg/comply-wiki-ciso-assistant/chart.svg?theme=dark&animate=1" />
    <img alt="Cumulative GitHub stars for loruorg/comply-wiki-ciso-assistant over time" src="https://api.gitdebt.com/api/repos/loruorg/comply-wiki-ciso-assistant/chart.svg?theme=light&animate=1" />
  </picture>
</a>

## Contributors

<a href="https://gitdebt.com/loruorg/comply-wiki-ciso-assistant?ref=readme">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.gitdebt.com/api/repos/loruorg/comply-wiki-ciso-assistant/stats/contributors.svg?theme=dark&animate=1" />
    <img alt="Everyone who has landed commits in loruorg/comply-wiki-ciso-assistant, ranked by commit count" src="https://api.gitdebt.com/api/repos/loruorg/comply-wiki-ciso-assistant/stats/contributors.svg?theme=light&animate=1" />
  </picture>
</a>

## License

The code is under the [MIT license](LICENSE). The text in the library files is under the
[terms of comply.wiki](https://comply.wiki/terms): use, copy and adapt it in your own work, client work included. It is a
reference, not legal advice, and a finished checklist does not make a company compliant or certified.
