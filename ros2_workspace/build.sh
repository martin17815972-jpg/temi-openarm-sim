#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source /opt/ros/humble/setup.bash
if [[ -f .deps/env.sh ]]; then source .deps/env.sh; fi
PY="${TEMI_PYTHON:-$PWD/.venv/bin/python}"
if [[ ! -x "$PY" ]]; then echo 'Set TEMI_PYTHON or run install.sh'; exit 1; fi
export PYTHONDONTWRITEBYTECODE=1
printf "%s\n" "$PY" > .runtime_python
# Generate launch wrappers with the selected Linux interpreter; no user-specific source paths.
if [[ "${1:-}" == --common ]]; then
 "$PY" -m colcon --log-base log_common build --base-paths src --packages-up-to temi_control --build-base build_common --install-base install_common --merge-install --cmake-args -DPython3_EXECUTABLE="$PY" -DPYTHON_EXECUTABLE="$PY"
 exit 0
fi
"$PY" -m colcon build --base-paths src --merge-install --cmake-args -DPython3_EXECUTABLE="$PY" -DPYTHON_EXECUTABLE="$PY"
