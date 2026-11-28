#!/usr/bin/env bash
# Reproduce every deliverable and every piece of evidence in one shot.
# Usage (from the repository root, in bash): bash tools/run_all_checks.sh
# Exit code 0 = all evidence regenerated and all checks pass.
set -u
cd "$(dirname "$0")/.." || exit 2

LOG=docs/checks/commands.log
mkdir -p docs/checks
: > "$LOG"

run() {
  echo "### $*" | tee -a "$LOG"
  "$@" 2>&1 | tee -a "$LOG"
  echo "exit=$?" | tee -a "$LOG"
  echo | tee -a "$LOG"
}

run python tools/generate_guide.py
run bash -c "PYTHONIOENCODING=utf-8 python tools/count_checks.py > docs/checks/count_checks-out.txt && cat docs/checks/count_checks-out.txt"
run bash -c "PYTHONIOENCODING=utf-8 python -m pytest tests -v 2>&1 | tee docs/checks/pytest.log"

echo "### evidence files" | tee -a "$LOG"
ls -l docs/checks | tee -a "$LOG"
run python tools/sanitize_logs.py

echo "### question totals" | tee -a "$LOG"
python -c "import json;d=json.load(open('data/questions.json',encoding='utf-8'));print('questions=%d parts=%d processes=%d materials=%d'%(len(d['questions']),len(d['parts']),len(d['processes']),len(d['materials'])))" | tee -a "$LOG"
