#!/usr/bin/env bash
# The four videos of the practice page. Usage: make_videos.sh <project folder>
# Sound is muxed into each video on purpose: separate audio and video elements drift apart in browsers.
set -euo pipefail
cd "$1"; mkdir -p web
enc() { ffmpeg -nostdin -v error -y -i video/original.mp4 -i "$1" -map 0:v -map 1:a -c:v libx264 -preset slow -crf "$2" -pix_fmt yuv420p -g 48 -c:a aac -b:a "$3" -movflags +faststart "web/$4"; }
enc audio/original.wav   23 160k video_stream.mp4
enc audio/background.wav 23 160k video_stream_mne.mp4
enc audio/original.wav   16 256k video_hq.mp4
enc audio/background.wav 16 256k video_hq_mne.mp4
