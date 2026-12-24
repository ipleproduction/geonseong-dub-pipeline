#!/usr/bin/env bash
# Remove dialogue/vocals from an audio or video file on the GPU (keeps music + sound effects).
# Usage: vocal-remove <input> [out.wav] [model=model_bs_roformer_ep_317_sdr_12.9755.ckpt]
# Writes out.wav (default <input>_nodialog.wav; stereo 48 kHz 16-bit, same length as the source audio)
# and the removed voices next to it as *_vocals.wav. Prints a final "done: ..." line.
# Env: VOCAL_REMOVE_CHUNK=<seconds> forces chunked processing (default: 600 s chunks only for
#      sources longer than 1 h; chunk joins are plain concatenation, so avoid it when not needed).
#      VOCAL_REMOVE_ALLOW_CPU=1 lets it run without CUDA (very slow).
set -euo pipefail
if [ $# -lt 1 ]; then sed -n '2,5p' "$0"; exit 2; fi
if [ -z "${VOCAL_REMOVE_INHIBITED:-}" ]; then
  export VOCAL_REMOVE_INHIBITED=1
  exec systemd-inhibit --what=idle:sleep --who=vocal-remove --why="separating $1" "$0" "$@"
fi

IN="$1"; OUT="${2:-${1%.*}_nodialog.wav}"; MODEL="${3:-model_bs_roformer_ep_317_sdr_12.9755.ckpt}"
case "$OUT" in
  *_nodialog.wav) VOC="${OUT%_nodialog.wav}_vocals.wav" ;;
  *) VOC="${OUT%.*}_vocals.wav" ;;
esac
VENV="$HOME/venvs/sep"
MODELS="$HOME/models/audio-separator"
NV="$VENV/lib/python3.12/site-packages/nvidia"
export LD_LIBRARY_PATH="$NV/cu13/lib:$NV/cudnn/lib:${LD_LIBRARY_PATH:-}"
T0=$(date +%s)

[ -f "$IN" ] || { echo "error: no such file: $IN" >&2; exit 1; }
if [ -z "${VOCAL_REMOVE_ALLOW_CPU:-}" ]; then
  "$VENV/bin/python" -c 'import sys, torch; sys.exit(0 if torch.cuda.is_available() else 1)' \
    || { echo "error: CUDA not available (set VOCAL_REMOVE_ALLOW_CPU=1 to run on CPU)" >&2; exit 1; }
fi

# Length of the source audio stream (falls back to the container duration).
DUR=$(ffprobe -v error -select_streams a:0 -show_entries stream=duration -of csv=p=0 "$IN" | head -1)
case "$DUR" in ''|N/A) DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$IN") ;; esac

TMP=$(mktemp -d "${TMPDIR:-/tmp}/vocal-remove.XXXXXX")
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$MODELS" "$(dirname "$OUT")"

# The models work at 44.1 kHz; let ffmpeg do both resampling steps.
ffmpeg -hide_banner -loglevel error -y -i "$IN" -map 0:a:0 -vn -ac 2 -ar 44100 -c:a pcm_s16le "$TMP/in.wav"

CHUNK="${VOCAL_REMOVE_CHUNK:-}"
if [ -z "$CHUNK" ] && awk -v d="$DUR" 'BEGIN{exit !(d > 3600)}'; then CHUNK=600; fi
ARGS=("$TMP/in.wav" --model_filename "$MODEL" --model_file_dir "$MODELS" --output_dir "$TMP/out"
      --output_format WAV --normalization 1.0 --use_autocast --log_level INFO)
[ -n "$CHUNK" ] && ARGS+=(--chunk_duration "$CHUNK")
echo "separating: $IN (${DUR}s, model=$MODEL${CHUNK:+, chunk=${CHUNK}s})"
"$VENV/bin/audio-separator" "${ARGS[@]}" > "$TMP/sep.log" 2>&1 \
  || { tail -n 30 "$TMP/sep.log" >&2; echo "error: audio-separator failed" >&2; exit 1; }
grep -m1 -E "CUDA is available in Torch|No hardware acceleration" "$TMP/sep.log" | sed 's/^.* - //' || true

pick() { find "$TMP/out" -maxdepth 1 -iname "*_($1)_*.wav" | head -1; }
INST=$(pick Instrumental); [ -n "$INST" ] || INST=$(pick Other)
VSTEM=$(pick Vocals)
[ -n "$INST" ] && [ -n "$VSTEM" ] || { ls "$TMP/out" >&2; echo "error: expected Instrumental and Vocals stems from $MODEL" >&2; exit 1; }

# Back to 48 kHz, padded/trimmed to exactly the source length.
fin() { ffmpeg -hide_banner -loglevel error -y -i "$1" -af "aresample=48000:resampler=soxr,apad" -t "$DUR" -ac 2 -c:a pcm_s16le "$2"; }
fin "$INST" "$OUT"
fin "$VSTEM" "$VOC"
ODUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT")
echo "done: $OUT + $VOC (${DUR}s audio, out ${ODUR}s, $(( $(date +%s) - T0 ))s wall, model=$MODEL)"
