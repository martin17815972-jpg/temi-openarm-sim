#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source /opt/ros/humble/setup.bash
if [[ -f .deps/env.sh ]]; then source .deps/env.sh; fi
source install_common/setup.bash
PY="${TEMI_PYTHON:-}"
if [[ -z "$PY" ]]; then read -r PY < .runtime_python; fi
mkdir -p results
"$PY" scripts/verify_description.py
"$PY" scripts/verify_common.py
