from sound import W,OUT,FF,FPS
import numpy as np, math, time, sys, json, subprocess, re, functools
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageColor
from pathlib import Path
D=json.loads((W.parent/'茧房观察室/实验数据.json').read_text(encoding='utf8'))
TM=json.loads((W/'timeline.json').read_text(encoding='utf8'))
DATA=D['rounds'][:3]+D['fast']['rounds']
assert len(DATA)==43 and sum(x['valid'] for x in DATA)==40
N=round(TM[-1]['end']*FPS)
WIDTH,HEIGHT=1920,1080
ink='#102942';sub='#495F75';teal='#007D6D';blue='#4557CA';mint='#5AE5C0';lilac='#99ABFF';dark='#081C32';light='#F2F6FA';white='#FFFFFF';line='#D5E0EB';softT='#DDF4EC';softB='#E5E9FD';orange='#B65C1C';ochre='#FECD72';aqua='#219C88'
colors=[teal,blue];pales=[softT,softB];groups=['L','A'];names=['登录组','匿名组']
def clamp(x):return min(1,max(0,x))
def ease(x):
    x=clamp(x);return x*x*(3-2*x)
def wave(x):
    return 1-(1-clamp(x))**3
def prog(x,a,b):return ease((x-a)/(b-a))
def mix(a,b,u):
    a=rgb(a);b=rgb(b);return tuple(round(aa+(bb-aa)*clamp(u)) for aa,bb in zip(a,b))
@functools.lru_cache(3000)
def rgb(a):return ImageColor.getrgb(a) if isinstance(a,str) else a
@functools.lru_cache(200)
def font(size,bold,latin):
    f=('arialbd.ttf' if bold else 'arial.ttf') if latin else ('msyhbd.ttc' if bold else 'msyh.ttc')
    return ImageFont.truetype('C:/Windows/Fonts/'+f,int(size))
@functools.lru_cache(850)
def sprite(s,size,bold,latin):
    f=font(size,bold,latin)
    x,y,r,b=f.getbbox(s)
    m=Image.new('L',(max(1,r-x+4),max(1,b-y+4)),0)
    ImageDraw.Draw(m).text((2-x,2-y),s,font=f,fill=255)
    return m
def width(s,size,bold=False,latin=False):return sprite(str(s),size,bold,latin).width
def text(im,x,y,s,sz=32,c=ink,b=False,align='l',lat=False,alpha=1,maxw=None):
    if alpha<=0:return
    s=str(s);mask=sprite(s,sz,b,lat)
    if maxw and mask.width>maxw:
        sz=int(sz*maxw/mask.width);mask=sprite(s,sz,b,lat)
    if alpha<1:mask=mask.point(lambda x:round(x*alpha))
    x-={'l':0,'m':.5,'r':1}[align]*mask.width
    x,y=round(x),round(y-mask.height/2)
    im.paste(rgb(c),(x,y,x+mask.width,y+mask.height),mask)
def num(im,x,y,s,sz=64,c=ink,b=True,align='l',a=1):
    text(im,x,y,s,sz,c,b,align,True,a)
def rect(im,x,y,w,h,fill,r=0,stroke=None,sw=1):
    if w<=0 or h<=0:return
    draw=ImageDraw.Draw(im)
    draw.rounded_rectangle((round(x),round(y),round(x+w),round(y+h)),radius=min(r,round(w/2),round(h/2)),fill=fill,outline=stroke,width=sw)
def circle(im,x,y,r,c,stroke=None,sw=1):
    ImageDraw.Draw(im).ellipse((round(x-r),round(y-r),round(x+r),round(y+r)),fill=c,outline=stroke,width=sw)
def ln(im,pts,c,w=2):
    ImageDraw.Draw(im).line([(round(a),round(b)) for a,b in pts],fill=c,width=w,joint='curve')
