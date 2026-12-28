"""Check THIRD_PARTY_NOTICES.md against what runit installs for its users.

    python tools/notices.py --check [sbom/dist/runit-python.cdx.json]

Every runtime dependency named in pyproject.toml, and every library component
of a given SBOM, must have a "### name" section that holds its licence text in
a fenced block. When the package is installed in the running environment, the
text must match the licence file in its dist-info (whitespace ignored). Run it
in the environment tools/build_sbom.sh makes. Lines that start with "OPEN:"
are listed and do not fail the check.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_licenses  # noqa: E402

NOTICES = ROOT / "THIRD_PARTY_NOTICES.md"
PYPROJECT = ROOT / "pyproject.toml"
FENCE = "`" * 3


def norm(name: str) -> str:
    return check_licenses._norm_name(name)


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def runtime_dependencies() -> set[str]:
    """Names from [project].dependencies in pyproject.toml."""
    text = PYPROJECT.read_text(encoding="utf-8")
    block = re.search(r"^dependencies\s*=\s*\[(.*?)\]", text, re.S | re.M)
    names = set()
    for item in re.findall(r'"([^"]+)"', block.group(1) if block else ""):
        m = re.match(r"[A-Za-z0-9_.\-]+", item)
        if m:
            names.add(norm(m.group(0)))
    return names


def sbom_packages(path: Path) -> set[str]:
    bom = json.loads(path.read_text(encoding="utf-8"))
    if bom.get("bomFormat") != "CycloneDX" or bom.get("specVersion") != "1.6":
        raise ValueError(f"{path} is not CycloneDX 1.6")
    return {norm(c["name"]) for c in bom.get("components", []) if c.get("type") == "library"}


def sections(text: str) -> dict[str, str]:
    """Map package name to the text of its '### name' section."""
    found: dict[str, str] = {}
    parts = re.split(r"^### +`?([A-Za-z0-9_.\-]+)`?\s*$", text, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        found[norm(name)] = body.split("\n## ")[0]
    return found


def fenced(body: str) -> str:
    m = re.search(FENCE + r"[^\n]*\n(.*?)\n" + FENCE, body, re.S)
    return m.group(1) if m else ""


def installed_licence_text(name: str) -> str | None:
    try:
        dist = metadata.distribution(name)
    except metadata.PackageNotFoundError:
        return None
    for entry in dist.files or []:
        low = Path(str(entry)).name.lower()
        if low.startswith(("license", "licence", "copying")):
            return entry.read_text(encoding="utf-8")
    return ""


def problems(notices: str, packages: set[str]) -> list[str]:
    out = []
    docs = sections(notices)
    for name in sorted(packages):
        body = docs.get(name)
        if body is None:
            out.append(f"{name}: no '### {name}' section in THIRD_PARTY_NOTICES.md")
            continue
        text = fenced(body)
        if not text:
            out.append(f"{name}: section has no fenced licence text")
            continue
        have = installed_licence_text(name)
        if have is not None and squash(have) != squash(text):
            out.append(f"{name}: licence text differs from the installed package's licence file")
    for name in sorted(set(docs) - packages):
        out.append(f"{name}: section is not a runtime dependency or SBOM component")
    return out


def open_items(notices: str) -> list[str]:
    return [line.strip() for line in notices.splitlines() if re.match(r"\s*[*-]?\s*OPEN:", line)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", required=True)
    parser.add_argument("sbom", nargs="?", type=Path)
    args = parser.parse_args(argv)
    text = NOTICES.read_text(encoding="utf-8")
    packages = runtime_dependencies()
    if args.sbom:
        packages |= sbom_packages(args.sbom)
    found = problems(text, packages)
    for line in found:
        print(line)
    for line in open_items(text):
        print(line)
    if found:
        print("Fix THIRD_PARTY_NOTICES.md.")
        return 1
    print("THIRD_PARTY_NOTICES.md matches the runtime dependencies.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
