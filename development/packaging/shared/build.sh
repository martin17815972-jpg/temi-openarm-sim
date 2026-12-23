#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source /opt/ros/humble/setup.bash
PY="${TEMI_PYTHON:-$PWD/.venv/bin/python}"
if [[ ! -x "$PY" ]]; then echo '請先執行 bash install.sh。'; exit 1; fi
export PYTHONDONTWRITEBYTECODE=1
printf '%s\n' "$PY" > .runtime_python
"$PY" -m colcon --log-base log_common build --base-paths src --packages-up-to temi_control --build-base build_common --install-base install_common --merge-install --cmake-args -DPython3_EXECUTABLE="$PY" -DPYTHON_EXECUTABLE="$PY"
