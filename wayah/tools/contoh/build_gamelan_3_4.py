import json,re,difflib,subprocess,sys
d=sys.argv[1]; P=3 if d=='gm3' else 4
W=json.load(open(f'/home/claude/{d}/words.json'))
if P==3:
  N={1:"Tarno lari dari balai desa. Menjerit. Menabrak pagar. Lalu jatuh di jalan tanah.",
  2:"Subuh itu, warga menemukannya meringkuk di bawah kentongan pos ronda. Matanya kosong.",
  4:"Sekar dan Mbah Joyo mendengarnya. Tapi sebelum Tarno bicara lebih jauh, Pak Kades datang.",
  6:"Siang harinya, mobil hitam Juragan Danu berhenti di depan rumahku. Rumah yang kini ditempati Sekar.",
  8:"Ia meletakkan amplop tebal di meja. Sekar mendorongnya kembali. Persis seperti yang dulu kulakukan.",
  9:"Malam itu, Sekar duduk di depan lemari jatiku. Mencari apa saja yang bisa jadi bukti.",
  10:"Di laci paling bawah, ada buku tulis tua. Serat tembang. Tulisan tanganku sendiri.",
  11:"Halaman terakhirnya berjudul Pangeling. Tembang pengingat. Kutulis sehari sebelum pentas terakhirku.",
  12:"Di bawahnya ada satu kalimat. Kalau aku hilang... tembangkan ini di depan beringin.",
  13:"Malam itu juga, Sekar membawa buku itu ke rumah Mbah Joyo.",
  17:"Subuh. Kabut turun di punden. Dua alat berat sudah berdiri di depan beringin.",
  18:"Juragan Danu dan Pak Kades menunggu di samping mobil. Tarno tidak kelihatan.",
  19:"Sekar berdiri sendirian di antara akar beringin. Memeluk serat tembangku.",
  21:"Mesin dinyalakan. Cakar besi terangkat tinggi.",
  22:"Lalu dari arah balai desa... gong berbunyi. Sekali. Keras.",
  23:"Untuk pertama kalinya... gamelan itu berbunyi di siang hari."}
  DL={3:("Bukan aku... Juragan yang nyuruh...\nAku cuma yang menggali...","TARNO"),
  5:("Sudah, sudah. Tarno ini kebanyakan minum.\nBawa pulang!","PAK KADES"),
  7:("Nduk, simbahmu sudah tenang di Jakarta.\nJangan bikin cerita.\nBesok pagi, alat berat datang.","JURAGAN DANU"),
  14:("Simbahmu selalu bilang...\ntembang bisa membangunkan yang tidur.","MBAH JOYO"),
  15:("Tapi aku tidak bisa nembang, Mbah.","SEKAR"),
  16:("Darah sinden mengalir di tubuhmu, Nduk.\nBesok pagi, kendangku ikut.","MBAH JOYO"),
  20:("Minggir! Atau ikut ditimbun!","JURAGAN DANU")}
  NS=23; SFX={21:["aud/mesin.mp3",0.0,5.0,0.55,0.2],22:["aud/gong.mp3",0.0,8.0,0.9,2.2],23:["aud/gamelan.mp3",0.0,12.0,0.55,0.3]}
  cfg=dict(part=3,series="GAMELAN",next="BAGIAN 4",title_img=23,title_sfx=["aud/gong.mp3",0.0,2.0],flicker=[9,10,11,12,13,14,15,16],shake=[1,21,22])
  MIR=[]
