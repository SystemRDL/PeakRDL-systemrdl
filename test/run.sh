#!/bin/bash

set -e

this_dir="$( cd "$(dirname "$0")" ; pwd -P )"
cd $this_dir/../

python -m unittest discover -s test

# Run lint
pylint --rcfile $this_dir/pylint.rc src/peakrdl_systemrdl | tee $this_dir/lint.rpt

# Run static type checking
mypy src/peakrdl_systemrdl
