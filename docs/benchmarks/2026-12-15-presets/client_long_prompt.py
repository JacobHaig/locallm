import json,time,urllib.request as u,zlib,struct,base64,sys
Q=int(sys.argv[1])//2
B='http://127.0.0.1:8090'
def stream(body):
    body={**body,'stream':True,'stream_options':{'include_usage':True}}
    r=u.Request(B+'/v1/chat/completions',json.dumps(body).encode(),{'Content-Type':'application/json'}); t=time.time(); first=None; txt=''; us=None
    with u.urlopen(r,timeout=900) as f:
        for l in f:
            if not l.startswith(b'data: ') or b'[DONE]' in l: continue
            j=json.loads(l[6:]); us=j.get('usage') or us
            for c in j.get('choices',[]):
                d=c['delta'].get('content') or c['delta'].get('reasoning_content')
                if d:
                    first=first or time.time()-t; txt+=c['delta'].get('content') or ''
    return txt,first,time.time()-t,us
lines=''.join(f'def handler_{i}(request, retries={i%7}):\n    """Handle event {i} for region {i%13}; owner code K{i*37%9973}."""\n    return dispatch("evt-{i}", request, retries)\n\n' for i in range(int(sys.argv[1])))
m=[{'role':'user','content':'Here is a codebase:\n\n'+lines+'\nWhat is the owner code of handler_%d? Answer with the code only.'%Q}]
a,f,t,us=stream({'model':'qwen4','messages':m,'reasoning_effort':'none','chat_template_kwargs':{'enable_thinking':False}}); print('LONG first token %.2fs total %.2fs'%(f,t),us,'answer',a,'expected K%d'%(Q*37%9973)); p=us['prompt_tokens']; print('read tok/s %.0f'%(p/f))
m+=[{'role':'assistant','content':a},{'role':'user','content':'And of handler_77? Code only.'}]
a,f,t,us=stream({'model':'qwen4','messages':m,'reasoning_effort':'none','chat_template_kwargs':{'enable_thinking':False}}); print('FOLLOW-UP first token %.2fs total %.2fs'%(f,t),us,'answer',a,'expected K%d'%(77*37%9973))
w=h=64; raw=b''.join(b'\0'+b'\xff\0\0'*w for _ in range(h)); ch=lambda k,d: struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d))
png=b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b'')
if len(sys.argv)>2: sys.exit()
a,f,t,us=stream({'model':'qwen4','reasoning_effort':'none','messages':[{'role':'user','content':[{'type':'text','text':'What single colour is this image? One word.'},{'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(png).decode()}}]}]}); print('IMAGE %.2fs'%t,a)
