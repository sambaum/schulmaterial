#!/bin/sh
# Wrapper for generate.py: runs it in .venv, offers to create the venv if missing.
cd "$(dirname "$0")" || exit 1

if [ ! -x .venv/bin/python ]; then
    printf 'No .venv found. Create it and install reportlab? [Y/n] '
    read -r answer
    case "$answer" in
        ""|y|Y|yes) ;;
        *) echo "aborted"; exit 1 ;;
    esac
    python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt || exit 1
fi

exec .venv/bin/python generate.py "$@"
