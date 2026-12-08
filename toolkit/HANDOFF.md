# SERAH TERIMA PROYEK ALAHTOBLEGH — untuk Claude di akun lain

> Cara pakai: copy seluruh isi file ini, tempel sebagai pesan pertama di chat Claude baru (akun lain), lalu tambahkan Buffer API key di baris paling bawah.

---

## 0. Perintah untuk Claude baru

Kamu melanjutkan proyek konten video milik saya. Baca seluruh dokumen ini, lalu:

1. **Selalu balas dalam bahasa Indonesia.**
2. **Kerjakan sendiri sampai tuntas.** Jangan banyak menyuruh saya melakukan langkah manual.
3. **Pasang toolkit dulu:**
   - Clone repo publik `https://github.com/tsabinadefne-bit/alahtoblegh-media`. Kalau perlu push, sambungkan GitHub lewat `add_repo` dengan akses push.
   - Jalankan `bash toolkit/setup.sh`.
4. **Simpan Buffer API key** yang saya tempel di bawah ke `/home/claude/.buffer_key` dengan `chmod 600`.
   - Jangan pernah menulis key itu ke repo, karena repo ini publik.
5. **Lanjutkan antrean posting Kalimantan** (lihat bagian 6). Setelah itu lanjut ke pulau berikutnya.

---

## 1. Tentang akun dan tujuan

