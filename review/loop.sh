#!/usr/bin/env bash
# One review round: three of the ten lenses in parallel, rotating so that ten rounds use each lens three times.
# Usage: loop.sh <project folder> <round number>     Needs the codex CLI; REVIEW_MODEL chooses the model.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; cd "$1"; n=$2; mkdir -p review; touch review/decisions.md
images=(); for f in sheets/*.jpg; do [ -e "$f" ] && images+=(-i "$f"); done
for s in 0 3 6; do k=$(( (n-1+s)%10+1 )); (
  { cat "$here/base_prompt.md"; echo; echo "YOUR LENS:"; sed -n "${k}p" "$here/lenses.txt"; echo; echo "ROUND $n. Decisions from earlier rounds (do not raise again unless the fix itself is faulty):"; cat review/decisions.md; } > "review/r${n}_$k.prompt.md"
  img=(); case $k in 1|4|5|8|9|10) img=(${images[@]+"${images[@]}"});; esac
  codex exec ${REVIEW_MODEL:+-m "$REVIEW_MODEL"} -s read-only --skip-git-repo-check --color never -o "review/r${n}_$k.md" ${img[@]+"${img[@]}"} - < "review/r${n}_$k.prompt.md" > "review/r${n}_$k.log" 2>&1 || echo "lens $k failed, see review/r${n}_$k.log"
) & done; wait
for s in 0 3 6; do k=$(( (n-1+s)%10+1 )); echo "=== lens $k"; cat "review/r${n}_$k.md" 2>/dev/null || true; echo; done
