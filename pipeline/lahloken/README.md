# Pipeline video LAHLOKEN (Blender Workbench, 9:16, 24 fps)

Salin isi folder ini ke `/home/claude/proj` (path di skrip ditulis tetap ke sana):

    mkdir -p /home/claude/proj && cp -r pipeline/lahloken/* /home/claude/proj/ && chmod +x /home/claude/proj/*.sh

Syarat: `python3 -c "import bpy"` jalan (bpy 5.x), ffmpeg, numpy, Pillow, font `/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf`.

Langkah per video (contoh nomor 44):
1. `mkdir -p s44/fr && cp s43/build.py s44/` ; simpan `voice.mp3` dan `words.txt` (format: `kata mulai selesai` per baris, tanpa tag ekspresi).
2. Tulis `body.txt` (objek 3D) dan `state.txt` (CUTS + fungsi `state(t)` yang mengembalikan `i,labs`). Contoh lengkap: s41, s42, s43.
   Helper: mat, box(loc,size,m,rot=,parent=), cyl(loc,r,h,m), ycyl, xcyl, sph(loc,r,m), obj, empty, hide, Poly, mkp(col,pants) -> dict r,H,A, pose, gone, look(eye,tgt,lens), sm(u,a,b).
   Jangan pakai nama variabel `CAM` atau `sh` (itu kamera dan shading).
3. Tes: `./tests.sh 44 2 10 20 ...` -> lihat `s44/ts1.jpg` dst.
4. Render: di s44 jalankan `python3 build.py 44`, lalu dua proses paralel
   `nohup python3 sc.py run 24 0 F/2 &` dan `nohup python3 sc.py run 24 F/2 F &` (F = durasi x 24). Render bisa dilanjutkan; frame yang sudah ada dilewati.
5. Teks dan suara: panggil `setup(n,CUT,PILLS,BIG,tbig,tcom,LAB,KEY)` dari setup.py (lihat riwayat s43), lalu `python3 aud.py && python3 sfx_run.py` -> mix.m4a (-14 LUFS).
6. Gabung: `./post.sh 44 nama_file.mp4 DURASI t1 ... t18` -> mp4 + lembar kontak cs1-3.jpg.