def pct(v):return ('%.1f'%(100*v)).removesuffix('.0')+'%'
def mmss(t):return f'{int(t)//60:02}:{int(t)%60:02}'
def metric(seq,key='author',clean=False):
    src=[r for r in seq if r['L']['metrics'] and r['A']['metrics']]
    if clean:src=[r for r in src if not any(r[g]['metrics']['sameList'] for g in groups)]
    return [sum(r[g]['metrics'][key] for r in src)/len(src) for g in groups]
def enter(im,layer,box,u,dy=18):
    if u<=0:return
    x,y=box
    if u>=.999:im.paste(layer,box)
    else:
        y+=round((1-u)*dy);under=im.crop((x,y,x+layer.width,y+layer.height))
        im.paste(Image.blend(under,layer,u),(x,y))
def speclabel(im,x,y,label,color,sz=29):
    circle(im,x,y,8,color);text(im,x+22,y,label,sz,color,True)
def playtile(im,x,y,w,h,c,tc):
    rect(im,x,y,w,h,c,12)
    ImageDraw.Draw(im).polygon([(x+w*.43,y+h*.32),(x+w*.43,y+h*.68),(x+w*.66,y+h*.5)],fill=tc)
@functools.lru_cache(2)
def symbol(inverse):
    a=Image.new("RGBA",(240,240),(0,0,0,0))
    for i,col in enumerate([mint if inverse else teal,lilac if inverse else blue]):
        v=Image.new("RGBA",a.size,(0,0,0,0))
        ImageDraw.Draw(v).ellipse((62,16,178,224),outline=col,width=17)
        a=Image.alpha_composite(a,v.rotate(49*(-1 if i else 1),resample=Image.Resampling.BICUBIC))
    return a.resize((60,60),Image.Resampling.LANCZOS)
@functools.lru_cache(2)
def base(inverse=False):
    if inverse:
        y,x=np.ogrid[:1080,:1920]
        s1=np.exp(-((x-1260)**2/(2*490**2)+(y-410)**2/(2*400**2)))
        s2=np.exp(-((x-1760)**2/(2*390**2)+(y-560)**2/(2*320**2)))
        arr=np.array([7,24,43])+s1[...,None]*np.array([3,24,25])+s2[...,None]*np.array([11,5,35])
        im=Image.fromarray(arr.astype('uint8'))
        d=ImageDraw.Draw(im)
        for ix in range(950,1920,34):
            for iy in range(127,929,34):
                d.ellipse((ix,iy,ix+2,iy+2),fill='#25445B')
    else:im=Image.new('RGB',(1920,1080),light)
    logo=symbol(inverse)
    im.paste(logo,(86,32),logo)
    text(im,162,61,'茧房观察室',34,white if inverse else ink,True)
    ln(im,[(377,46),(377,78)],'#456076' if inverse else '#B8C9D7',2)
    text(im,408,62,'B 站推荐实验',28,'#B7CBDF' if inverse else sub)
    ln(im,[(90,115),(1830,115)],'#254058' if inverse else line)
    return im
def heading(im,label,title,detail):
    text(im,1830,62,label,29,teal,True,'r')
    text(im,95,203,title,61,ink,True,maxw=1720)
    text(im,96,283,detail,32,sub,maxw=1720)
def barchart(im,x,y,w,h,val,color,track='#E2EAF2'):
    rect(im,x,y,w,h,track,round(h/3))
    if val>0:rect(im,x,y,max(3,w*val),h,color,max(2,min(10,round(h/3))))
def timeof(i):
    st=TM[i]['start'];return [p[0]-st for p in TM[i]['parts']]
