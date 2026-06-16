#!/bin/bash
cd "$(cd "$(dirname "$0")" && pwd)/.."
echo "[setup] Installing dependencies with uv..."
uv sync
touch .venv/.uv_ready
