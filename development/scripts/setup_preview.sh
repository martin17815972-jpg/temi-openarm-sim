#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
if [[ "$(uname -s)" != Linux ]]; then
  echo '請在 Ubuntu 22.04 或 WSL2 Ubuntu-22.04 執行。'; exit 1
fi
if [[ "$(uname -m)" != x86_64 ]] || ! python3 -c 'import sys; sys.exit(sys.version_info[:2] != (3, 10))'; then
  echo '隨附安裝套件適用 Ubuntu 22.04 x86_64／Python 3.10。'; exit 1
fi
python3 -m venv .preview_venv
if compgen -G 'development/vendor/wheels/*.whl' > /dev/null; then
  .preview_venv/bin/python -m pip install --no-index --find-links development/vendor/wheels -r development/tools/preview/requirements.txt
else
  .preview_venv/bin/python -m pip install -r development/tools/preview/requirements.txt
fi
echo '安裝完成。執行 bash development/scripts/preview.sh --check，再執行 bash development/scripts/preview.sh。'
