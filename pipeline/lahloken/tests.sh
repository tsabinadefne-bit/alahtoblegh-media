#!/bin/bash
# tests.sh N t1 t2 ... -> ts.jpg sheet(s) of 6
n=$1; shift; cd /home/claude/proj/s$n; python3 build.py $n && RW=360 RH=640 AA=OFF python3 sc.py test "$@" 2>&1 | grep -E "^T|Error|error|Traceback" | tr '\n' ' '
i=0;k=1;in="";c=0
for t in "$@"; do in="$in -i test_$c.jpg"; c=$((c+1)); i=$((i+1)); if [ $i = 6 ]; then ffmpeg -y -loglevel error $in -filter_complex hstack=inputs=6 ts$k.jpg; i=0; in=""; k=$((k+1)); fi; done
[ $i -gt 0 ] && ffmpeg -y -loglevel error $in -filter_complex hstack=inputs=$i ts$k.jpg; echo done
