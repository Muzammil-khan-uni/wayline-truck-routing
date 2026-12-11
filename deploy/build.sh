#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

python -m pip install --disable-pip-version-check -r backend/requirements.txt
python -m pip check
npm --prefix frontend ci --include=dev --no-audit --no-fund
npm --prefix frontend run build
python backend/manage.py check --settings=config.release
python backend/manage.py test planner.tests --pythonpath backend
python tests/hosting_checks.py
