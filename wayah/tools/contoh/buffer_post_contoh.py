import os
import json,urllib.request
K=os.environ['BUFFER_KEY']
def gql(q,v):
    r=urllib.request.Request('https://api.buffer.com',json.dumps({"query":q,"variables":v}).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+K})
    return json.load(urllib.request.urlopen(r))
M="""mutation($i:CreatePostInput!){ createPost(input:$i){ __typename ... on PostActionSuccess { post { id status dueAt } } ... on MutationError { message } } }"""
FB="6b16d6425ead0a865d4697bd"
B="https://raw.githubusercontent.com/tsabinadefne-bit/alahtoblegh-media/main/wayah/"
H="#suratterakhir #ceritahoror #hororkampung #kisahmistis #ceritabersambung #hororindonesia #wayahsendakala"
T={1:"SURAT TERAKHIR Bagian 1 – Pak Pos yang sudah meninggal masih mengantar surat tiap subuh… ✉️😨\n\nMbah Karto ditemukan tewas di sungai, katanya mabuk. Padahal ia tak pernah minum seteguk pun. Kini tiap subuh, bel sepedanya masih berbunyi, dan sepucuk surat muncul: \"Tanahmu tidak pernah dijual.\"\n\n"+H,
2:"SURAT TERAKHIR Bagian 2 – Akta tanah dicap jempol… sehari SETELAH pemiliknya meninggal 😱\n\nSurat dari Mbah Karto datang ke tiga rumah sekaligus. Laras menemukan kejanggalan di kantor desa: tanah warga dijual tanpa tanda tangan. Malam itu, bel sepeda berbunyi di belakang Joko…\n\n"+H,
3:"SURAT TERAKHIR Bagian 3 – Surat yang tak sempat diantar… dan malam di jembatan bambu 🌊\n\nTas pos Mbah Karto ditemukan tersangkut di rumpun bambu. Di dalamnya ada laporan pemalsuan sertifikat untuk Pak Camat. Kini Laras yang menyimpannya, dan seseorang sedang memutar gagang pintunya…\n\n"+H,
4:"SURAT TERAKHIR Bagian 4 (TAMAT) – Satu kata terakhir: \"Pulangkan.\" 😢\n\nSurat Mbah Karto akhirnya sampai ke Pak Camat. Joko mengaku: dialah yang memalsukan sertifikat dan mendorong pamannya ke sungai. Tanah warga kembali, dan nama baik Mbah Karto akhirnya bersih 🥲\n\n#suratterakhir #ceritahoror #hororkampung #kisahharu #tamat #hororindonesia #wayahsendakala"}
D={1:"23:10",2:"23:20",3:"23:40",4:"23:50"}
for p in (1,2,3,4):
    i={"channelId":FB,"text":T[p],"schedulingType":"automatic","needsApproval":False,"mode":"customScheduled",
       "dueAt":f"2026-12-07T{D[p]}:00+07:00",
       "assets":[{"video":{"url":B+f"surat_terakhir_{p}.mp4","metadata":{"thumbnailOffset":600}}}],
       "metadata":{"facebook":{"type":"post"}}}
    print(p,json.dumps(gql(M,{"i":i}))[:300])
