import json,sys,time,urllib.request as u
B='http://127.0.0.1:8090'
def post(path,body,h={}):
    r=u.Request(B+path,json.dumps(body).encode(),{'Content-Type':'application/json',**h}); t=time.time()
    try:
        with u.urlopen(r,timeout=600) as f: return json.load(f),time.time()-t
    except u.HTTPError as e: return {'HTTP':e.code,'body':e.read().decode()[:400]},time.time()-t
def get(p,h={}):
    try:
        with u.urlopen(u.Request(B+p,headers=h),timeout=20) as f: d=f.read(); return f.status,f.headers.get('content-type'),len(d),d[:160]
    except u.HTTPError as e: return e.code,'','',e.read()[:120]
for p in ['/health','/v1/models','/']: print(p,get(p))
m=[{'role':'user','content':'In one sentence: what is a hash map?'}]
d,t=post('/v1/chat/completions',{'model':'qwen4','messages':m}); print('chat think',round(t,2),json.dumps(d)[:900])
d,t=post('/v1/chat/completions',{'model':'qwen4','messages':m,'reasoning_effort':'none'}); print('chat effort none',round(t,2),json.dumps(d.get('choices',d))[:500])
d,t=post('/v1/chat/completions',{'model':'anything','messages':m,'reasoning_effort':'none','max_tokens':30}); print('other model name',json.dumps(d)[:300])
tool=[{'type':'function','function':{'name':'read_file','description':'Read a file','parameters':{'type':'object','properties':{'path':{'type':'string'}},'required':['path']}}}]
d,t=post('/v1/chat/completions',{'model':'qwen4','messages':[{'role':'user','content':'Open src/main.py and tell me what it does.'}],'tools':tool}); print('tool',round(t,2),json.dumps(d.get('choices',d))[:700])
d,t=post('/v1/messages',{'model':'qwen4','max_tokens':400,'messages':m}); print('anthropic',round(t,2),json.dumps(d)[:600])
