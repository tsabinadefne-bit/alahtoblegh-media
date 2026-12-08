#!/bin/bash
# Pasang toolkit alahtoblegh di sandbox Claude baru
set -e
T=$(cd "$(dirname "$0")" && pwd)
mkdir -p /home/claude/gorontalo/jobs /home/claude/gorontalo/covers /home/claude/fonts /home/claude/bufjob /tmp/kt
cp $T/*.py $T/*.json /home/claude/gorontalo/
cp $T/jobs/*.json /home/claude/gorontalo/jobs/
cp $T/fonts/* /home/claude/fonts/
cp $T/bufjob/* /home/claude/bufjob/
cp $T/scripts/* /tmp/kt/; chmod +x /tmp/kt/*.sh
pip install --break-system-packages -q faster-whisper pillow numpy 2>/dev/null || true
which ffmpeg >/dev/null || (apt-get update -qq && apt-get install -y -qq ffmpeg)
ls /usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf >/dev/null 2>&1 || echo "PERINGATAN: font Poppins/Anton/ArchivoBlack Google tidak ada di sistem; pasang manual (Google Fonts) ke path yang dipakai papercut2.py"
echo "Selesai. Ingat: simpan Buffer API key ke /home/claude/.buffer_key (chmod 600)."
