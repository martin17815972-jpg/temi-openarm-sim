#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
common=false; system=false
for arg in "$@"; do
  case "$arg" in
    --common) common=true;;
    --system) system=true;;
    *) echo '用法：bash install.sh [--common] [--system]'; exit 2;;
  esac
done
if [[ ! -f /opt/ros/humble/setup.bash ]]; then
  echo '請先安裝 Ubuntu 22.04 的 ROS 2 Humble，詳見根目錄 README.md。'; exit 1
fi
if $system; then
  deps=(python3-venv python3-pip python3-tk python3-yaml python3-colcon-common-extensions
    build-essential cmake libgl1 libegl1 libglfw3
    ros-humble-rosidl-default-generators ros-humble-robot-state-publisher
    ros-humble-tf2-ros ros-humble-launch-ros ros-humble-controller-manager
    ros-humble-joint-trajectory-controller ros-humble-joint-state-broadcaster
    ros-humble-diff-drive-controller)
  if ! $common; then deps+=(ros-humble-mujoco-ros2-control); fi
  sudo apt-get update
  sudo apt-get install -y "${deps[@]}"
fi
source /opt/ros/humble/setup.bash
if [[ -z "${TEMI_PYTHON:-}" ]]; then
  /usr/bin/python3 -m venv --system-site-packages .venv
  export TEMI_PYTHON="$PWD/.venv/bin/python"
fi
pip_source=()
if compgen -G '../development/vendor/wheels/*.whl' > /dev/null; then
  pip_source=(--no-index --find-links ../development/vendor/wheels)
fi
"$TEMI_PYTHON" -m pip install "${pip_source[@]}" -r requirements-common.txt
if $common; then
  bash build.sh --common
else
  "$TEMI_PYTHON" -m pip install "${pip_source[@]}" -r requirements-validation.txt
  bash build.sh
fi
