#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source /opt/ros/humble/setup.bash
if [[ -f .deps/env.sh ]]; then source .deps/env.sh; fi
source install/setup.bash
PY="${TEMI_PYTHON:-}"
if [[ -z "$PY" ]]; then read -r PY < .runtime_python; fi
export PYTHONDONTWRITEBYTECODE=1
"$PY" scripts/verify_description.py
"$PY" scripts/verify_actions.py
if [[ "${1:-}" == --gui ]]; then "$PY" scripts/verify_keyboard.py; fi
