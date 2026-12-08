import json,sys,re
src,ids,out=sys.argv[1],sys.argv[2].split(','),sys.argv[3]
raw=open(src).read()
try:
    j=json.loads(raw); txt=''.join(x.get('text','') for x in j) if isinstance(j,list) else raw
except Exception: txt=raw
found={}
def walk(o):
    if isinstance(o,dict):
        if o.get('id') and o.get('content_url'): found[o['id']]=(o['content_url'],o.get('status'))
        for v in o.values(): walk(v)
    elif isinstance(o,list):
        for v in o: walk(v)
for m in re.finditer(r'\{\n  "flow_id".*?\n\}(?=\n|$)',txt,re.S):
    try: walk(json.loads(m.group(0)))
    except Exception as e: pass
if not found:
    walk(json.loads(txt))
with open(out,'w') as f:
    for i,g in enumerate(ids,1):
        if g not in found: print('MISSING',i,g); continue
        u,s=found[g]
        if s!='completed': print('status',i,s)
        f.write(f'url = "{u}"\noutput = "img/s{i:02d}.webp"\n')
print(len(found),'found')
