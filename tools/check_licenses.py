"""Allow-list licence check for installed Python packages.

Scope: Python package metadata of the packages runit installs for its users
(psutil and plotext). It does not look inside wheels; packages known to
bundle another project's shared libraries (a *.libs or *.dylibs folder in the
RECORD) must be named in THIRD_PARTY_NOTICES.md.

Run it in an environment that holds only the runtime dependencies from
pyproject.toml, not runit itself and not the build or SBOM tools.
tools/build_sbom.sh and the CI "licences" job make that environment:

    python tools/check_licenses.py

Policy (McIndi, approved 2026-12-23). Accepted without review: MIT, MIT-0,
BSD-2-Clause, BSD-3-Clause, ISC, Zlib, 0BSD, Unlicense, CC0-1.0, Apache-2.0,
PSF, HPND, ZPL-2.1, TCL, BlueOak-1.0.0, OLDAP-2.8. LGPL, MPL-2.0, dual licences with an option outside this
list, CC BY and packages with no licence metadata need a REVIEWED_PACKAGES
entry for the exact version, with the reason. A wheel that bundles another
project's shared libraries needs a section in THIRD_PARTY_NOTICES.md listing
each library and its licence, and an entry only if a bundled licence is itself
outside the list. GPL, AGPL, SSPL, EUPL, CC BY-SA/NC/ND and
non-commercial terms stay blocked.

Rules. A package passes only if it has at least one usable declaration and
every usable declaration is accepted.

* Declarations: License-Expression, a short License field, and each
  "License ::" classifier, read with importlib.metadata. Each is judged alone.
  A GPL classifier fails even if the License-Expression is permissive.
* Normalise first: whitespace and folded lines collapse to single spaces.
* Accepted: the whole declaration is one entry of ALLOWED (known permissive
  identifiers and their usual PyPI spellings), or an SPDX expression
  where every AND operand and every OR option is accepted. So
  "Apache-2.0 OR BSD-3-Clause" passes, and "MIT OR GPL-3.0-only" fails until a
  REVIEWED_PACKAGES entry names the licence chosen.
* In an expression, a leaf that is not allowed must still look like one plain
  SPDX id. A leaf with spaces, ";", "/" or "," is malformed and fails.
* Everything else fails closed: GPL or AGPL outside an accepted OR, WITH
  exceptions, LicenseRef-*, UNKNOWN, semicolons, slashes, commas, unbalanced
  or empty expressions.
* Not usable, so ignored: UNKNOWN or empty fields, empty classifiers and the
  bare "License :: OSI Approved".
* A legacy License field over 200 characters is licence prose. It is never
  accepted by itself, and no prose scan can accept it. The package then needs
  a License-Expression or an allowed classifier that passes, or it fails and
  must be reviewed by hand (REVIEWED_PACKAGES). The prose also fails the
  package if it mentions GPL or AGPL, so permissive text plus a GPL paragraph
  fails.
* A package with no usable declaration fails.
* AND and OR count only as separate uppercase words. "Foo-AND" is one id.
* To accept a package after a manual check, add (lower-case name, exact
  version): "reason" to REVIEWED_PACKAGES. A new version needs a new entry.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from importlib import metadata

_SPDX = [
    "MIT", "MIT-0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Apache-2.0",
    "PSF-2.0", "Zlib", "Unlicense", "0BSD", "Python-2.0", "HPND", "ZPL-2.1",
    "TCL", "BlueOak-1.0.0", "OLDAP-2.8",
    "CC0-1.0", "CNRI-Python",
]
_LEGACY = [
    "MIT License", "BSD", "BSD License", "BSD 2-Clause", "BSD 3-Clause",
    "BSD 2-Clause License", "BSD 3-Clause License", "New BSD License",
    "Simplified BSD License", "Apache 2.0", "Apache License 2.0",
    "Apache License, Version 2.0", "Apache Software License", "Apache-2",
    "ISC License", "ISC License (ISCL)", "PSF", "Python Software Foundation License",
    "zlib/libpng License",
    "The Unlicense (Unlicense)", "Public Domain", "Zope Public License", "Historical Permission Notice and Disclaimer (HPND)",
]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


ALLOWED = {_norm(x).casefold() for x in _SPDX + _LEGACY}

# Packages accepted after a manual check. Key: (lower-case name, exact
# version). Value: the reason, including what was checked.
REVIEWED_PACKAGES: dict[tuple[str, str], str] = {}

# Packages that bundle another project's code without a *.libs folder in the
# RECORD (static linking). They must be named in THIRD_PARTY_NOTICES.md too.
KNOWN_BUNDLES: set[str] = set()

_WORD = re.compile(r"\(|\)|[^\s()]+")


def _tokenize(text: str) -> list[str]:
    """Split into "(", ")", "AND", "OR" and leaves. AND and OR count only as
    whole uppercase words, so an id such as "Foo-AND" or "Foo-OR" stays one
    leaf. Adjacent non-operator words join into one leaf."""
    tokens: list[str] = []
    for word in _WORD.findall(text):
        if word in ("(", ")", "AND", "OR"):
            tokens.append(word)
        elif tokens and tokens[-1] not in ("(", ")", "AND", "OR"):
            tokens[-1] += " " + word
        else:
            tokens.append(word)
    return tokens
_GPL = re.compile(r"(?<![A-Za-z])A?GPL|GNU General Public|GNU Affero", re.IGNORECASE)
_LGPL_NAMES = re.compile(
    r"GNU\s+(?:Library\s+or\s+)?(?:Lesser|Library)\s+General\s+Public"
    r"|(?:Library\s+or\s+)?Lesser\s+General\s+Public|LGPL[\w.+-]*",
    re.IGNORECASE,
)


class _Bad(ValueError):
    pass


_SPDX_ID = re.compile(r"[A-Za-z0-9.+-]+")


def _leaf(text: str) -> bool:
    """True for an allowed leaf. A leaf that is neither allowed nor shaped like
    a plain SPDX id (spaces, ";", "/", "," inside) is malformed: reject the
    whole declaration, even inside an OR."""
    text = text.strip()
    if text.casefold() in ALLOWED:
        return True
    if not _SPDX_ID.fullmatch(text):
        raise _Bad(f"malformed leaf {text!r}")
    return False


def _or(tokens, pos):
    ok, pos = _and(tokens, pos)
    while pos < len(tokens) and tokens[pos] == "OR":
        right, pos = _and(tokens, pos + 1)
        ok = ok and right
    return ok, pos


def _and(tokens, pos):
    ok, pos = _primary(tokens, pos)
    while pos < len(tokens) and tokens[pos] == "AND":
        right, pos = _primary(tokens, pos + 1)
        ok = ok and right
    return ok, pos


def _primary(tokens, pos):
    if pos >= len(tokens):
        raise _Bad("unexpected end")
    token = tokens[pos]
    if token == "(":
        ok, pos = _or(tokens, pos + 1)
        if pos >= len(tokens) or tokens[pos] != ")":
            raise _Bad("missing )")
        return ok, pos + 1
    if token in (")", "AND", "OR"):
        raise _Bad(f"unexpected {token}")
    return _leaf(token), pos + 1


def accepted(declaration: str) -> bool:
    """True when the declaration meets the allow rule in the module docstring."""
    text = _norm(declaration)
    if not text:
        return False
    if text.casefold() in ALLOWED:  # one known identifier or spelling
        return True
    tokens = _tokenize(text)
    try:
        ok, pos = _or(tokens, 0)
        if pos != len(tokens):
            raise _Bad("trailing tokens")
    except _Bad:
        return False
    return ok


def declarations(dist: metadata.Distribution) -> tuple[list[str], list[str]]:
    """Return (usable declarations, licence texts to scan for GPL)."""
    meta = dist.metadata
    usable: list[str] = []
    texts: list[str] = []
    for key in ("License-Expression", "License"):
        value = _norm(meta.get(key) or "")
        if not value or value.upper() in {"UNKNOWN", "NONE"}:
            continue
        if key == "License" and len(value) > 200:
            texts.append(value)
        else:
            usable.append(value)
    for classifier in meta.get_all("Classifier") or []:
        if not classifier.startswith("License ::"):
            continue
        parts = [p.strip() for p in classifier.split("::")]
        last = parts[-1]
        if not last or last in {"License", "OSI Approved"}:
            continue  # empty or generic: says nothing about the licence
        usable.append(last)
    return usable, texts


def _norm_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def bundles_libraries(dist) -> bool:
    """True when the RECORD lists a *.libs or *.dylibs folder at any depth,
    which auditwheel, delocate and delvewheel create for shared libraries from
    other projects. Every folder component counts, not only the first."""
    for entry in dist.files or []:
        folders = str(entry).replace("\\", "/").split("/")[:-1]
        if any(part.endswith((".libs", ".dylibs")) for part in folders):
            return True
    return False


def notices_sections(text: str) -> set[str]:
    """Package names that have a heading in THIRD_PARTY_NOTICES.md."""
    names = set()
    for line in text.splitlines():
        m = re.match(r"#{2,4}\s+`?([A-Za-z0-9_.\-]+)`?\s*$", line)
        if m:
            names.add(_norm_name(m.group(1)))
    return names


def check_distributions(dists, notices_text: str = "") -> list[str]:
    """Return one problem line per failing package."""
    problems = []
    documented = notices_sections(notices_text)
    for dist in dists:
        name = dist.metadata.get("Name") or ""
        if not name:
            continue
        version = dist.version or ""
        if (bundles_libraries(dist) or _norm_name(name) in KNOWN_BUNDLES) \
                and _norm_name(name) not in documented:
            problems.append(
                f"{name} {version}: bundles other projects' libraries; add a "
                f"'### {name}' section to THIRD_PARTY_NOTICES.md that lists "
                "each library and its licence")
        if (name.lower(), version) in REVIEWED_PACKAGES:
            continue
        label = f"{name} {version}"
        usable, texts = declarations(dist)
        bad = [d for d in usable if not accepted(d)]
        bad += [t[:60] + "..." for t in texts if _GPL.search(_LGPL_NAMES.sub(" ", t))]
        if not usable:
            why = (
                "only a long legacy License text, which is not accepted"
                if texts else "no usable licence declaration"
            )
            problems.append(f"{label}: {why}; fix the metadata or review it in REVIEWED_PACKAGES")
        for decl in bad:
            problems.append(f"{label}: licence not accepted ({decl[:80]!r})")
    return sorted(set(problems))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Accept installed Python packages only if every licence declaration "
            "is a known permissive licence or the package is reviewed. Fails "
            "closed. Does not look inside wheels."
        ),
        epilog=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    root = Path(__file__).resolve().parents[1]
    parser.parse_args(argv)
    notices = root / "THIRD_PARTY_NOTICES.md"
    text = notices.read_text(encoding="utf-8") if notices.exists() else ""
    problems = check_distributions(metadata.distributions(), text)
    for line in problems:
        print(line)
    if problems:
        print(
            "To review a package: check its licence, then add (name, version): "
            "note to REVIEWED_PACKAGES in tools/check_licenses.py."
        )
        return 1
    print("All installed packages have accepted licences.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
