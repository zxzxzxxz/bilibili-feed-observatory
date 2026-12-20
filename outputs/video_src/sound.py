from pathlib import Path
import json,wave,numpy as np,subprocess,math
W=Path(__file__).resolve().parent
OUT=W.parent/'茧房观察室_演示视频'
OUT.mkdir(exist_ok=True)
import shutil
FF=shutil.which('ffmpeg') or next((W/'lib/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'), None)
if not FF:
    import imageio_ffmpeg
    FF=imageio_ffmpeg.get_ffmpeg_exe()
RATE=48000
FPS=25
def timecode(x):
    x=round(x*1000)
    return f'{x//3600000:02}:{x//60000%60:02}:{x//1000%60:02},{x%1000:03}'
def speak():
    lines=json.loads((W/'lines.json').read_text(encoding='utf8'))
    tim=[];n=0;events=[];t=0;srts=[]
    for i,chapter in enumerate(lines):
        info={'start':t,'parts':[]}
        t+=.49 if i else .72
        for j,(sub,tts) in enumerate(chapter):
            path=W/f'speech_{n:02d}.wav'
            raw=subprocess.check_output([str(FF),'-hide_banner','-loglevel','error','-i',str(path),'-af','atempo=1.075,highpass=f=72','-ar',str(RATE),'-ac','1','-f','f32le','-'])
            arr=np.frombuffer(raw,dtype='<f4').copy()
            voices=np.where(np.abs(arr)>.0028)[0]
            arr=arr[max(0,voices[0]-2400):min(len(arr),voices[-1]+5000)]
            arr=arr*(.112/np.sqrt(np.mean(arr**2)))
            fade=int(RATE*.009)
            arr[:fade]*=np.linspace(0,1,fade);arr[-fade:]*=np.linspace(1,0,fade)
            events.append((t,arr))
            start=t;end=t+len(arr)/RATE
            info['parts'].append([round(start,4),round(end,4),sub])
            n+=1
            srts.append(f'{n}\n{timecode(start-.04)} --> {timecode(end+.09)}\n{sub}\n')
            t=end+.26
        t=math.ceil((t+(.42 if i+1<len(lines) else 1.2))*FPS)/FPS
        info['end']=t;tim.append(info)
    audio=np.zeros(round(t*RATE),dtype=np.float32)
    for off,a in events:
        pos=round(off*RATE);audio[pos:pos+len(a)]+=a
    def ping(tm,f,vol,length=1.1):
        pos=round(tm*RATE);ts=np.arange(round(length*RATE))/RATE
        ts=ts[:len(audio)-pos]
        env=(1-np.exp(-ts*95))*np.exp(-4.6*ts/length)
        sig=(np.sin(2*np.pi*f*ts)+.12*np.sin(2*np.pi*f*2*ts)+.06*np.sin(2*np.pi*f*3.001*ts))*env*vol
        audio[pos:pos+len(ts)]+=sig
    for i,g in enumerate(tim):
        tm=g['start'];f=[329.628,246.942,293.665,329.628,246.942,293.665,369.994,329.628][i]
        ping(tm+.015,f,.046);ping(tm+.145,f*1.5,.031)
    ping(t-1.36,329.628,.039,1.3);ping(t-1.21,493.883,.036,1.15);ping(t-1.06,659.256,.023,1)
    audio=np.tanh(audio*1.19)*.93
    with wave.open(str(W/'mix.wav'),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE','not compressed'));f.writeframes((audio*32767).astype('<i2').tobytes())
    (OUT/'信息茧房实验_中文字幕.srt').write_text('\n'.join(srts),encoding='utf-8-sig')
    (W/'timeline.json').write_text(json.dumps(tim,ensure_ascii=False,indent=2),encoding='utf8')
    print(t,[(x['start'],x['end']) for x in tim])
if __name__=='__main__':speak()

