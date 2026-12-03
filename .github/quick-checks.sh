#!/bin/sh
# Generated from ease-ws/scripts/project_policy.py
set -eu
python3 - <<'PY'
import tomllib
from pathlib import Path
lock = Path('uv.lock')
if lock.is_file():
    for pkg in tomllib.loads(lock.read_text()).get('package', []):
        src = pkg.get('source', {})
        for key in ('directory', 'editable', 'path'):
            val = str(src.get(key, ''))
            if val.startswith('/') or val.startswith('..'):
                raise SystemExit(f'Forbidden external local source in uv.lock: {pkg["name"]} ({key}={val})')
PY
uv run --no-project --python 3.13 python -m compileall -q nbskill tests
uv run --no-project --python 3.13 --with 'fastaistyle @ git+https://github.com/AnswerDotAI/fastaistyle@1d40ae72569b68d56187e441ac46cceb8f6053ce' chkstyle ship
