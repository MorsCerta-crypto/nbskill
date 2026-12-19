#!/usr/bin/env bash
set -e
export UV_INDEX_EASE_USERNAME=ease
uv sync --locked
echo "$PWD/.venv/bin" >> "$GITHUB_PATH"
