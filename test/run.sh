#!/bin/bash

set -e

cd "$(dirname "$0")"

# Initialize venv
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate

# Install test dependencies and package under test
pip install -r requirements.txt
pip install -e ".."

# Run lint
pylint --rcfile pylint.rc ../src/peakrdl_systemrdl

# Run static type checking
mypy ../src/peakrdl_systemrdl

# Run unit tests
pytest -v