else:
  N={1:"Gong kedua berbunyi. Lalu bonang. Saron. Gamelan di balai desa dimainkan tanpa penabuh, di bawah matahari pagi.",
  2:"Warga berhamburan keluar rumah. Mereka berbondong-bondong ke punden, mengikuti suara itu.",
  3:"Mbah Joyo datang memanggul kendang tuanya. Ia duduk di samping Sekar, dan mulai menabuh.",
  4:"Sekar membuka serat tembangku. Suaranya gemetar... lalu mengalun.",
  6:"Mesin alat berat tersendat. Lalu mati. Keduanya. Bersamaan.",
  7:"Angin bertiup dari arah beringin. Akar-akarnya bergetar.",
  8:"Tanah di antara akar itu perlahan amblas. Terbuka. Dan di dalamnya... sanggul putih. Kebaya lurik. Aku.",
  9:"Warga menjerit. Ada yang jatuh berlutut. Ada yang menangis.",
  10:"Dari kerumunan, Tarno muncul. Pucat. Gemetar. Ia berlutut di depan liang itu.",
  12:"Semua mata menoleh ke Pak Kades. Wajahnya pucat pasi.",
  13:"Juragan Danu bergegas ke mobilnya. Tapi mesinnya tak mau menyala. Gong berbunyi sekali lagi.",
  14:"Warga mengepung mobil itu. Tak lama, sirene polisi terdengar dari ujung jalan.",
  15:"Hari itu juga, Juragan Danu, Pak Kades, dan Tarno dibawa pergi.",
  17:"Seminggu kemudian, aku dimakamkan dengan layak. Di punden, di bawah beringin, bersama para leluhur.",
  18:"Proyek wisata dibatalkan. Punden ditetapkan sebagai tanah adat. Tak boleh dijual, selamanya.",
  19:"Malam itu, jam satu, gong berbunyi untuk terakhir kalinya. Sekar dan Mbah Joyo datang ke balai.",
  20:"Di kelir wayang, bayanganku muncul. Bersanggul. Tersenyum. Lalu membungkuk, seperti menutup pentas.",
  22:"Bayangan itu memudar. Gamelan diam.",
  23:"Sekarang, setiap malam Jumat, ada sinden muda nembang di balai desa. Namanya Sekar.",
  24:"Dan gong itu... tidak pernah lagi berbunyi sendiri."}
  DL={5:("♪ Wringin tuwa, eling-elingen...\nsing turu, tangiya... ♪","SEKAR"),
  11:("Ampun, Mbah Pariyem...\nJuragan Danu yang bayar aku.\nPak Kades yang mengantar Mbah malam itu!","TARNO"),
  16:("Ternyata Mbah Pariyem\ntidak pernah ke Jakarta... Ya Allah...","BU LURAH"),
  21:("Matur nuwun, Nduk.\nSekarang... tembangku sudah sampai.","SUARA MBAH PARIYEM")}
  NS=24; SFX={1:["aud/gamelan.mp3",0.0,14.0,0.5,0.0],6:["aud/mesin.mp3",6.0,14.0,0.6,0.0],13:["aud/gong.mp3",0.0,8.0,0.85,3.5],19:["aud/gong.mp3",0.0,8.0,0.8,2.0]}
  cfg=dict(part=4,series="GAMELAN",next="SEKIAN",end_title="Tamat",title_img=4,title_sfx=["aud/gong.mp3",0.0,2.0],flicker=[3,4,5,19,20,21,22,23],shake=[6,8,9,13])
  MIR=[3]
norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
D=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f'/home/claude/{d}/aud/narasi.mp3'],capture_output=True,text=True).stdout)
sc_=sorted(N); ws=W; wt=[norm(w[0]) for w in ws]
toks=[];own=[]
for s in sc_:
  for t in N[s].replace('-',' ').split():
    t=norm(t)
    if t: toks.append(t); own.append(s)
sm=difflib.SequenceMatcher(None,toks,wt,autojunk=False); t2w={}
for a,b,k in sm.get_matching_blocks():
  for i in range(k): t2w[a+i]=b+i
starts=[]
for s in sc_:
  idxs=[i for i,o in enumerate(own) if o==s]; wi=None
  for i in idxs[:4]:
    if i in t2w: wi=t2w[i]-(i-idxs[0]); break
  starts.append(max(0,min(wi if wi is not None else 0,len(ws)-1)))
cuts=[0.0]+[round((ws[wi-1][2]+ws[wi][1])/2,2) for wi in starts[1:]]+[D]
rng={s:[cuts[k],cuts[k+1]] for k,s in enumerate(sc_)}
print([(s,round(rng[s][1]-rng[s][0],1)) for s in sc_])
def wrap(t,mx=42):
  out=[];line=''
  for w in t.split():
    if len(line)+len(w)+1>mx and line: out.append(line); line=w
    else: line=(line+' '+w).strip()
  out.append(line); return '\n'.join(out)
sc=[]
for i in range(1,NS+1):
  if i in DL: t,s=DL[i]; e={"img":i,"kind":"d","a":f"aud/d{i:02d}.mp3","t":t,"spk":s}
  else: e={"img":i,"kind":"n","a":rng[i],"t":wrap(N[i]),"pad":0.8}
  if i in SFX: e["sfx"]=SFX[i]
  if i in MIR: e["mirror"]=True
  sc.append(e)
sc[-1]["pad"]=1.8
cfg["scenes"]=sc
json.dump(cfg,open(f'/home/claude/{d}/p.json','w'),ensure_ascii=False,indent=0)
