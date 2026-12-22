#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source /opt/ros/humble/setup.bash
if [[ -f .deps/env.sh ]]; then source .deps/env.sh; fi
if [[ ! -f install/setup.bash ]]; then echo 'Run bash build.sh first'; exit 1; fi
source install/setup.bash
export ROS_DOMAIN_ID="${AMR_DOMAIN_ID:-80}" ROS_LOCALHOST_ONLY="${TEMI_LOCALHOST_ONLY:-1}"
export PYTHONDONTWRITEBYTECODE=1
PY="${TEMI_PYTHON:-}"
if [[ -z "$PY" && -f .runtime_python ]]; then read -r PY < .runtime_python; fi
if [[ ! -x "$PY" ]]; then echo 'Python environment missing; rebuild with TEMI_PYTHON set'; exit 1; fi
ROS2=/opt/ros/humble/bin/ros2
mode="${1:-manual}"; if [[ $# -gt 0 ]]; then shift; fi
case "$mode" in
 manual) exec "$PY" "$ROS2" launch temi_mujoco bringup.launch.py mode:=manual keyboard:=true "$@";;
 auto) exec "$PY" "$ROS2" launch temi_mujoco bringup.launch.py mode:=auto "$@";;
 headless) exec "$PY" "$ROS2" launch temi_mujoco bringup.launch.py headless:=true mode:=auto "$@";;
 client) exec "$PY" "$ROS2" run temi_control client "$@";;
 check) exec "$PY" "$ROS2" run temi_mujoco preflight "$@";;
 *) echo 'Modes: manual | auto | headless | client | check'; exit 2;;
esac
