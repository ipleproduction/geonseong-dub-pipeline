#!/usr/bin/env bash
# Default dialogue-free background: vocal model around the lines, film model everywhere else.
# Usage: background.sh <project folder> [events.json]
# Needs audio/original.wav and lines.json with final times (step 2). Writes audio/background.wav and keeps both
# inputs (audio/voc_bg.wav, audio/film_background.wav), so a second run after moving a line only repeats the merge.
# events.json: other dubbed sounds (gasps, shouts) that are not in lines.json; the film model leaves them in.
# Env: BANDIT_DIR (default .) holds the bandit-v2 clone and checkpoint-multi.ckpt; PYTHON is the GPU interpreter.
set -euo pipefail
if [ $# -lt 1 ]; then sed -n '3,7p' "$0"; exit 2; fi
here="$(cd "$(dirname "$0")" && pwd)"; P="${PYTHON:-$HOME/venvs/sep/bin/python}"; A="$(cd "$1" && pwd)/audio"; L="$(cd "$1" && pwd)/lines.json"
EV=(); if [ $# -gt 1 ]; then EV=("$(realpath "$2")"); fi
for f in "$A/original.wav" "$L" ${EV[@]+"${EV[@]}"}; do [ -f "$f" ] || { echo "error: no such file: $f" >&2; exit 1; }; done
new() { [ -f "$1" ] && [ "$1" -nt "$A/original.wav" ]; }

# Outputs are renamed only when complete, so an interrupted run is never taken for a finished one.
if ! new "$A/voc_bg.wav"; then
  bash "$here/vocal_remove.sh" "$A/original.wav" "$A/part_voc.wav"
  mv "$A/part_voc_vocals.wav" "$A/voc_bg_vocals.wav"; mv "$A/part_voc.wav" "$A/voc_bg.wav"
fi
if ! new "$A/film_background.wav"; then
  ( cd "${BANDIT_DIR:-.}" && "$P" "$here/bandit_infer.py" checkpoint-multi.ckpt "$A/original.wav" "$A/part_film" )
  mv "$A/part_film_background.wav" "$A/film_background.wav"; rm -f "$A"/part_film_{speech,music,sfx}.wav
fi
"$P" "$here/hybrid.py" "$A/voc_bg.wav" "$A/film_background.wav" "$L" "$A/background.wav" ${EV[@]+"${EV[@]}"}
