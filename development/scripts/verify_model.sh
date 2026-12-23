#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
PY="${TEMI_PREVIEW_PYTHON:-$PWD/.preview_venv/bin/python}"
if [[ ! -x "$PY" ]]; then echo '請先執行 bash development/scripts/setup_preview.sh。'; exit 1; fi
export PYTHONDONTWRITEBYTECODE=1
mkdir -p development/results/camera_installation development/results/camera_fov
"$PY" development/tools/check_release.py
"$PY" development/tools/verify_camera_fovs.py
"$PY" development/tools/verify_camera_installation.py
