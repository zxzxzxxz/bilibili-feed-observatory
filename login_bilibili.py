"""Refresh a named collector session using Bilibili's QR endpoints; never print secrets."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'.runtime_qr'))
import argparse, http.cookiejar, json, time, urllib.request, urllib.parse
import qrcode

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--pid',choices=['P1','P2','P3','P4','P5'],default='P1'); args=ap.parse_args()
    jar=http.cookiejar.CookieJar()
    opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders=[('User-Agent','Mozilla/5.0'),('Referer','https://www.bilibili.com/')]
    def get(url):
        with opener.open(url,timeout=10) as r: return json.loads(r.read())
    result=get('https://passport.bilibili.com/x/passport-login/web/qrcode/generate')
    if result.get('code')!=0: raise RuntimeError('QR generation rejected')
    info=result['data']
    image=ROOT/'outputs'/'login'/f'{args.pid}_login_qr.png'; image.parent.mkdir(parents=True,exist_ok=True)
    qrcode.make(info['url']).save(image)
    print('QR_READY '+str(image),flush=True)
    last=None
    for _ in range(55):
        data=get('https://passport.bilibili.com/x/passport-login/web/qrcode/poll?'+urllib.parse.urlencode({'qrcode_key':info['qrcode_key']}))['data']
        code=data['code']
        if code!=last: print({86101:'WAITING_FOR_SCAN',86090:'SCANNED_WAITING_CONFIRMATION',86038:'QR_EXPIRED',0:'LOGIN_CONFIRMED'}.get(code,'STATUS_'+str(code)),flush=True); last=code
        if code==86038: return
        if code==0:
            cookies={c.name:c.value for c in jar}
            if not cookies.get('SESSDATA'): raise RuntimeError('No session cookie returned')
            # Verify the cookie with the platform before updating the named local session.
            nav=get('https://api.bilibili.com/x/web-interface/nav')
            if not (nav.get('data') or {}).get('isLogin'): raise RuntimeError('Session verification failed')
            env_path=ROOT/'实验方案'/'实验方案'/'env'/'.env'
            updates={f'SESSDATA_{args.pid}':cookies['SESSDATA'],f'BILI_JCT_{args.pid}':cookies.get('bili_jct',''),
                     f'BUVID3_{args.pid}':cookies.get('buvid3','')}
            lines=env_path.read_text(encoding='utf-8-sig').splitlines() if env_path.exists() else []
            lines=[line for line in lines if line.split('=',1)[0].strip() not in updates]
            lines.extend(k+'='+v for k,v in updates.items())
            env_path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
            public={'pid':args.pid,'login_valid':True,'nickname':nav['data'].get('uname'),
                    'mid':nav['data'].get('mid'),'credentials_printed':False}
            (image.parent/f'{args.pid}_login_status.json').write_text(json.dumps(public,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps(public,ensure_ascii=True),flush=True)
            return
        time.sleep(3)
    print('QR_WAIT_ENDED',flush=True)

if __name__=='__main__': main()
