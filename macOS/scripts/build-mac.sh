#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ "$(uname -s)" != Darwin || "$(uname -m)" != arm64 ]]; then
  echo 'Build on an Apple Silicon Mac using a native (not Rosetta) terminal.'; exit 1
fi
if ! xcode-select -p >/dev/null 2>&1; then
  echo 'Install Apple command line tools once: xcode-select --install'; exit 1
fi
if ! command -v brew >/dev/null; then
  echo 'Install Homebrew from https://brew.sh, then rerun this script.'; exit 1
fi
# Build-machine dependencies only. End users will not need these tools.
for formula in cmake node python@3.12; do
  if ! brew list --versions "$formula" >/dev/null 2>&1; then brew install "$formula"; fi
done
export PATH="$(brew --prefix node)/bin:$PATH"
PYTHON="$(brew --prefix python@3.12)/bin/python3.12"
export MACOSX_DEPLOYMENT_TARGET=14.0
"$PYTHON" -m venv .build-venv
.build-venv/bin/python -m pip install --disable-pip-version-check 'pyinstaller>=6.11,<7'
if [[ -f package-lock.json ]]; then npm ci; else npm install; fi
.build-venv/bin/python scripts/prepare-runtime.py
.build-venv/bin/python -m PyInstaller --noconfirm --clean --onedir \
  --name chartmate-server --target-arch arm64 --distpath .build/python-dist \
  --workpath .build/pyinstaller --specpath .build \
  --paths "$PWD/backend" --add-data "$PWD/backend/static:static" \
  "$PWD/backend/desktop_entry.py"
rm -rf runtime/backend
cp -R .build/python-dist/chartmate-server runtime/backend
# Native resources contain no patient data; keep build provenance in the bundle.
.build-venv/bin/python -m pip freeze > runtime/licenses/python-build-versions.txt
npm ls --depth=0 > runtime/licenses/node-build-versions.txt
npm test
(cd backend && CHARTMATE_FFMPEG="$PWD/../runtime/ffmpeg/bin/ffmpeg" ../.build-venv/bin/python -m unittest discover -v)
if [[ "${CHARTMATE_RELEASE:-0}" == 1 && -z "${CSC_NAME:-}" ]]; then
  echo 'For release signing, set CSC_NAME to your Developer ID Application certificate name.'; exit 1
fi
if [[ "${CHARTMATE_RELEASE:-0}" != 1 ]]; then export CSC_IDENTITY_AUTO_DISCOVERY=false; fi
npm run dist
.build-venv/bin/python scripts/audit-bundle.py "dist/mac-arm64/ChartMate.app"
echo ''
echo 'Build complete. Open dist/mac-arm64/ChartMate.app for testing.'
echo 'The DMG is in dist/. Local test builds are ad-hoc signed, not notarized.'
echo 'Before distribution, complete MAC_TEST_CHECKLIST.md and the release-signing steps in README_CN.md.'
open dist
