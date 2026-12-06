#!/bin/bash
# Record a finished labelling batch: copy its session log, run the independence audit for the
# language, print the batch's audit row, commit and push.
# Usage: main-study/finish_batch.sh <labels-root> <lang> <batch> <session-id>
set -e
cd /home/user/research
root=$1; lang=$2; batch=$3; sess=$4
python3 -I main-study/set_logs.py --labels-root "$root" "$lang:$batch=$sess" >/dev/null
mkdir -p "$root/_audit"
python3 -I main-study/tools/audit_labels.py --lang "$lang" --labels-root "$root" \
  --assignments "$root/_assignments/$lang.csv" --validate \
  --md "$root/_audit/$lang.md" --json "$root/_audit/$lang.json" >/dev/null 2>&1 || true
grep "| $batch |" "$root/_audit/$lang.md" || echo "no audit row for $batch"
git add "$root" main-study/deviations.md 2>/dev/null
git commit -q -m "Finish $lang batch $batch ($root)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_011CH6tHooj4xokYYRaYGyWY" || true
git -c push.negotiate=true push -q origin claude/collection-usage-research