P=np.linspace(0,2*math.pi,155);cs=np.cos(P);sn=np.sin(P)
def orbits(im,t,ox=1400,oy=507,scale=1):
    d=ImageDraw.Draw(im)
    for line_i in range(40):
        f=line_i/39
        for j,g in enumerate([-1,1]):
            a=math.radians(g*(30-89*f+4.5*math.sin(t*.55+f*2)))
            cx=ox+g*(127-55*f)*scale;cy=oy+g*math.sin(f*3.14+t*.4)*20*scale
            rx=(370-165*f+11*math.sin(t*.7))*scale;ry=(203-76*f)*scale
            xs=cx+cs*rx*math.cos(a)-sn*ry*math.sin(a)
            ys=cy+cs*rx*math.sin(a)+sn*ry*math.cos(a)
            col=mix('#184357',mint if j==0 else lilac,.38+.57*math.sin(f*3.1+.12)**2)
            d.line(np.stack([xs,ys],axis=1).astype('int32').reshape(-1).tolist(),fill=col,width=2)
            if line_i in [2,18,30]:
                ix=int(t*10+line_i*4+30*j)%154;circle(im,xs[ix],ys[ix],6 if line_i==2 else 4,white)
    for pos,c in [(-150,mint),(150,lilac)]:
        circle(im,ox+pos*scale,oy,12,c);circle(im,ox+pos*scale,oy,24+round(4*math.sin(t*2)),None,c,2)
def opening(t):
    im=base(True).copy();a=.86+.14*wave(t/1.1)
    orbits(im,t,1418,500,.84+.075*a)
    text(im,1830,62,'首页推荐配对观察',28,mint,True,'r')
    text(im,95,248,'2026.12.20     /     13:00 – 17:00',32,mint,True,lat=True,alpha=a)
    text(im,90,390+25*(1-a),'登录之后，',94,white,True,alpha=a)
    b=.8+.2*wave((t-.15)/1.05)
    text(im,90,525+25*(1-b),'推荐会变窄吗？',108,mint,True,alpha=b)
    c=prog(t,2.1,3)
    text(im,98,666,'同一时段，对照登录与匿名首页',40,'#D9E6EF',alpha=c)
    for i,(word,s) in enumerate([('4 小时','观察窗口'),('40 组','有效配对'),('1,600 个','推荐位置')]):
        u=wave((t-4.05-i*.32)/.8);x=96+263*i
        if i:ln(im,[(x-42,756),(x-42,851)],mix('#0C2036','#46617B',u))
        text(im,x,783+19*(1-u),word,45,white,True,alpha=u)
        text(im,x+2,846+19*(1-u),s,26,'#ACC1D4',alpha=u)
    return im

def sampling(t):
    im=base().copy();a,b,c=timeof(1)
    heading(im,'采样设计','同一时段，两份首页','一个真实账号对照无 Cookie 的匿名首页。每次各取前 20 个位置，交替请求顺序。')
    rect(im,92,342,1736,315,white,26,line,2)
    ln(im,[(960,388),(960,609)],line)
    for j in range(2):
        x=146+j*865
        speclabel(im,x+10,404,names[j],colors[j],33)
        num(im,x+760,403,'20',40,colors[j],True,'r')
        for k in range(20):
            u=wave((t-.25-k*.105-j*.7)/.42)
            sx=x+k%10*77;sy=464+k//10*72
            playtile(im,sx,sy,65,55,mix('#E8EDF3',colors[j],u),mix('#D7E2ED',white,u))
    if t<b-.2:
        u=wave((t-2.1)/.9);text(im,960,783,'同一网络、相同参数，按时间配对',39,sub,True,'m',alpha=u)
    else:
        u=prog(t,b-.2,b+.35);text(im,95,717,'43 个计划时间点',33,ink,True,alpha=u)
        text(im,1825,717,'3 次网络失败，40 次有效配对',31,orange,True,'r',alpha=prog(t,b+2.12,b+3.28))
        for i,r in enumerate(DATA):
            px=96+i*40.4;w=wave((t-b-i*.067)/.3)
            rect(im,px,758,32,44,mix('#DAE4EB',teal if r['valid'] else '#E28B48',w),6)
        if t<c-.15:
            text(im,96,856,'按采样顺序排列，每格代表一次计划配对。橙色为网络失败。',29,sub,alpha=u)
        else:
            k=wave((t-c+.12)/.65)
            for i,(txt,fc) in enumerate([('1,600 个推荐位',ink),('−   55 个广告位',orange),('=   1,545 个可用视频位',teal)]):
                x=[95,635,1161][i]
                text(im,x,869,txt,40,fc,True,alpha=wave((t-c-i*1.78+.15)/.6))
    return im
