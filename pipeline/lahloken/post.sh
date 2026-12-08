#!/bin/bash
# post.sh N name DUR t1..t18 : composite, mux, sheets
n=$1; F=$2; D=$3; shift 3; cd /home/claude/proj/s$n
h=$(python3 -c "print(round($D/2))")
(nohup python3 final.py o1.mp4 0 $h > c1.log 2>&1 &); (nohup python3 final.py o2.mp4 $h $D > c2.log 2>&1 &); sleep 5
for i in $(seq 1 55); do [ "$(pgrep -fc final.py)" = "0" ] && break; sleep 10; done
[ "$(pgrep -fc final.py)" != "0" ] && { echo STILL_RUNNING; exit 0; }
tail -n 2 c1.log c2.log | cut -c1-300
printf "file 'o1.mp4'\nfile 'o2.mp4'\n" > l.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i l.txt -i mix.m4a -c copy -shortest -movflags +faststart $F && ffprobe -v error -show_entries format=duration,size -of csv=p=0 $F
i=0; k=1; in=""
for t in "$@"; do ffmpeg -y -loglevel error -ss $t -i $F -frames:v 1 -vf scale=360:-1 c_$i.jpg; in="$in -i c_$i.jpg"; i=$((i+1)); if [ $i = 6 ]; then ffmpeg -y -loglevel error $in -filter_complex hstack=inputs=6 cs$k.jpg; i=0; in=""; k=$((k+1)); fi; done
ffmpeg -nostats -i $F -af ebur128 -f null - 2>&1 | grep -E "I:" | tail -1
