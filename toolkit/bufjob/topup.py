# fill free Buffer slots (max 10 scheduled per channel); tiktok every 15 min, facebook every 60 min
import json,sys,datetime
sys.path.insert(0,'/home/claude/bufjob'); from post import gql,post,CH
Q=json.load(open('/home/claude/bufjob/queues.json'))
GAP={'tiktok':15,'facebook':60}
tz=datetime.timezone(datetime.timedelta(hours=7)); now=datetime.datetime.now(tz)
for ch in ['tiktok','facebook']:
    d=gql('query($c:[ChannelId!]){ posts(input:{organizationId:"6b0976630662e38c3e16e49c", filter:{status:[scheduled], channelIds:$c}}, first:20){ edges{ node{ dueAt } } } }',{'c':[CH[ch]]})
    dues=sorted(datetime.datetime.fromisoformat(e['node']['dueAt'].replace('Z','+00:00')) for e in d['data']['posts']['edges'])
    last=dues[-1] if dues else now
    free=10-len(dues)
    while free>0 and Q[ch]:
        last=max(last+datetime.timedelta(minutes=GAP[ch]), now+datetime.timedelta(minutes=5))
        s=Q[ch][0]; r=post(s,ch,last.astimezone(tz).isoformat())['data']['createPost']
        print(ch,s,last.astimezone(tz).strftime('%d %H:%M'),r['__typename'],r.get('message',''))
        if r['__typename']!='PostActionSuccess': break
        Q[ch].pop(0); free-=1
json.dump(Q,open('/home/claude/bufjob/queues.json','w'))
print('left', {k:len(v) for k,v in Q.items()})
