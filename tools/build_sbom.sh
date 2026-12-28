#!/usr/bin/env bash
# Build the release SBOM files into sbom/dist/. Run from the repository root:
#
#     bash tools/build_sbom.sh
#
# Needs Python 3.13 or newer. Makes two throwaway virtual environments in a
# temp folder: one with only the runtime dependencies from pyproject.toml (the
# packages a user gets with runit) and one with the SBOM tools, installed from
# the hashed lock. Nothing is installed into your own environment.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
out="$root/sbom/dist"
rm -rf "$out"
mkdir -p "$out"

bin() { if [ -d "$1/bin" ]; then echo "$1/bin"; else echo "$1/Scripts"; fi; }
# Windows (Git Bash) needs the .exe suffix for the Python path given to pip.
py() { if [ -e "$(bin "$1")/python.exe" ]; then echo "$(bin "$1")/python.exe"; else echo "$(bin "$1")/python"; fi; }

# The runtime dependencies, read from pyproject.toml.
python - "$root/pyproject.toml" "$work/runtime.txt" <<'PY'
import sys, tomllib
deps = tomllib.load(open(sys.argv[1], "rb"))["project"]["dependencies"]
open(sys.argv[2], "w").write("\n".join(deps) + "\n")
PY

# Runtime environment, without pip so it holds only shipped packages.
python -m venv --without-pip "$work/runtime"
python -m pip --python "$(py "$work/runtime")" install -q -r "$work/runtime.txt"

# Pinned, hashed SBOM tools in their own environment.
python -m venv "$work/tools"
"$(py "$work/tools")" -m pip install -q --require-hashes -r "$root/tools/requirements-sbom.txt"

"$(bin "$work/tools")/cyclonedx-py" environment "$(py "$work/runtime")" \
  --spec-version 1.6 --output-format JSON --mc-type application \
  --output-reproducible --validate \
  --output-file "$out/runit-python.cdx.json"
cp "$root/LICENSE" "$root/THIRD_PARTY_NOTICES.md" "$out/"

# Fail if a licence is not accepted or the notices do not match the SBOM.
"$(py "$work/runtime")" "$root/tools/check_licenses.py"
"$(py "$work/runtime")" "$root/tools/notices.py" --check "$out/runit-python.cdx.json"
ls -l "$out"
