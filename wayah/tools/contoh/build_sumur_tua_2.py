import json,re,difflib,subprocess
W=json.load(open('words.json'))
N={1:"Sepuluh tahun aku menunggu di dasar sumur. Malam itu... akhirnya ada yang mendengar.",
2:"Nanda keluar membawa lampu teplok. Tangannya gemetar.",
3:"Tali timba bergerak sendiri. Kriet... kriet... Timba naik pelan dari kegelapan.",
5:"Timba sampai di bibir sumur. Isinya air merah... dan sebuah peci hitam yang basah.",
6:"Nanda mengenalinya. Peci itu milikku. Peci yang kupakai di malam aku menghilang.",
8:"Lampu teplok padam. Nanda berlari masuk dan mengunci pintu sampai subuh.",
9:"Pagi itu, Nanda membawa peci itu ke surau. Mencari satu orang yang dulu paling dekat denganku. Pak Udin.",
10:"Pak Udin terdiam lama. Jarinya mengusap pinggiran peci itu.",
13:"Pak Udin menoleh ke kiri dan ke kanan. Lalu ia bercerita dengan suara pelan.",
14:"Sepuluh tahun lalu, Wiryo belum jadi kepala desa. Ia pengusaha dari kota yang ingin membeli tanah di ujung kampung.",
15:"Di bawah tanah itu, ada sumber air terbesar di kampung ini. Akulah yang menemukannya.",
16:"Wiryo menawarkan uang banyak. Ia ingin aku menunjukkan titik sumbernya.",
17:"Aku menolak. Kalau sumber itu disedot pabrik, sumur-sumur warga akan mati.",
19:"Seminggu kemudian, Wiryo menyebar kabar. Ruslan kabur karena utang.",
20:"Tak lama, pabrik air berdiri. Dan Wiryo terpilih jadi kepala desa.",
21:"Nanda pulang dengan dada sesak. Di jalan, ia melihat antrean panjang di depan pabrik.",
22:"Warga yang sumurnya kering, kini harus membeli air. Harganya naik setiap minggu.",
24:"Bu Sumi ada di antrean itu. Ia melihat Nanda, lalu meludah ke tanah.",
26:"Nanda tidak membalas. Ia hanya menatap pagar tinggi pabrik itu.",
27:"Di balik pagar itu, ada sesuatu yang sepuluh tahun disembunyikan.",
28:"Malam harinya, Nanda mengendap ke belakang pabrik. Peta sumurku ada di tangannya.",
29:"Dari celah pagar, ia melihat sumur tua yang ditutup cor beton. Tepat di titik tanda silang merah.",
30:"Di atas tutup beton itu, ada bekas cakaran. Seperti jari-jari... yang mencakar dari dalam.",
31:"Tiba-tiba, sorot senter menyilaukan matanya.",
33:"Nanda diseret ke pos jaga. Tak lama, sebuah mobil hitam datang.",
34:"Pak Kades Wiryo turun. Senyumnya masih sama. Tenang.",
36:"Nanda dilepas. Tapi saat ia berbalik, Wiryo berbisik pada satpamnya.",
38:"Wiryo mengira tidak ada yang mendengar. Tapi air di bawah kakinya mendengar semuanya. Dan air... selalu membawa suara padaku.",
39:"Pagi berikutnya, sumur di belakang rumah Nanda ikut berubah merah.",
40:"Nanda menatap airnya lama. Di permukaan, muncul bayangan lelaki tua berpeci. Menunjuk ke satu arah.",
41:"Ke arah surau.",
42:"Di peta, dekat surau, ada sumur yang kugambar dengan garis putus-putus. Sumur mati yang sudah lama ditimbun. Dan dari sumur itu, ada aliran air di bawah tanah... lurus ke sumber di bawah pabrik.",
44:"Nanda menemui Pak Udin lagi. Kali ini, ia menunjukkan peta itu.",
46:"Tengah malam, mereka menggali di belakang surau. Tanahnya gembur. Seperti pernah ditimbun ulang.",
47:"Satu meter. Dua meter. Lalu cangkul Pak Udin membentur batu bata tua. Bibir sumur.",
48:"Lubang itu gelap dan dingin. Dari bawah, terdengar suara air mengalir.",
49:"Pak Udin mengikat tali di pinggang Nanda. Pelan-pelan, Nanda turun membawa senter.",
50:"Di dasar sumur, ada lorong sempit. Airnya setinggi lutut. Dingin seperti es.",
51:"Senter Nanda menyorot sesuatu di dinding lorong. Sebuah cangkul tua. Gagangnya diukir satu nama. Ruslan.",
53:"Air di lorong tiba-tiba bergerak. Pelan... lalu makin deras. Naik sampai ke pinggang.",
54:"Nanda menarik tali, memberi tanda. Tapi tali itu terasa ringan.",
55:"Di atas, Pak Udin tidak menjawab. Yang terdengar justru langkah kaki... dan bunyi pisau memotong tali.",
56:"Tali jatuh ke air. Senter Nanda berkedip... lalu padam.",
57:"Lalu dalam gelap itu... ada tangan dingin yang menggenggam tangan Nanda."}
chunks={'n1':[1,2,3,5,6,8,9,10,13,14,15,16,17,19,20,21,22],'n2':[24,26,27,28,29,30,31,33,34,36,38,39,40,41,42],'n3':[44,46,47,48,49,50,51,53,54,55,56,57]}
norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
dur=lambda p:float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout)
D={n:dur(f'aud/{n}.mp3') for n in chunks}
off={'n1':0,'n2':D['n1'],'n3':D['n1']+D['n2']}
rng={}
for n,sc in chunks.items():
    ws=W[n]; wt=[norm(w[0]) for w in ws]
    toks=[];own=[]
    for s in sc:
        for t in N[s].replace('-',' ').split():
            t=norm(t)
            if t: toks.append(t); own.append(s)
    sm=difflib.SequenceMatcher(None,toks,wt,autojunk=False)
    t2w={}
    for a,b,k in sm.get_matching_blocks():
        for i in range(k): t2w[a+i]=b+i
    starts=[]
    for s in sc:
        idxs=[i for i,o in enumerate(own) if o==s]
        wi=None
        for i in idxs[:4]:
            if i in t2w: wi=t2w[i]-(i-idxs[0]); break
        wi=max(0,min(wi if wi is not None else 0,len(ws)-1))
        starts.append(wi)
    cuts=[]
    for k,wi in enumerate(starts):
        c=0.0 if k==0 else round((ws[wi-1][2]+ws[wi][1])/2,2)
        cuts.append(c)
    cuts.append(D[n])
    for k,s in enumerate(sc): rng[s]=[round(cuts[k]+off[n],2),round(cuts[k+1]+off[n],2)]
    print(n,[(s,rng[s][1]-rng[s][0]) for s in sc])
