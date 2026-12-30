#!/bin/bash
# Emit a self-contained stdin program from a trusted checkout, without local credentials.
set -eu
cd "$(dirname "$0")/.."
sed '/^probe = /,$d' infra/checkpoint/smoke.py
echo 'import struct'
sed -n '/^def raster(n):/,/^teams = /{ /^teams = /!p; }' scripts/riverlab_trial.py
sed '/^from trial_helpers import/d' scripts/discovery_trial.py
