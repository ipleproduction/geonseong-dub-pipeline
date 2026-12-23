#!/usr/bin/env bash
# Mix, master, mux and check. Usage: render.sh <project folder>   (PYTHON=... to choose the interpreter)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; P="${PYTHON:-python3}"; dir="$1"; export PYTHONUTF8=1
"$P" "$here/mix.py" "$dir" > "$dir/mix.log"
mkdir -p "$dir/out"
# Two-pass master: measure, then one fixed gain into a gentle compressor and a 4x oversampled limiter (about -16.5 LUFS)
I=$(ffmpeg -nostdin -hide_banner -i "$dir/mix_raw.wav" -af ebur128 -f null - 2>&1 | grep -E '^ +I:' | tail -1 | awk '{print $2}')
G=$("$P" -c "print(round(-14.6-($I),2))")
ffmpeg -nostdin -v error -y -i "$dir/mix_raw.wav" -af "volume=${G}dB,acompressor=threshold=-14dB:ratio=2:attack=15:release=250:knee=6,aresample=192000,alimiter=limit=0.80:attack=4:release=80:level=false,aresample=48000" -c:a pcm_s24le "$dir/out/mix.wav"
ffmpeg -nostdin -v error -y -i "$dir/video/original.mp4" -i "$dir/out/mix.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -movflags +faststart "$dir/out/dub.mp4"
"$P" "$here/timing_table.py" "$dir" > "$dir/timing.md"
"$P" "$here/check_levels.py" "$dir" > "$dir/levels.txt" & a=$!
"$P" -W ignore "$here/check_sync.py" "$dir" > "$dir/sync.txt" & b=$!
wait $a; wait $b; "$P" "$here/contact_sheets.py" "$dir" > /dev/null
grep -E 'SHIFT|lines' "$dir/sync.txt" || true
ffmpeg -nostdin -hide_banner -i "$dir/out/mix.wav" -af loudnorm=print_format=summary -f null - 2>&1 | grep -E 'Input (Integrated|True Peak)'
