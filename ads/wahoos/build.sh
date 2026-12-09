#!/bin/bash
# Adds music to the three silent Wahoos 15U recruiting videos.
# Tracks were generated with ElevenLabs Music (Higgsfield) and saved in ads/wahoos/music/.
set -e
cd "$(dirname "$0")"
SRC="$HOME/Downloads"
ENC=(-c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -movflags +faststart -c:a aac -b:a 192k -ar 44100)

# 1. More than a team: uplifting brotherhood anthem, fades out over the end card
ffmpeg -v error -y -i "$SRC/Wahoos_2030_More_Than_A_Team.MOV" -i music/anthem.mp3 \
  -filter_complex "[1:a]atrim=0:32.38,afade=t=out:st=30.4:d=2,loudnorm=I=-14:TP=-1.5[a]" \
  -map 0:v -map "[a]" "${ENC[@]}" -shortest wahoos-more-than-a-team.mp4

# 2. Built to compete (results): triumphant brass and war drums
ffmpeg -v error -y -i "$SRC/copy_A3602D55-4940-4476-9F84-DDB0327B80A0.MOV" -i music/champions.mp3 \
  -filter_complex "[1:a]atrim=0:31.99,afade=t=out:st=30.0:d=2,loudnorm=I=-14:TP=-1.5[a]" \
  -map 0:v -map "[a]" "${ENC[@]}" -shortest wahoos-built-to-compete.mp4

# 3. Pitchers wanted: dark trap (same feel as the PITCH3 ads); the impact hit lands on the end card at 19.16s
ffmpeg -v error -y -i "$SRC/Wahoos_15U_Pitchers_Wanted.MOV" -i music/pitchers.mp3 \
  -filter_complex "[1:a]asplit[x][y];[x]atrim=0:18.96,afade=t=out:st=18.86:d=0.1[p];[y]atrim=start=25.60,asetpts=PTS-STARTPTS,adelay=19140|19140[h];[p][h]amix=inputs=2:normalize=0,apad,atrim=0:23.16,loudnorm=I=-14:TP=-1.5[a]" \
  -map 0:v -map "[a]" "${ENC[@]}" wahoos-pitchers-wanted.mp4

for f in wahoos-*.mp4; do echo "$f $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")s"; done
