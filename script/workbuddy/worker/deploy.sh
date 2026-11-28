#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

if ! type -P uv >/dev/null; then
    printf '%s\n' 'uv not found on PATH. Install uv (on macOS: brew install uv) or add its bin directory to PATH.' >&2
    exit 1
fi

if ! type -P npx >/dev/null; then
    printf '%s\n' 'npx not found on PATH. Activate Node.js (for example: nvm use 22) and retry.' >&2
    exit 1
fi

cp ../api.py src/api.py
exec uv run pywrangler deploy "$@"
