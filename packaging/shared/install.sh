#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
system=false
for arg in "$@"; do
  case "$arg" in --system) system=true;; --common) :;; *) echo '用法：bash install.sh [--system]'; exit 2;; esac
done
if [[ ! -f /opt/ros/humble/setup.bash ]]; then echo '請先安裝 ROS 2 Humble。'; exit 1; fi
if $system; then
  sudo apt-get update
  sudo apt-get install -y python3-venv python3-pip python3-tk python3-yaml python3-colcon-common-extensions build-essential cmake ros-humble-ament-cmake ros-humble-rosidl-default-generators ros-humble-robot-state-publisher ros-humble-tf2-ros ros-humble-launch-ros ros-humble-controller-manager ros-humble-joint-trajectory-controller ros-humble-joint-state-broadcaster ros-humble-diff-drive-controller
fi
source /opt/ros/humble/setup.bash
if [[ -z "${TEMI_PYTHON:-}" ]]; then
  /usr/bin/python3 -m venv --system-site-packages .venv
  export TEMI_PYTHON="$PWD/.venv/bin/python"
fi
"$TEMI_PYTHON" -m pip install -r requirements-common.txt
bash build.sh
