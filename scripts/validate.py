"""Checks a submission. Usage: python scripts/validate.py [--base <git ref>]"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

import library as lib

YAML_KEYS = {"apiVersion", "kind", "name", "description", "functions", "personas", "requests"}
README_KEYS = {"useCases", "changesData", "author", "testedOn", "video"}
SECTIONS = ("When to use it", "Before you start", "What you get", "Limits")
PATH_PART = re.compile(r"[A-Za-z0-9_-]+")

# Likely secrets and internal details. A hit is for the author to remove.
PRIVATE = {
    "a private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "an AWS access key": r"\b(AKIA|ASIA)[0-9A-Z]{16}\b",
    "a GitHub token": r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})",
    "a Slack token": r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    "a token (JWT)": r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    "a password or key value": r"(?i)\b(password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*['\"]?[A-Za-z0-9+/_\-]{12,}",
    "an email address": r"\b[A-Za-z0-9._%+-]+@(?!example\.(com|org)\b)[A-Za-z0-9-]+\.[A-Za-z]{2,}\b",
    "a private IP address": r"\b(10\.\d{1,3}|192\.168|172\.(1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b",
    "an internal hostname": r"(?i)\b[a-z0-9-]+(\.[a-z0-9-]+)*\.(internal|corp|intranet|cluster\.local|aig\.opsmx\.org)\b",
    "a 12-digit account ID": r"(?<![\w.-])\d{12}(?![\w.-])",
}
MEDIA = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".zip", ".gz", ".tar"}
ASSET_MAX_BYTES = 500 * 1024


def check_automation(root, path, allowed):
    errors = []
    relative = path.relative_to(root / "automations")
    if path.is_symlink():
        return ["must be a file, not a link"]
    if path.suffix != ".yaml":
        return ["only .yaml files belong under automations/; documentation goes under docs/"]
    if not all(PATH_PART.fullmatch(part) for part in relative.with_suffix("").parts):
        errors.append("folder and file names may use only letters, digits, - and _")
    if len(lib.identity(root, path)) > lib.IDENTITY_MAX_CHARS:
        errors.append(f"the path is longer than {lib.IDENTITY_MAX_CHARS} characters")
    if path.stat().st_size > lib.FILE_MAX_BYTES:
        return errors + ["the file is too large"]
    try:
        doc = lib.load_yaml(path.read_text(encoding="utf-8"))
    except Exception as error:
        return errors + [f"not YAML that can be read: {error}"]
    if not isinstance(doc, dict):
        return errors + ["the file must be a mapping of fields"]

    for key in sorted(set(map(str, doc)) - YAML_KEYS):
        errors.append(f"unknown field '{key}'")
    if doc.get("apiVersion") != lib.API_VERSION:
        errors.append(f"apiVersion must be {lib.API_VERSION}")
    if doc.get("kind") != lib.KIND:
        errors.append(f"kind must be {lib.KIND}")

    name = doc.get("name")
    if not isinstance(name, str) or name != name.strip() or not lib.NAME_MIN <= len(name) <= lib.NAME_MAX:
        errors.append(f"name must be {lib.NAME_MIN} to {lib.NAME_MAX} characters, with no space at either end")
    description = doc.get("description")
    if not isinstance(description, str) or not description.strip() or len(description) > lib.DESCRIPTION_MAX:
        errors.append(f"description is required, at most {lib.DESCRIPTION_MAX} characters")

    for kind in ("functions", "personas"):
        values = doc.get(kind)
        if not isinstance(values, list) or not values or not all(isinstance(v, str) for v in values):
            errors.append(f"{kind} must list at least one value from taxonomy.yaml")
            continue
        if len(values) > lib.TAGS_MAX:
            errors.append(f"at most {lib.TAGS_MAX} {kind}")
        for value in values:
            if not lib.canonical(value, allowed[kind]):
                errors.append(f"'{value}' is not in taxonomy.yaml under {kind}")

    requests = doc.get("requests")
    if (
        not isinstance(requests, list)
        or not 1 <= len(requests) <= lib.REQUESTS_MAX
        or not all(isinstance(r, str) and r.strip() for r in requests)
    ):
        return errors + [f"requests must be a list of 1 to {lib.REQUESTS_MAX} non-blank texts"]
    if any(len(r) > lib.REQUEST_MAX_CHARS for r in requests):
        errors.append(f"a request is longer than {lib.REQUEST_MAX_CHARS} characters")
    if sum(map(len, requests)) > lib.REQUESTS_TOTAL_MAX_CHARS:
        errors.append(f"the requests together are longer than {lib.REQUESTS_TOTAL_MAX_CHARS} characters")
    for request in requests:
        for match in lib.PLACEHOLDER.finditer(request):
            if not lib.PARAMETER_NAME.fullmatch(match.group(1).strip()):
                errors.append(f"{match.group(0)} is not a valid parameter")
        if "{{" in lib.PLACEHOLDER.sub("", request):
            errors.append("a {{ is never closed with }}")
    if len(lib.parameters(requests)) > lib.PARAMETERS_MAX:
        errors.append(f"at most {lib.PARAMETERS_MAX} parameters")
    return errors


def check_readme(readme, automation, allowed):
    try:
        meta, body = lib.split_front_matter(readme.read_text(encoding="utf-8"))
    except Exception as error:
        return [f"the front matter cannot be read: {error}"]
    if not isinstance(meta, dict):
        return ["must start with the front matter block from templates/README.md"]
    errors = [f"unknown front matter field '{key}'" for key in sorted(set(map(str, meta)) - README_KEYS)]
    use_cases = meta.get("useCases")
    if not isinstance(use_cases, list) or not use_cases:
        errors.append("useCases must list at least one value from taxonomy.yaml")
    else:
        errors += [f"'{v}' is not in taxonomy.yaml under useCases" for v in use_cases if not lib.canonical(v, allowed["useCases"])]
    if not isinstance(meta.get("changesData"), bool):
        errors.append("changesData must be true or false")
    for key in ("author", "testedOn"):
        if not str(meta.get(key) or "").strip():
            errors.append(f"{key} is required")
    video = meta.get("video")
    if video and not str(video).startswith("https://"):
        errors.append("video must be an https link")

    headings = re.findall(r"^## +(.+?)\s*$", body, re.MULTILINE)
    errors += [f"the section '## {s}' is missing" for s in SECTIONS if s not in headings]
    requests = automation.get("requests") if isinstance(automation, dict) else None
    if isinstance(requests, list) and all(isinstance(r, str) for r in requests):
        errors += [f"the parameter `{p}` is not explained" for p in lib.parameters(requests) if f"`{p}`" not in body]
    return errors


def check_docs(root, allowed):
    problems = []
    docs = root / "docs"
    for path in sorted(docs.rglob("*")) if docs.is_dir() else []:
        if path.is_dir():
            continue
        where = path.relative_to(root)
        source = root / "automations" / path.parent.relative_to(docs).with_suffix(".yaml")
        if path.is_symlink():
            problems.append((where, "must be a file, not a link"))
        elif not source.is_file():
            problems.append((where, "no automation matches this folder: docs/<path>/ goes with automations/<path>.yaml"))
        elif path.name == "README.md":
            try:
                automation = lib.load_yaml(source.read_text(encoding="utf-8"))
            except Exception:
                automation = None
            problems += [(where, e) for e in check_readme(path, automation, allowed)]
    return problems


def check_content(root):
    """Secrets, internal details, leftover template text and oversized files."""
    problems = []
    for folder in ("automations", "docs"):
        for path in sorted((root / folder).rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            where = path.relative_to(root)
            if path.suffix.lower() in MEDIA:
                problems.append((where, "videos and archives are not stored here; link to the video in the README"))
                continue
            if path.stat().st_size > ASSET_MAX_BYTES:
                problems.append((where, "larger than 500 KB; SSD downloads the whole repository on every sync"))
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for what, pattern in PRIVATE.items():
                match = re.search(pattern, text)
                if match:
                    line = text.count("\n", 0, match.start()) + 1
                    problems.append((where, f"line {line} looks like {what}"))
            if folder == "docs" and re.search(r"\bTODO\b|SSD release you ran it on|your-github-login", text):
                problems.append((where, "still has placeholder text from the template"))
    return problems


def check_moves(root, base):
    """A published path is the automation's identity, so it must not go away."""
    diff = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-status", "--no-renames", "-z", f"{base}...HEAD", "--", "automations"],
        capture_output=True, text=True, check=True,
    ).stdout.split("\0")
    return [
        (Path(path), "was removed or renamed. Installed copies would be marked Withdrawn; "
                     "only a maintainer may decide to do that")
        for status, path in zip(diff[::2], diff[1::2])
        if status == "D"
    ]


def validate(root, base=None):
    allowed = lib.taxonomy(root)
    problems = []
    for path in lib.automation_files(root):
        problems += [(path.relative_to(root), e) for e in check_automation(root, path, allowed)]
    problems += check_docs(root, allowed)
    problems += check_content(root)
    if base:
        problems += check_moves(root, base)
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="git ref to compare with, to catch removed or renamed files")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    problems = validate(root, args.base)
    for where, message in problems:
        print(f"::error file={where}::{where}: {message}")
    print(f"{len(problems)} problem(s) found." if problems else "All checks passed.")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
