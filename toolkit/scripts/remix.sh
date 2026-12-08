#!/bin/bash
# remix audio for already-rendered kalimantan videos
cd /home/claude/gorontalo
for s in "$@"; do
  L=logs_$s.txt; [ -f $L ] || L=$(ls logs_${s}* 2>/dev/null | head -1)
  line=$(grep -m1 "^bounds" $L)
  b=$(echo "$line" | sed -E 's/bounds \[([^]]*)\].*/\1/' | tr -d ' ')
  dur=$(echo "$line" | sed -E 's/.*dur ([0-9.]+).*/\1/')
  b6=$(echo $b | cut -d, -f1-6)
  kv=$(python3 -c "import json;print(json.load(open('jobs/$s.json'))['style'].get('kvar',0))")
  nar=$(ls $s/narasi*.mp3 | head -1)
  python3 kal_audio.py $nar $s/mix.m4a $dur $b6 $kv >/dev/null 2>&1 || { echo "$s FAIL audio"; continue; }
  ffmpeg -v error -y -i $s/$s-v6.mp4 -i $s/mix.m4a -map 0:v -map 1:a -c:v copy -c:a aac -b:a 128k -shortest $s/tmp.mp4 && mv $s/tmp.mp4 $s/$s-v6.mp4 && echo "$s remixed"
done
