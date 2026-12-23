#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source /opt/ros/humble/setup.bash
if [[ -f .deps/env.sh ]]; then source .deps/env.sh; fi
if [[ ! -f install_common/setup.bash ]]; then
 if [[ -d src/temi_mujoco ]]; then
  echo 'Run bash build.sh --common first'
 else
  echo 'Run bash build.sh first'
 fi
 exit 1
fi
source install_common/setup.bash
export ROS_DOMAIN_ID="${AMR_DOMAIN_ID:-80}" ROS_LOCALHOST_ONLY="${TEMI_LOCALHOST_ONLY:-1}" PYTHONDONTWRITEBYTECODE=1
PY="${TEMI_PYTHON:-}"
if [[ -z "$PY" && -f .runtime_python ]]; then read -r PY < .runtime_python; fi
if [[ ! -x "$PY" ]]; then echo 'Set TEMI_PYTHON or rebuild'; exit 1; fi
ROS2=/opt/ros/humble/bin/ros2
mode="${1:-description}"; if [[ $# -gt 0 ]]; then shift; fi
case "$mode" in
 description) exec "$PY" "$ROS2" launch temi_description description.launch.py "$@";;
 control) exec "$PY" "$ROS2" launch temi_control control.launch.py "$@";;
 client) exec "$PY" "$ROS2" run temi_control client "$@";;
 *) echo 'Modes: description | control | client'; exit 2;;
esac
