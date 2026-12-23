#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
PY="${TEMI_PREVIEW_PYTHON:-$PWD/.preview_venv/bin/python}"
if [[ ! -x "$PY" ]]; then
  echo '請先執行 bash development/scripts/setup_preview.sh。'; exit 1
fi
export PYTHONDONTWRITEBYTECODE=1
case "${1:-}" in
  --check) exec "$PY" development/tools/check_release.py;;
  '')
    if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
      echo '沒有圖形顯示環境。WSL 請確認 WSLg；可先執行 bash development/scripts/preview.sh --check。'; exit 1
    fi
    exec "$PY" development/tools/view_camera_fovs.py;;
  *) echo '用法：bash development/scripts/preview.sh [--check]'; exit 2;;
esac
