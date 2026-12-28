#!/bin/sh
# Run Python in the project environment: ./run.sh -m lucid_ml.train
# On macOS, LightGBM needs OpenMP; reuse the copy that ships inside scikit-learn.
cd "$(dirname "$0")" || exit 1
if [ "$(uname)" = Darwin ]; then
  DYLD_LIBRARY_PATH="$(echo "$PWD"/.venv/lib/python3.*/site-packages/sklearn/.dylibs)"
  export DYLD_LIBRARY_PATH
fi
exec .venv/bin/python "$@"
