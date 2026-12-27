#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "Creating .venv ..."
  if command -v uv >/dev/null 2>&1; then
    uv venv .venv --python 3.11
  else
    python3 -m venv .venv
  fi
fi

echo "Installing dependencies ..."
if command -v uv >/dev/null 2>&1; then
  uv pip install -q -r requirements.txt --python .venv/bin/python
else
  .venv/bin/python -m pip install -q --upgrade pip
  .venv/bin/python -m pip install -q -r requirements.txt
fi

echo "Starting Streamlit on http://localhost:8501 ..."
exec .venv/bin/streamlit run app.py