def example(t):
    im=base().copy();a,b,c,e=timeof(2)
    heading(im,'单轮回放','有几条视频来自上轮作者？','实际样本     13:00 与 13:15 对照     /     各取前 10 条可用视频')
    rect(im,93,343,1734,453,white,27,line,2)
    text(im,149,408,'13:15 首页',30,ink,True)
    text(im,1709,408,'重现率',28,sub,True,'m')
    for n in range(10):
        num(im,389+n*122,409,f'{n+1:02}',26,sub,False,'m')
    row=D['rounds'][1]
    for j,g in enumerate(groups):
        y=517+j*160;cl=colors[j]
        speclabel(im,161,y,names[j],cl,33)
        tiles=[x for x in row[g]['grid'] if x in 'trbc'];assert len(tiles)==10
        for k,s in enumerate(tiles):
            x=389+k*122;u=wave((t-.4-k*.08-j*.3)/.52)
            marked=s in 'rb'
            v=prog(t,b+.3+k*.22+j*.46,b+.85+k*.22+j*.46) if marked else 0
            rect(im,x-51,y-46+(1-u)*15,102,92,mix(white,mix('#EEF3F7',cl,v),u),17)
            if v>.5:
                ln(im,[(x-17,y),(x-4,y+12),(x+19,y-13)],white,6)
            else:
                ImageDraw.Draw(im).polygon([(x-8,y-12+(1-u)*15),(x-8,y+12+(1-u)*15),(x+11,y+(1-u)*15)],fill=mix(white,'#BBCAD6',u))
        appear=prog(t,c-.45+j*.68,c+.18+j*.68)
        n=sum(s in 'rb' for s in tiles)
        num(im,1709,y-8,f'{n*10}%',53,cl,True,'m',appear)
        num(im,1709,y+45,f'{n} / 10',27,sub,False,'m',appear)
    ln(im,[(144,596),(1776,596)],line)
    if t<e-.1:
        text(im,95,865,'颜色标记代表该作者在上一轮的前 10 条中出现过。',32,sub,alpha=wave((t-.7)/1.2))
    else:
        text(im,95,865,'作者重现率  =  本轮来自上轮作者的视频位数  ÷  10',35,teal,True,alpha=wave((t-e+.1)/.4))
    return im
def curve(t):
    im=base().copy();a,b,c,e=timeof(3)
    heading(im,'15 分钟原计划','两组的差距，持续了四小时吗？','作者重现率     /     17 个计划点，15 次有效配对，12 次相邻比较')
    rect(im,92,340,1736,566,white,25,line,2)
    speclabel(im,161,400,'登录组',teal,29);speclabel(im,341,400,'匿名组',blue,29)
    text(im,1257,400,'灰色区间缺少有效比较',25,sub,False,'r')
    rows=D['rounds']
    x=lambda i:252+61.5*i
    y=lambda v:784-313*v
    for k in [0,.25,.5,.75,1]:
        ln(im,[(x(0),y(k)),(x(16),y(k))],line,2)
        num(im,218,y(k),pct(k),25,sub,False,'r')
    for j in [10,14]:
        rect(im,x(j)-21,446,104,361,'#F2F4F7',8)
        for i in range(15):ln(im,[(x(j)-11,459+i*23),(x(j)+70,459+i*23)],'#E1E7EC',1)
    for i in range(0,17,2):
        num(im,x(i),846,rows[i]['time'],23,sub,False,'m')
    end=.98+15.02*clamp((t-1)/(c-1.22))
    for g,cl in zip(groups,colors):
        prev=None
        for j,r in enumerate(rows):
            if j>end+1:break
            m=r[g]['metrics']
            if m is None:prev=None;continue
            pt=x(j),y(m['author'])
            if prev and end>=j-1:
                u=clamp(end-j+1)
                ln(im,[prev,(prev[0]+(pt[0]-prev[0])*u,prev[1]+(pt[1]-prev[1])*u)],cl,5)
            prev=pt
    for j,r in enumerate(rows):
        if j>end:continue
        if not r['L']['metrics']:continue
        for g,cl in zip(groups,colors):
            v=r[g]['metrics']['author'];point=(x(j),y(v))
            if g=='L':circle(im,*point,11,cl,white,2)
            else:circle(im,*point,7,cl,white,2)
    if t<c:
        cur=round(end);ln(im,[(x(end),442),(x(end),799)],'#A4B9CA',1)
    ln(im,[(1314,391),(1314,862)],line,2)
    text(im,1375,403,'全程平均重现率',30,ink,True)
    for i,v in enumerate(metric(rows)):
        sy=482+148*i;cl=colors[i]
        text(im,1375,sy,names[i],29,cl,True)
        num(im,1370,sy+70,pct(v),68,cl,True,'l',prog(t,.6+i*.4,1.65+i*.4))
    if t>=c-.55:
        z=prog(t,c-.55,c+.1)
        rect(im,1370,779,398,69,mix(white,'#E9F1F5',z),12)
        text(im,1569,815,'12 次中有 6 次持平',30,ink,True,'m',alpha=z)
    return im

