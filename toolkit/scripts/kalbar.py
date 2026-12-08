import sys; sys.path.insert(0,'/tmp/kt'); from mkjobs import build
def C(n): return {'name':n}
def T(t): return {'text':t}
def Y(y,m='',d=None): return {'day':y,'month':m,'year':d}
P='KALIMANTAN BARAT'
data=[
("bengkayang","BENGKAYANG",["Ibu kotanya Bengkayang, sekitar 217 kilometer dari Pontianak!","Mottonya Adil Ka' Talino, artinya adil terhadap sesama!","Luas wilayahnya sekitar 5.396 kilometer persegi!","Bengkayang berbatasan langsung dengan Sarawak, Malaysia!","Bengkayang mekar dari Kabupaten Sambas pada tahun 1999!"],
 ["capital","perisai","area","map","calendar","dayak"],[C("BENGKAYANG"),T("ADIL KA' TALINO"),T("± 5.396 km²"),{},Y("1999"),{}],"🛡️"),
("kapuas-hulu","KAPUAS HULU",["Ibu kotanya Putussibau!","Ada Taman Nasional Danau Sentarum, kawasan konservasi lahan basah terbesar di Indonesia!","Danau Sentarum jadi penyangga air Sungai Kapuas, sungai terpanjang di Indonesia!","Kapuas Hulu punya dua taman nasional sekaligus, Danau Sentarum dan Betung Kerihun!","UNESCO menetapkan kawasan ini sebagai cagar biosfer dunia!"],
 ["capital","lake","klotok","rainforest","award","enggang"],[C("PUTUSSIBAU"),{},T("SUNGAI KAPUAS"),T("BETUNG KERIHUN"),{},{}],"🏞️"),
("kayong-utara","KAYONG UTARA",["Ibu kotanya Sukadana!","Kayong Utara mekar dari wilayah utara Kabupaten Ketapang!","Di sini ada Taman Nasional Gunung Palung, rumah orangutan!","Ada Kepulauan Karimata, gugusan pulau di Selat Karimata!","Tahun 2016, puncak Sail Selat Karimata digelar di Pantai Pulau Datok, Sukadana!"],
 ["capital","map","orangutan","islands","beach","klotok"],[C("SUKADANA"),{},{},{},{},T("SELAT KARIMATA")],"🏝️"),
("ketapang","KETAPANG",["Ibu kotanya juga bernama Ketapang!","Namanya diambil dari nama pohon ketapang!","Mottonya Ketapang ASRI: aman, sehat, ramah, indah!","Ketapang menjadi kabupaten otonom pada tahun 1956!","Ketapang adalah kabupaten terluas di Kalimantan Barat!"],
 ["capital","rainforest","perisai","calendar","map","dayak"],[C("KETAPANG"),T("POHON KETAPANG"),T("KETAPANG ASRI"),Y("1956"),{},{}],"🌳"),
("kubu-raya","KUBU RAYA",["Ibu kotanya Sungai Raya!","Kubu Raya dibentuk lewat UU Nomor 35 Tahun 2007!","Dulunya wilayah ini bagian dari Kabupaten Pontianak!","Bandara Supadio, bandara utama Kalimantan Barat, ada di Kubu Raya!","Tradisi Robo-robo juga meriah dirayakan di Kubu Raya!"],
 ["capital","calendar","map","plane","festival","mangrove"],[C("SUNGAI RAYA"),Y("2007"),{},{},{},{}],"✈️"),
("landak","LANDAK",["Ibu kotanya Ngabang!","Landak resmi berdiri tahun 1999, mekar dari Kabupaten Pontianak!","Luas wilayahnya sekitar 9.909 kilometer persegi!","Di Ngabang ada Keraton Kerajaan Landak, peninggalan Kerajaan Ismahayana!","Ada Air Terjun Riam Dait yang jadi wisata andalan!"],
 ["capital","calendar","area","palace","waterfall","dayak"],[C("NGABANG"),Y("1999"),T("± 9.909 km²"),{},{},{}],"💧"),
("melawi","MELAWI",["Ibu kotanya Nanga Pinoh, di pertemuan Sungai Melawi dan Sungai Pinoh!","Melawi mekar dari Kabupaten Sintang lewat UU Nomor 34 Tahun 2003!","Luas wilayahnya sekitar 10.640 kilometer persegi!","Di pusat kota berdiri patung pejuang Apang Semangai!","Setiap tahun digelar Pekan Gawai Dayak di Nanga Pinoh!"],
 ["capital","calendar","area","dayak","festival","klotok"],[C("NANGA PINOH"),Y("2003"),T("± 10.640 km²"),{},{},T("SUNGAI MELAWI")],"🌾"),
("mempawah","MEMPAWAH",["Ibu kotanya Mempawah, di pesisir barat Kalimantan!","Luasnya sekitar 2.797 kilometer persegi!","Di sinilah tradisi Robo-robo, digelar setiap Rabu terakhir bulan Safar!","Robo-robo memperingati kedatangan Opu Daeng Menambon tahun 1737, diiringi 40 perahu!","Ada Pelabuhan Internasional Kijing di Mempawah!"],
 ["capital","area","festival","ship","harbor","mangrove"],[C("MEMPAWAH"),T("± 2.797 km²"),{},{},{},{}],"⛵"),
("sambas","SAMBAS",["Ibu kotanya juga bernama Sambas!","Ada Istana Alwatzikhoebillah, istana Kesultanan Sambas!","Istana yang berdiri sekarang dibangun tahun 1933 sampai 1935!","Masjid Jami Sultan Muhammad Syafiuddin II di sini dibangun tahun 1885!","Makanan khasnya bubur pedas Sambas!"],
 ["capital","palace","calendar","mosque","food","klotok"],[C("SAMBAS"),{},Y("1933"),{},{},T("SUNGAI SAMBAS")],"🍲"),
("sanggau","SANGGAU",["Ibu kotanya juga bernama Sanggau!","Mottonya Sanggau Permai!","Di sini ada Entikong, gerbang perbatasan Indonesia dan Malaysia!","Gedung PLBN Entikong yang baru diresmikan akhir 2016!","Ada Air Terjun Pancur Aji yang jadi wisata andalan!"],
 ["capital","perisai","map","calendar","waterfall","dayak"],[C("SANGGAU"),T("SANGGAU PERMAI"),{},Y("2016"),{},{}],"🛂"),
("sekadau","SEKADAU",["Ibu kotanya Sekadau, di tepi Sungai Kapuas!","Sekadau mekar dari Kabupaten Sanggau lewat UU Nomor 34 Tahun 2003!","Ikonnya Lawang Kuari, sampai dijuluki Bumi Lawang Kuari!","Lawang artinya pintu, sedangkan kuari adalah nama pohon di muara Sungai Sekadau!","Sekadau berjarak sekitar 243 kilometer dari Pontianak!"],
 ["capital","calendar","cave","rainforest","map","betang"],[C("SEKADAU"),Y("2003"),{},T("POHON KUARI"),{},{}],"🚪"),
("sintang","SINTANG",["Ibu kotanya Sintang, di pertemuan Sungai Kapuas dan Sungai Melawi!","Ada Bukit Kelam, yang disebut-sebut batu monolit terbesar di dunia!","Tinggi Bukit Kelam sekitar 1.002 meter!","Legendanya, Bukit Kelam diangkat oleh raksasa bernama Bujang Beji!","Ada Rumah Betang Ensaid Panjang yang terkenal!"],
 ["capital","mountain","area","dayak","betang","klotok"],[C("SINTANG"),{},T("1.002 m"),{},{},T("SUNGAI KAPUAS")],"⛰️"),
]
print(build(P,37,data))