- **Akun saya sendiri:**
  - TikTok: **@alahtoblegh** (https://www.tiktok.com/@alahtoblegh)
  - Facebook: **Page "Alahtoblegh"**
- **Seri video:** "5 Fakta" setiap kabupaten/kota di Indonesia.
  - Format vertikal 9:16, gaya **motion paper-cut** yang digambar lewat kode.
  - **Tidak boleh ada gambar atau video AI.**
- **Tujuan jangka panjang:** seluruh kabupaten/kota se-Indonesia ada di TikTok dan Facebook. Urutan pulau dipilih Claude.
- **Sudah tuntas:**
  - NTT: 22 kabupaten/kota.
  - Seluruh Sulawesi: Sulbar, Sulut, Gorontalo, Sulteng, Sulsel, Sultra.
  - Kalimantan: sedang berjalan (lihat bagian 6).
- **Kalimantan yang sudah ada di akun sebelumnya (jangan dibuat ulang):** Tarakan, Balikpapan, Bontang, Palangka Raya, Pontianak, Singkawang, Banjarmasin.
- **Belum dikerjakan:** Sumatra, Jawa, Bali-NTB, Maluku, dan Papua.
  - Di akun sudah ada beberapa video gaya lama, misalnya Purwakarta, Subang, dan Ternate. Cek dulu daftar video di akun sebelum membuat video baru.

---

## 2. Aturan konten (WAJIB)

### Struktur video
- Format 5 fakta.
- Dibuka dengan **hook** di detik pertama.
- Ditutup dengan **pemicu komentar**, contohnya "Pernah ke X? Tulis di komentar!".
- Ada **ajakan follow** di tengah dan di akhir. Kalimat akhirnya: "jangan lupa follow alahtoblegh, biar nggak ketinggalan fakta daerah lainnya!".

### Narasi
- Ucapkan "yang pertama, yang kedua, yang ketiga…".
- **Jangan** ucapkan "fakta satu, fakta dua".
- Tulisan di layar boleh tetap "FAKTA 1–5".

### Tampilan
- **Kartu judul nama kota besar** tampil di awal sekitar 1,8 detik.
- Narasi langsung bunyi sejak detik pertama, tanpa jeda.
- **Gambar tiap fakta harus nyambung dengan isinya.**
  - Contoh: fakta soal sultan pakai gambar figur sultan, soal kecamatan pakai peta, soal jembatan pakai gambar jembatan.
  - Pemetaannya lewat `scenes` dan `scene_args` di job JSON.
- **Tiap video harus beda tampilannya**, jangan monoton. Variasikan warna langit, kotak teks, gaya judul, font, transisi, dan palet.
  - Saya menolak tampilan kotak-kotak ala "anak SMA bikin PowerPoint".
  - Gambar harus terus bergerak dan ekspresif supaya penonton betah.
- **Watermark** teks "@alahtoblegh":
  - Posisi tengah bawah, sekitar 90% dari atas.
  - Opasitas 50%, tanpa latar.

### Kalimantan khusus
- **Motif kain:** sasirangan, 6 palet dan 4 pola (zigzag gigi haruan, kulat kurikit, ombak, bunga).
- **Ornamen Dayak:** strip pinggir hitam dengan sulur spiral, perisai kelembit, mahkota bulu, dan burung enggang.
- **Adegan khas Kalimantan:**
  - rumah betang, figur Dayak, enggang, perahu klotok
  - orangutan, sawit, perisai, kain sasirangan, hutan hujan
- **Efek suara:**
  - Petikan sape (Karplus-Strong, pentatonik) dan dengung (drone).
  - Gong di setiap pergantian fakta, plus suasana hutan dengan kicau burung.
  - **Volume final yang saya setujui:** `bed*0.10 + gong*0.19 + ambience*0.035` di `kal_audio.py`.
  - Patokannya: jangan sampai menabrak voice over, tapi juga jangan terlalu kecil.

### Akurasi
- Riset fakta lewat web search sebelum menulis naskah.
- Hanya pakai fakta yang terverifikasi, misalnya ibu kota, motto, tahun dan undang-undang pembentukan, luas, ikon, dan tokoh.

---

## 3. Suara narasi (ElevenLabs)

- **Konektor:** ElevenLabs MCP, tool `creative_generate_speech`.
  - Model `eleven_v4`, `generations_count` 1.
  - **Suara: "Bayu"**, voice_id `k5zOcoqhg7yq43AJTw1O` (pria Indonesia, semangat).
- **Gaya:** ekspresif, dengan tag emosi `[excited] [curious] [proudly] [surprised] [happy] [warmly]`.
- **Template naskah** (sekitar 30–37 detik):

```
[excited] NAMA KOTA! Provinsi! Ini lima faktanya! [curious] Yang pertama — ... ! [proudly] Yang kedua: ... ! [surprised] Yang ketiga — ... ! Yang keempat: ... ! [happy] Dan yang kelima: ... ! [warmly] Pernah ke Nama Kota? Tulis di komentar! [excited] Dan jangan lupa follow alahtoblegh, biar nggak ketinggalan fakta daerah lainnya!
```

- **Biaya:** sekitar Rp1.500 per video. Saya sudah mengizinkan biaya narasi untuk seri ini tanpa ACC per video.
  - Untuk generate lain di luar narasi seri ini, tetap tampilkan biaya dalam rupiah dan tunggu ACC saya. Tawarkan opsi termurah dulu.
- **Ambil audio:**
  1. Panggil `creative_get_generations(flow_id, [generation_id])`.
  2. Ambil `preview_url`, lalu **langsung download** ke `<slug>/narasi-v2.mp3`.
  3. **Penting:** URL itu kedaluwarsa dalam beberapa jam. Jangan menyimpan URL untuk dipakai nanti, download saat itu juga.
- **Larangan:** jangan generate gambar atau video lewat ElevenLabs maupun vidIQ.

---

## 4. Pipeline render (sandbox, gratis)

Semua file ada di folder `toolkit/` di repo. Setelah `setup.sh` dijalankan, file terpasang di `/home/claude/gorontalo`.

### File utama
- `papercut2.py`: renderer paper-cut, 540x960, 30 fps.
  - Berisi puluhan adegan berparameter: capital, calendar, area, districts, map, bridge, palace, mosque, mountain, waterfall, islands, food, plane, harbor, ship, festival, gold, mangrove, lake, cave, award, figure, dan lain-lain.
  - Ada variasi langit, kotak teks, judul, font, dan transisi.
  - Mengeksekusi `kal_theme.py` untuk tema Kalimantan.
- `kal_theme.py`: tema Kalimantan.
  - Isinya: sasirangan, ornamen Dayak, adegan khas, overlay pinggir dan pita bawah.
  - Juga stiker CTA "+ FOLLOW @alahtoblegh" yang muncul pada waktu `cta_times`.
- `kal_audio.py`: musik latar dan efek khas Kalimantan, lalu mix dengan narasi.
- `align.py`: menyamakan waktu fakta dengan suara lewat faster-whisper, supaya kartu fakta tepat 5 dan sinkron.
- `make_video2.py jobs/<slug>.json`: menjalankan seluruh proses.
  - Alur: narasi → alignment → spec → render → mix audio → kompres di bawah 3,7 MB.
  - Hasilnya `<slug>/<slug>-v6.mp4`.
- `scripts/mkjobs.py`: fungsi `build(provinsi, base_kv, data)` untuk membuat job JSON dan naskah.
  - Contoh data ada di `kalteng.py` dan `kalbar.py`.
  - Format setiap entri: `(slug, NAMA, [5 fakta], [6 adegan], [6 argumen adegan], emoji)`.

### Langkah setelah render
- **Cover:** `ffmpeg -ss 1.75` (frame kartu judul), simpan ke `covers/<slug>.jpg`. Pakai `scripts/covers.sh`.
- **Caption** disimpan di `captions.json`. Formatnya:

```
{Nama}, {Provinsi} — {fakta 1} {emoji} Masih ada 4 fakta lain, tonton sampai habis! Follow biar nggak ketinggalan! #{Nama} #{Provinsi} #Kalimantan #FaktaUnik #Indonesia #alahtoblegh
```

### Untuk pulau baru
1. Buat tema baru yang khas daerah itu (seperti `kal_theme.py`), dengan motif kain, ornamen adat, dan efek suara lokal.
2. Jangan pakai ulang tema Kalimantan.

---

## 5. Cara posting (TikTok + Facebook) lewat Buffer API

- **Akun Buffer:** akun alahtoblegh (guruhalvin), bukan konektor Buffer bawaan.
  - Konektor Buffer di Claude terhubung ke akun LAHLOKEN, jadi jangan dipakai untuk alahtoblegh.
  - Yang dipakai adalah **personal API key** milik akun alahtoblegh. Key ini saya tempel di bawah.
- **Endpoint:** GraphQL `https://api.buffer.com`, header `Authorization: Bearer <key>`.
- **Data akun:**
  - Organization `6b0976630662e38c3e16e49c`
  - Channel TikTok `6b12d7b28541f09ecb446965`
  - Channel Facebook Page `6b0ebb7a8541f09ecb084477`
- **Hosting video:**
  1. Salin mp4 ke repo `alahtoblegh-media` di folder `videos/kal_<slug>.mp4`, lalu push ke main.
  2. URL publiknya `https://raw.githubusercontent.com/tsabinadefne-bit/alahtoblegh-media/main/videos/<file>.mp4`.
- **Script posting:**
  - `bufjob/post.py <slug> tiktok|facebook <ISO dueAt +07:00>` membuat post terjadwal.
    - Pengaturannya: `mode customScheduled`, video asset dengan `metadata.thumbnailOffset 1750` sebagai cover, dan tipe Facebook `post`.
  - `bufjob/topup.py` mengisi slot kosong dari `bufjob/queues.json`.
- **Batasan paket gratis Buffer:** maksimal **10 post terjadwal per channel**. Batas ini per channel, YouTube tidak ikut menghitung.
  - Jadi jalankan `topup.py` kira-kira tiap 2 jam, bisa lewat `send_later` atau scheduled task.
- **Interval posting:**
  - TikTok: tiap 15 menit.
  - Facebook: tiap 60 menit. Facebook sering kena limit anti-spam Meta kalau rapat. Kalau muncul error limit, jarangkan lagi menjadi 1–2 jam.
- **Batasan TikTok:** TikTok pernah menolak posting lewat API kalau terlalu banyak dalam sehari ("tunggu 24 jam"). Kalau terjadi lagi, tunda dan coba lagi besok.
- **Izin:** saya sudah mengizinkan posting otomatis tanpa minta izin lagi. Wajib selalu pakai caption, hashtag, dan cover nama kota.
- **YouTube:** dilewati. Saya upload sendiri.
- **Alternatif kalau Buffer bermasalah:**
  - Chrome di laptop lewat TikTok Studio (https://www.tiktok.com/tiktokstudio/upload), dengan batas file 3,8 MB.
  - vidIQ hanya boleh 1 akun TikTok, dan slot itu dipakai akun "Sekarepe Dewek".
- **Preferensi saya:** alur kerja yang bisa jalan dari HP tanpa menyalakan komputer. Utamakan konektor/cloud.

---

## 6. Status saat serah terima (8 Des 2026, ±17:10 WIB)

- **Semua 49 video Kalimantan sudah dirender.**
  - Video, cover, dan caption ada di toolkit (jobs + captions).
  - mp4 sudah ada di repo `videos/kal_*.mp4`.
- **TikTok sudah tayang:** Bulungan, Malinau, Nunukan, Tana Tidung, Samarinda, Berau, Kutai Kartanegara, Kutai Timur, Kutai Barat.
- **TikTok terjadwal di Buffer:** Mahakam Ulu, Paser, Penajam Paser Utara, Banjarbaru, Banjar, Barito Kuala, HSS, HST, HSU, Tabalong (sampai sekitar 19:30 WIB).
- **TikTok sisa antrean (30):** Balangan, lalu Kotabaru dan seterusnya, termasuk seluruh Kalteng dan Kalbar. Urutannya ada di `bufjob/queues.json`.
- **Facebook terjadwal (tiap jam mulai 20:00 WIB):** Nunukan, Tana Tidung, Samarinda, Berau, Kukar, Kutim, Kubar, Mahakam Ulu, Bulungan, Malinau.
  - Bulungan dan Malinau sebelumnya gagal karena limit spam.
- **Facebook sisa antrean (39):** lihat `queues.json`.
- **Facebook backlog lama (belum dikirim):**
  - 10 draf Sulawesi di Buffer alahtoblegh: Wajo, Sinjai, Parepare, Takalar, Luwu Timur, Toraja Utara, Palopo, Luwu, Luwu Utara, Kendari.
  - 16 video Sultra.
  - Kirim pelan-pelan setelah antrean Kalimantan, berjarak 1–2 jam.
- **Langkah selanjutnya:**
  1. Jalankan `python3 /home/claude/bufjob/topup.py` tiap sekitar 2 jam sampai `queues.json` kosong.
  2. Setelah itu mulai pulau berikutnya. Saran: Sumatra, lalu Jawa, Bali-NTB, Maluku, Papua.
  3. Cek dulu video yang sudah ada di akun.

---

## 7. Preferensi umum saya

- Balas dalam bahasa Indonesia saja.
- Selesaikan sendiri, jangan menyuruh saya mengirim file atau melakukan langkah manual.
- Setiap video selesai, sertakan judul/caption dan hashtag untuk TikTok, Facebook, dan YouTube. Judul YouTube maksimal 100 karakter.
- Penghapusan permanen tetap minta konfirmasi saya dulu.
- Saya sensitif soal harga, jadi tawarkan opsi termurah dulu.

---

**Buffer API key alahtoblegh:** (tempel di sini)
