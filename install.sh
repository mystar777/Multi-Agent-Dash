#!/bin/sh
# Moa Agent Desk installer (Linux/macOS)
cd "$(dirname "$0")" || exit 1
exec python3 setup.py "$@"
