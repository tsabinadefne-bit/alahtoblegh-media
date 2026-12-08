import sys; sys.path.insert(0,'/tmp/kt'); from mkjobs import build
def C(n): return {'name':n}
def T(t): return {'text':t}
def Y(y,m='',d=None): return {'day':y,'month':m,'year':d}
P='KALIMANTAN TENGAH'
data=[
("barito-selatan","BARITO SELATAN",["Ibu kotanya Buntok, kota di tepi Sungai Barito!","Mottonya Dahani Dahanai Tuntung Tulus, dari bahasa Maanyan!","Di Buntok berdiri Tugu Pernyataan Kemerdekaan RI tahun 1947!","Luas wilayahnya sekitar 7.020 kilometer persegi!","Barito Selatan adalah kabupaten induk dari Barito Timur, yang mekar tahun 2002!"],
 ["capital","perisai","calendar","area","map","klotok"],[C("BUNTOK"),T("DAHANI DAHANAI"),Y("1947"),T("± 7.020 km²"),{},T("SUNGAI BARITO")],"🌊"),
("barito-timur","BARITO TIMUR",["Ibu kotanya Tamiang Layang, yang dilalui Sungai Sirau!","Mottonya Gumi Jari Janang Kalalawah, artinya jaya selamanya!","Ikonnya Tugu Gunung Perak di Tamiang Layang!","Barito Timur resmi mekar dari Barito Selatan pada tahun 2002!","Dulunya wilayah ini termasuk daerah inti Kerajaan Banjar, sampai dihapus Belanda tahun 1860!"],
 ["capital","perisai","mountain","calendar","palace","dayak"],[C("TAMIANG LAYANG"),T("JARI JANANG"),{},Y("2002"),{},{}],"⛰️"),
("barito-utara","BARITO UTARA",["Ibu kotanya Muara Teweh, di tepi Sungai Barito!","Mottonya Iya Mulik Bengkang Turan, artinya pantang menyerah sebelum berhasil!","Di Muara Teweh berdiri Monumen Panglima Batur, pahlawan Dayak!","Luas wilayahnya sekitar 10.152 kilometer persegi!","Ada Jembatan Pangulu Iban yang membentang di Muara Teweh!"],
 ["capital","perisai","dayak","area","bridge","klotok"],[C("MUARA TEWEH"),T("IYA MULIK"),{},T("± 10.152 km²"),{},T("SUNGAI BARITO")],"🌉"),
("gunung-mas","GUNUNG MAS",["Ibu kotanya Kuala Kurun, di tepi Sungai Kahayan!","Namanya berarti gunung emas, dan di sini memang ada tambang emas rakyat!","Mottonya Habangkalan Penyang Karuhei Tatau!","Gunung Mas dibentuk tahun 2002, mekar dari Kabupaten Kapuas!","Wilayahnya terdiri dari 12 kecamatan!"],
 ["capital","gold","perisai","calendar","districts","rainforest"],[C("KUALA KURUN"),{},T("HABANGKALAN"),Y("2002"),{'num':'12'},T("GUNUNG MAS")],"✨"),
("kapuas","KAPUAS",["Ibu kotanya Kuala Kapuas, sekitar 137 kilometer dari Palangka Raya!","Mottonya Tingang Menteng Panunjung Tarung!","Kapuas berdiri sebagai kabupaten lewat undang-undang tahun 1953!","Kapuas adalah kabupaten induk dari Pulang Pisau dan Gunung Mas!","Sawahnya luas, jadi salah satu lumbung padi Kalimantan Tengah!"],
 ["capital","perisai","calendar","map","sawah","enggang"],[C("KUALA KAPUAS"),T("TINGANG MENTENG"),Y("1953"),{},{},{}],"🌾"),
("katingan","KATINGAN",["Ibu kotanya Kasongan, di tepi Sungai Katingan!","Ikon kotanya Bundaran Durian di Kasongan!","Mottonya Penyang Hinje Simpei, artinya hidup rukun dan damai untuk sejahtera bersama!","Katingan dibentuk tahun 2002, mekar dari Kotawaringin Timur!","Luasnya sekitar 17.500 kilometer persegi!"],
 ["capital","food","perisai","calendar","area","klotok"],[C("KASONGAN"),{},T("PENYANG HINJE SIMPEI"),Y("2002"),T("± 17.500 km²"),T("SUNGAI KATINGAN")],"🍈"),
("kotawaringin-barat","KOTAWARINGIN BARAT",["Ibu kotanya Pangkalan Bun!","Di sini ada Taman Nasional Tanjung Puting, rumah para orangutan!","Ada Istana Kuning, istana Kesultanan Kutaringin!","Luas wilayahnya sekitar 10.759 kilometer persegi!","Kotawaringin Barat adalah kabupaten induk Lamandau dan Sukamara!"],
 ["capital","orangutan","palace","area","map","klotok"],[C("PANGKALAN BUN"),{},{},T("± 10.759 km²"),{},T("TANJUNG PUTING")],"🦧"),
("kotawaringin-timur","KOTAWARINGIN TIMUR",["Ibu kotanya Sampit, di tepi Sungai Mentaya!","Ikonnya ikan jelawat, sampai dibuat Taman Ikon Jelawat di tepi Mentaya!","Mottonya Habaring Hurung, artinya gotong royong dan saling membantu!","Kotawaringin Timur adalah kabupaten induk Katingan dan Seruyan!","Sampit adalah salah satu kota terbesar di Kalimantan Tengah!"],
 ["klotok","food","perisai","map","city","dayak"],[T("SUNGAI MENTAYA"),{},T("HABARING HURUNG"),{},{},{}],"🐟"),
("lamandau","LAMANDAU",["Ibu kotanya Nanga Bulik!","Mottonya Bahaum Bakuba, artinya selalu bermusyawarah dan bermufakat!","Lamandau diresmikan 4 Agustus 2002, mekar dari Kotawaringin Barat!","Luasnya sekitar 6.414 kilometer persegi!","Wilayahnya terdiri dari 8 kecamatan, 3 kelurahan, dan 85 desa!"],
 ["capital","perisai","calendar","area","districts","rainforest"],[C("NANGA BULIK"),T("BAHAUM BAKUBA"),Y("4","AGU","2002"),T("± 6.414 km²"),{'num':'8'},T("LAMANDAU")],"🤝"),
("murung-raya","MURUNG RAYA",["Murung Raya adalah kabupaten paling utara sekaligus terluas di Kalimantan Tengah!","Ibu kotanya Puruk Cahu!","Mottonya Tira Tangka Balang!","Di sini ada Bukit Raya setinggi 2.278 meter, puncak tertinggi di Kalimantan Tengah!","Murung Raya dibentuk lewat UU Nomor 5 Tahun 2002!"],
 ["map","capital","perisai","mountain","calendar","enggang"],[{},C("PURUK CAHU"),T("TIRA TANGKA BALANG"),{},Y("2002"),{}],"🏔️"),
("pulang-pisau","PULANG PISAU",["Ibu kotanya juga bernama Pulang Pisau!","Mottonya Handep Hapakat, artinya gotong royong dan mufakat!","Pulang Pisau dibentuk tahun 2002, mekar dari Kabupaten Kapuas!","Di sini ada Taman Nasional Sebangau, hutan rawa gambut rumah orangutan!","Ada Jembatan Tumbang Nusa, jalan layang panjang di atas rawa gambut!"],
 ["capital","perisai","calendar","orangutan","bridge","betang"],[C("PULANG PISAU"),T("HANDEP HAPAKAT"),Y("2002"),{},{},{}],"🌿"),
("sukamara","SUKAMARA",["Ibu kotanya Sukamara, yang dijuluki Kota Permata!","Mottonya Gawi Barinjam, artinya gotong royong untuk tujuan mulia!","Sukamara mekar dari Kotawaringin Barat lewat UU Nomor 5 Tahun 2002!","Luas wilayahnya sekitar 3.827 kilometer persegi!","Wilayahnya terdiri dari 5 kecamatan dan 32 desa!"],
 ["capital","perisai","calendar","area","districts","mosque"],[C("SUKAMARA"),T("GAWI BARINJAM"),Y("2002"),T("± 3.827 km²"),{'num':'5'},{}],"💎"),
("seruyan","SERUYAN",["Ibu kotanya Kuala Pembuang!","Mottonya Gawi Hatantiring, artinya bekerja bersama-sama!","Seruyan dibentuk 10 April 2002, dari wilayah barat Kotawaringin Timur!","Luas wilayahnya sekitar 16.404 kilometer persegi!","Kuala Pembuang punya bandara sendiri, Bandara Kuala Pembuang!"],
 ["capital","perisai","calendar","area","plane","sawit"],[C("KUALA PEMBUANG"),T("GAWI HATANTIRING"),Y("10","APR","2002"),T("± 16.404 km²"),{},{}],"✈️"),
]
print(build(P,24,data))
