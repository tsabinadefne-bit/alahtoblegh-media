import json,sys,urllib.request,datetime
K=open('/home/claude/.buffer_key').read().strip()
CAP=json.load(open('/home/claude/gorontalo/captions.json'))
CH={'tiktok':'6b12d7b28541f09ecb446965','facebook':'6b0ebb7a8541f09ecb084477'}
RAW='https://raw.githubusercontent.com/tsabinadefne-bit/alahtoblegh-media/main/'
M='''mutation($i:CreatePostInput!){ createPost(input:$i){ __typename ... on PostActionSuccess { post { id dueAt status } } ... on MutationError { message } } }'''
def gql(q,v):
    r=urllib.request.Request('https://api.buffer.com',data=json.dumps({'query':q,'variables':v}).encode(),headers={'Authorization':'Bearer '+K,'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(r,timeout=60))
def post(slug,ch,due):
    i={'channelId':CH[ch],'text':CAP[slug],'mode':'customScheduled','schedulingType':'automatic','needsApproval':False,'dueAt':due,
       'assets':[{'video':{'url':RAW+f'videos/kal_{slug}.mp4','metadata':{'thumbnailOffset':1750}}}]}
    if ch=='facebook': i['metadata']={'facebook':{'type':'post'}}
    return gql(M,{'i':i})
if __name__=='__main__':
    print(json.dumps(post(sys.argv[1],sys.argv[2],sys.argv[3])))
