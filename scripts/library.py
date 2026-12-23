"""Reads the automations and their documentation; used by validate.py and build_catalog.py."""

import re
from pathlib import Path

import yaml

# The limits SSD applies when it reads this repository. An instance skips a file
# that breaks one, so a change to them in SSD must be copied here.
API_VERSION = "automation.opsmx.io/v1"
KIND = "Automation"
NAME_MIN, NAME_MAX = 3, 60
DESCRIPTION_MAX = 500
REQUESTS_MAX = 20
REQUEST_MAX_CHARS = 2000
REQUESTS_TOTAL_MAX_CHARS = 20000
PARAMETERS_MAX = 10
TAGS_MAX = 10
TAG_MAX_CHARS = 40
FILE_MAX_BYTES = 128 * 1024
IDENTITY_MAX_CHARS = 200

PLACEHOLDER = re.compile(r"\{\{(.*?)\}\}", re.DOTALL)
PARAMETER_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class NoAliasLoader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise yaml.YAMLError("aliases are not allowed")
        return super().compose_node(parent, index)


def load_yaml(text):
    return yaml.load(text, Loader=NoAliasLoader)


def identity(root, path):
    return ".".join(path.relative_to(root / "automations").with_suffix("").parts)


def docs_folder(root, path):
    return root / "docs" / path.relative_to(root / "automations").with_suffix("")


def automation_files(root):
    return sorted(p for p in (root / "automations").rglob("*") if p.is_file() or p.is_symlink())


def parameters(requests):
    found = []
    for request in requests:
        for match in PLACEHOLDER.finditer(request):
            name = match.group(1).strip()
            if name not in found:
                found.append(name)
    return found


def split_front_matter(text):
    """(front matter, body) of a README, or (None, text) if it has none."""
    match = re.match(r"---\n(.*?)\n---\n(.*)", text.replace("\r\n", "\n"), re.DOTALL)
    if not match:
        return None, text
    return load_yaml(match.group(1)), match.group(2)


def is_documented(root, path):
    folder = docs_folder(root, path)
    return (folder / "README.md").is_file() and (folder / "example-output.md").is_file()


def canonical(value, allowed):
    """The taxonomy's spelling of a value, or None. As in SSD, capitals and spacing do not count."""
    key = " ".join(str(value).split()).lower()
    return next((a for a in allowed if a.lower() == key), None)


def taxonomy(root):
    return load_yaml((Path(root) / "taxonomy.yaml").read_text(encoding="utf-8"))