DL={4:("Siapa... siapa di bawah sana?","NANDA"),7:("Nduk... jangan percaya... Wiryo...","SUARA DARI SUMUR"),
11:("Ini peci Mbah Ruslan.\nSaya sendiri yang membelikannya, waktu Lebaran.","PAK UDIN"),
12:("Pak Udin... malam Mbah hilang,\nsebenarnya apa yang terjadi?","NANDA"),
18:("Malam itu Mbah dijemput orang-orang Wiryo.\nKatanya mau mengecek sumur baru.\nMbah tidak pernah pulang.","PAK UDIN"),
23:("Kemarin lima ribu, sekarang delapan ribu sejeriken!\nMau mencekik kita?!","WARGA"),
25:("Gara-gara keluargamu,\ncucuku sampai mandi pakai air beli.","BU SUMI"),
32:("Hei! Siapa itu?! Jangan bergerak!","SATPAM"),
35:("Nak Nanda. Kakekmu dulu juga suka mengintip tanah orang.\nPulanglah... jangan bikin malu keluargamu lagi.","PAK KADES"),
37:("Awasi dia.\nJangan sampai dia menggali apa-apa.","PAK KADES"),
43:("Mbah ingin aku turun...\nlewat sumur itu.","NANDA"),
45:("Sumur itu sudah lama ditimbun.\nKalau Nak Nanda yakin... saya bantu.","PAK UDIN"),
52:("Mbah... Mbah ada di sini?","NANDA"),58:("Nduk... akhirnya kau datang.","SUARA DARI SUMUR")}
def wrap(t,mx=50):
    out=[];line=''
    for w in t.split():
        if len(line)+len(w)+1>mx and line: out.append(line); line=w
        else: line=(line+' '+w).strip()
    out.append(line); return '\n'.join(out)
sc=[]
for i in range(1,59):
    if i in DL:
        t,s=DL[i]; e={"img":min(i,57),"kind":"d","a":f"aud/d{i:02d}.mp3","t":t,"spk":s}
    else:
        e={"img":i,"kind":"n","a":rng[i],"t":wrap(N[i]),"pad":0.8}
    if i==3: e["sfx"]=["aud/well.mp3",0.0,5.0,0.5,0.3]
    if i==47: e["sfx"]=["aud/dig.mp3",0.0,6.0,0.6,0.0]
    if i==55: e["sfx"]=["aud/cut.mp3",0.0,5.0,0.7,2.0]
    if i==58: e["pad"]=1.5
    sc.append(e)
cfg={"part":2,"series":"SUMUR TUA","next":"BAGIAN 3","title_img":3,"title_sfx":["aud/well.mp3",0.0,2.0],
"flicker":[2,4,6,8,43,44,46,47],"shake":[31,32,53,55,56],"scenes":sc}
json.dump(cfg,open('p2.json','w'),ensure_ascii=False,indent=0)
