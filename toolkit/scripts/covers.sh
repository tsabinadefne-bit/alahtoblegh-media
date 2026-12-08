cd /home/claude/gorontalo
for f in */*-v6.mp4; do s=$(dirname $f); j=jobs/$s.json; [ -f $j ] || continue
grep -q '"theme": "kalimantan"' $j || continue
[ -f covers/$s.jpg ] && [ covers/$s.jpg -nt $f ] && continue
ffmpeg -v error -y -ss 1.75 -i $f -frames:v 1 -q:v 2 covers/$s.jpg && echo "cover $s"; done
