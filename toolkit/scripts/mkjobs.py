import json, sys
KPAL=json.load(open("/home/claude/gorontalo/kal_palettes.json"))
SKY=["day","sunset","dawn","day","night","sunset","day","dawn","sunset","day","dawn","day"]
CAP=["sticky","postcard","bubble","strip","postcard","sticky","strip","bubble","postcard","sticky","bubble","strip"]
TIT=["stamp","hang","bounce","hang","stamp","bounce","stamp","hang","bounce","stamp","hang","bounce"]
TF=["lilita","luckiest","titan","bungee","bangers","archivo","luckiest","lilita","titan","bangers","bungee","luckiest"]
BF=["baloo","fredoka","patrick","baloo","fredoka","poppins","patrick","baloo","fredoka","patrick","baloo","fredoka"]
TR=[["tear","flip"],["iris","zoom"],["slide","iris"],["zoom","tear"],["flip","slide"],["iris","tear"],["tear","zoom"],["slide","flip"],["zoom","iris"],["flip","tear"],["iris","slide"],["tear","iris"]]
COMMON={"Ibu","Sejak","Di","Ada","Dijuluki","Luas","Luasnya","Wilayahnya","Mottonya","Julukannya","Ekonominya","Garis","Ikon","Ikonnya","Ini","Dulu","Dulunya","Namanya","Maskotnya","Hari","Kuala","Pantai"}
def low(s):
    w=s.split()[0].strip(",:")
    return s[0].lower()+s[1:] if w in COMMON and w not in ("Kuala","Pantai") else s
def build(prov, base_kv, data):
    out=[]
    for k,(slug,city,facts,scenes,args,em) in enumerate(data):
        kv=base_kv+k; name=city.title(); P=prov.title()
        f=[x for x in facts]
        script=(f"[excited] {city}! {P}! Ini lima faktanya! [curious] Yang pertama — {low(f[0])} [proudly] Yang kedua: {low(f[1])} "
                f"[surprised] Yang ketiga — {low(f[2])} Yang keempat: {low(f[3])} [happy] Dan yang kelima: {low(f[4])} "
                f"[warmly] Pernah ke {name}? Tulis di komentar! [excited] Dan jangan lupa follow alahtoblegh, biar nggak ketinggalan fakta daerah lainnya!")
        j=dict(slug=slug,city=city,subtitle=prov,palette_idx=0,title_scene="mountain",scenes=scenes,facts=facts,
          ending=f"Pernah ke {name}? Tulis di komentar, dan follow @alahtoblegh biar nggak ketinggalan fakta daerah lainnya!",
          script=script,scene_args=args,palette=KPAL[kv%6],emoji=em,
          style=dict(sky=SKY[k%12],cap=CAP[k%12],title=TIT[k%12],tfont=TF[k%12],bfont=BF[k%12],trans=TR[k%12],num="big",theme="kalimantan",kvar=kv))
        json.dump(j,open(f"/home/claude/gorontalo/jobs/{slug}.json","w"),ensure_ascii=False,indent=1); out.append(slug)
    return out
