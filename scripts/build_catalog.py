"""Builds the catalog site. Usage: python scripts/build_catalog.py <output folder>"""

import os
import sys
from html import escape
from pathlib import Path

from markdown_it import MarkdownIt

import library as lib

SOURCE = "https://github.com/" + os.environ.get("GITHUB_REPOSITORY", "OpsMx/ssd-automations") + "/blob/main/"
# Raw HTML in a contributor's Markdown is shown as text, never run.
MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable("table").disable("image")
VIEWS = (("index", "All", None), ("use-case", "By use case", "useCases"),
         ("persona", "By persona", "personas"), ("function", "By function", "functions"))
STYLE = """body{font:16px/1.5 system-ui,sans-serif;max-width:60rem;margin:auto;padding:1rem}
nav a{margin-right:1rem}li{margin:.5rem 0}pre{background:#f4f4f4;padding:1rem;white-space:pre-wrap}
table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:.3rem .6rem}
.badge{font-size:.75rem;background:#dff0d8;border-radius:.3rem;padding:.1rem .4rem}"""


def load(root):
    items = []
    allowed = lib.taxonomy(root)

    def spelled(kind, values):
        return list(dict.fromkeys(lib.canonical(v, allowed[kind]) or v for v in values))

    for path in lib.automation_files(root):
        item = lib.load_yaml(path.read_text(encoding="utf-8"))
        folder = lib.docs_folder(root, path)
        meta, body = {}, ""
        if (folder / "README.md").is_file():
            meta, body = lib.split_front_matter((folder / "README.md").read_text(encoding="utf-8"))
        output = folder / "example-output.md"
        item.update(
            identity=lib.identity(root, path),
            source=path.relative_to(root).as_posix(),
            documented=lib.is_documented(root, path),
            meta=meta or {},
            body=body,
            output=output.read_text(encoding="utf-8") if output.is_file() else "",
            personas=spelled("personas", item["personas"]),
            functions=spelled("functions", item["functions"]),
            useCases=spelled("useCases", (meta or {}).get("useCases") or []),
        )
        items.append(item)
    return sorted(items, key=lambda i: (not i["documented"], i["name"].lower()))


def page(title, content, up=""):
    nav = "".join(f'<a href="{up}{name}.html">{label}</a>' for name, label, _ in VIEWS)
    return (f'<!doctype html><html lang="en"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{escape(title)} - SSD Automations</title><style>{STYLE}</style>"
            f"<nav>{nav}</nav><h1>{escape(title)}</h1>{content}</html>")


def listing(items):
    rows = []
    for item in items:
        badge = ' <span class="badge">Documented</span>' if item["documented"] else ""
        rows.append(f'<li><a href="a/{escape(item["identity"])}.html">{escape(item["name"])}</a>{badge}'
                    f'<br>{escape(item["description"])}</li>')
    return f"<ul>{''.join(rows)}</ul>"


def grouped(items, key, values):
    sections = []
    for value in values:
        matching = [i for i in items if value in i[key]]
        if matching:
            sections.append(f"<h2>{escape(value)}</h2>{listing(matching)}")
    rest = [i for i in items if not set(i[key]) & set(values)]
    if rest:
        sections.append(f"<h2>Not yet classified</h2>{listing(rest)}")
    return "".join(sections)


def detail(item):
    meta = item["meta"]
    facts = [("Identity", item["identity"]), ("Personas", ", ".join(item["personas"])),
             ("Functions", ", ".join(item["functions"])), ("Use cases", ", ".join(item["useCases"])),
             ("Parameters", ", ".join(lib.parameters(item["requests"])))]
    if meta:
        facts += [("Changes data", "Yes" if meta.get("changesData") else "No"),
                  ("Author", str(meta.get("author", ""))), ("Tested on", str(meta.get("testedOn", "")))]
    content = f'<p>{escape(item["description"])}</p><ul>'
    content += "".join(f"<li><b>{k}:</b> {escape(v)}</li>" for k, v in facts if v)
    content += "</ul>"
    if str(meta.get("video") or "").startswith("https://"):
        content += f'<p><a href="{escape(meta["video"])}">Watch the demonstration</a></p>'
    content += "<h2>Requests</h2><ol>" + "".join(f"<li>{escape(r)}</li>" for r in item["requests"]) + "</ol>"
    content += "<h2>Install</h2><p>In SSD, open the <b>Marketplace</b> tab and pick this automation. "
    content += f'<a href="{SOURCE}{escape(item["source"])}">View the source</a>.</p>'
    content += MARKDOWN.render(item["body"])
    if item["output"]:
        content += "<h2>Example output</h2>" + MARKDOWN.render(item["output"])
    return content


def build(root, out):
    items = load(root)
    allowed = lib.taxonomy(root)
    (out / "a").mkdir(parents=True, exist_ok=True)
    for name, label, key in VIEWS:
        content = grouped(items, key, allowed[key]) if key else listing(items)
        (out / f"{name}.html").write_text(page(label, content), encoding="utf-8")
    for item in items:
        (out / "a" / f'{item["identity"]}.html').write_text(page(item["name"], detail(item), "../"), encoding="utf-8")
    return len(items)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    count = build(Path(__file__).resolve().parent.parent, Path(sys.argv[1]))
    print(f"Built the catalog of {count} automations.")