def fast(t):
    im=base().copy();a,b,c,e=timeof(4)
    heading(im,'5 分钟加测','匿名首页，为什么重复得这么多？','13:45 至 17:00     /     33 次相邻比较，与原计划共用部分时间点')
    seq=D['fast']['rounds'];arr=[r for r in seq if r['A']['metrics']];rep=[x['A']['metrics']['sameList'] for x in arr]
    assert len(rep)==33 and sum(rep)==21
    rect(im,92,343,774,555,white,26,line,2)
    text(im,146,414,'匿名组的 33 次相邻比较',35,ink,True)
    for i,isrep in enumerate(rep):
        x=150+i%11*61;y=493+(i//11)*74;u=wave((t-.55-.06*i)/.4)
        v=wave((t-b-.07*i)/.37) if isrep else 0
        col=mix('#E1E8F0',blue,v)
        if isrep and t>c:col=mix(col,'#C7CEEC',prog(t,c,c+1.35))
        rect(im,x,y,49,54,mix(white,col,u),9)
        if v>.52: 
            for off in (20,31):ln(im,[(x+13,y+off),(x+36,y+off)],white,3)
    text(im,150,778,'21 次',54,blue,True,alpha=wave((t-b-.25)/.75))
    text(im,351,779,'视频和顺序完全相同',31,sub,alpha=wave((t-b-.25)/.75))
    text(im,150,850,'每格代表一次比较，按时间排列',26,sub)
    rect(im,897,343,932,555,white,26,line,2)
    text(im,953,414,'平均作者重现率',35,ink,True)
    for j,clean in enumerate([False,True]):
        u=wave((t-(c if j else .3))/.8)
        if u<=0:continue
        yy=489+j*207
        text(im,953,yy,['全部 33 次比较','排除整份重复后，剩余 12 次'][j],28,sub,alpha=u)
        for i,val in enumerate(metric(seq,clean=clean)):
            y=yy+58+60*i
            text(im,953,y,names[i],29,colors[i],True,alpha=u)
            barchart(im,1088,y-12,523,24,val*u,colors[i],mix(white,'#EDF1F6',u))
            num(im,1760,y,pct(val),38,colors[i],True,'r',u)
    ln(im,[(953,655),(1764,655)],line)
    if t>=e-.25:text(im,1762,415,'事后复算',27,orange,True,'r',alpha=wave((t-e+.25)/.4))
    return im
@functools.lru_cache(8)
def matrix(g):
    stats=D['overall'][g];n=stats['n'];diff=stats['unique'];c=colors[groups.index(g)]
    im=Image.new('RGB',(720,349),white)
    for i in range(n):
        x=3+i%40*18;y=3+i//40*17
        rect(im,x,y,12,11,c if i<diff else '#D5DFE9',3)
    return im
def overall(t):
    im=base().copy();a,b,c=timeof(5)
    heading(im,'四小时合计','把重复视频只算一次','合并 40 个有效时间点，按视频编号去重。每格代表一个视频位，彩色表示不同视频，灰色表示重复。')
    for i,g in enumerate(groups):
        stats=D['overall'][g];left=92+i*887;cl=colors[i]
        rect(im,left,338,847,578,white,25,line,2)
        speclabel(im,left+59,402,names[i],cl,35)
        text(im,left+786,402,str(stats['n'])+' 个可用视频位',28,sub,False,'r')
        mat=matrix(g)
        reveal=wave((t-.38-.35*i)/3.45)
        end=max(0,min(mat.height,round(mat.height*reveal)))
        if end:im.paste(mat.crop((0,0,mat.width,end)),(left+63,457))
        r=wave((t-(c if i else b)+.28)/.75)
        if r>0:
            num(im,left+59,848,stats['unique'],61,cl,True,'l',r)
            text(im,left+192,855,'条不同视频',31,ink,True,alpha=r)
            text(im,left+784,855,str(stats['authors'])+' 位作者',30,sub,False,'r',alpha=r)
    return im
def search(t):
    im=base().copy();a,b,c,e=timeof(6)
    heading(im,'独立搜索实验','不同视频，会表达不同观点吗？','2026.12.11     /     8 个搜索词，4 轮对照，1,280 个搜索位。模型根据标题和简介预标注。')
    rect(im,92,338,1020,575,white,24,line,2)
    text(im,151,396,'登录组单轮初筛',30,ink,True)
    for i in range(4):text(im,529+i*153,397,'第 '+str(i+1)+' 轮',25,sub,False,'m')
    for i,item in enumerate(D['search']):
        y=463+49*i;u=wave((t-.17-.22*i)/.51)
        text(im,153,y,item['name'],27,ink,True,alpha=u)
        n=0
        for j,pair in enumerate(item['pairs']):
            v=pair['L'];m=max(v['N'],v['P'])
            hit=v['ok'] and m/(v['N']+v['P']+v['U'])>=.8 and m/v['n']>=.5
            n+=int(hit)
            shade=('#F5D7B8' if not v['ok'] else teal if hit else '#DEE7F2')
            x=529+j*153
            v1=prog(t,b+j*.77+i*.072,b+.44+j*.77+i*.072)
            rect(im,x-60,y-16,120,32,mix(white,mix('#F2F5F8',shade,v1),u),6)
            if hit and v1>.65:ln(im,[(x-10,y),(x-2,y+6),(x+11,y-7)],white,3)
        assert n==item['hits']
    for i,(label,color) in enumerate([('达到单侧门槛',teal),('未达到','#DEE7F2'),('资料不足','#F5D7B8')]):
        x=154+i*301;rect(im,x,866,22,22,color,5);text(im,x+34,877,label,24,sub)
    rect(im,1140,338,688,575,dark,24)
    text(im,1192,415,'连续四轮都以单一立场为主',35,'#C4D8E8',True)
    u=prog(t,c-.52,c+.29)
    num(im,1188,562,'0 / 8',116,mint,True,'l',u)
    if u<1:text(im,1192,553,'能否连续四轮都达标？',39,white,True,alpha=1-u)
    text(im,1192,681,'“养宠物”仅前两轮达标',33,white,True,alpha=u)
    ln(im,[(1192,737),(1774,737)],'#304B61')
    v=prog(t,e-.5,e+.16)
    text(im,1192,793,'“AI取代工作”的匿名组每轮均有',29,'#D0E1EF',alpha=v)
    text(im,1192,850,'5 / 16 条无法判断立场',34,ochre,True,alpha=v)
    return im
def closing(t):
    im=base(True).copy();a,b,c=timeof(7)
    text(im,1830,61,'观察结论',28,mint,True,'r')
    orbits(im,t+7,1458,505,.745)
    k=wave(t/.8);text(im,95,240,'本次可见的变化',32,mint,True,alpha=k)
    text(im,89,345+20*(1-k),'登录组更少刷到上轮作者',68,white,True,alpha=k)
    text(im,98,462,'15 分钟平均重现率',32,'#C5D6EA',alpha=k)
    text(im,98,552,'登录  3.3%',51,mint,True,alpha=k)
    text(im,471,552,'匿名  30.8%',51,lilac,True,alpha=k)
    u=prog(t,b-.45,b+.28)
    ln(im,[(98,642),(950,642)],mix(dark,'#3D596E',u),2)
    text(im,96,721+12*(1-u),'作者更多，观点未必更多元。',48,white,True,alpha=u)
    v=prog(t,c-.3,c+.52)
    text(im,96,828,'单账号、4 小时，无法确认长期信息茧房。',36,'#C5D6EA',alpha=v)
    return im

SCENES=[opening,sampling,example,curve,fast,overall,search,closing]
def scene_index(t):
    return next((i for i,g in enumerate(TM) if t<g['end']),len(TM)-1)
def frame(t):
    i=scene_index(t);entry=TM[i];local=t-entry['start']
    im=SCENES[i](local)
    if local<.36 and i:
        under=SCENES[i-1](TM[i-1]['end']-TM[i-1]['start']-.01)
        im=Image.blend(under,im,prog(local,0,.36))
    rect(im,0,946,1920,135,'#07192D')
    for st,en,subtitle in entry['parts']:
        if st-.04<=t<=en+.09:
            text(im,947,1003,subtitle,42,white,True,'m',maxw=1600);break
    num(im,1844,1005,mmss(t),24,'#B6C8DC',False,'r')
    for j,block in enumerate(TM):
        left=round(block['start']*1920/TM[-1]['end'])
        right=round(block['end']*1920/TM[-1]['end'])-4
        amt=clamp((t-block['start'])/(block['end']-block['start']))
        rect(im,left,1069,right-left,11,'#2A425E')
        rect(im,left,1069,(right-left)*amt,11,mint)
    if t>TM[-1]['end']-.48:im=Image.blend(im,Image.new('RGB',im.size,dark),prog(t,TM[-1]['end']-.48,TM[-1]['end']))
    return im
target=OUT/'信息茧房实验_四小时数据演示.mp4'
def samples():
    for i,g in enumerate(TM):
        t=g['end']-1.87
        im=frame(t);im.resize((960,540),Image.Resampling.LANCZOS).save(W/f'scene{i}.png')
    first=opening(7.4);text(first,98,968,'首页推荐与搜索对照     /     2026 年 12 月 20 日',29,'#BBD3E5')
    first.save(OUT/'演示封面.png')
    print('Reviewed frames ready',N,flush=True)
def export():
    args=[str(FF),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate',str(FPS),'-i','pipe:0','-i',str(W/'mix.wav'),'-map','0:v','-map','1:a','-c:v','libx264','-threads','6','-preset','veryfast','-crf','16','-profile:v','high','-level','4.1','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','50','-c:a','aac','-b:a','160k','-ar','48000','-movflags','+faststart','-metadata','title=登录后，推荐会变窄吗？',str(target)]
    p=subprocess.Popen(args,stdin=subprocess.PIPE,bufsize=1024**2)
    ts=time.perf_counter()
    try:
        for f in range(N):
            im=frame(f/FPS)
            p.stdin.write(im.tobytes())
            if f%250==0:
                print(f,N,round(time.perf_counter()-ts,1),flush=True)
    finally:
        p.stdin.close();rc=p.wait()
    assert rc==0
    print(target,target.stat().st_size,round(time.perf_counter()-ts,1))
if __name__=='__main__':
    if '--video' in sys.argv:export()
    else:samples()
