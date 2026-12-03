#!/usr/bin/env python3
"""Red Top lottery Reel generator.
Usage: python3 -I make_reel.py spec.json out.mp4 [--preview T1,T2,...]
spec.json:
{"badge":"badge.png","date_label":"WED • DEC 2","title":"MIDDAY RESULTS","header":"MIDDAY • DEC 2",
 "games":[{"name":"CASH 3","balls":["2","3","4"],"max":9,"min":0,"color":"blue"},
          {"name":"MEGA MILLIONS","balls":["11","26","29","31","52","10"],"max":70,"min":1,"color":"blue","bonus":true,"bonus_max":25}]}
 color: "blue" or "gold". If "bonus":true the LAST ball is the bonus ball (gold shell).
"""
import sys, os, json, math, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
spec=json.load(open(sys.argv[1])); OUT=sys.argv[2]
PREVIEW=None
if "--preview" in sys.argv: PREVIEW=[float(x) for x in sys.argv[sys.argv.index("--preview")+1].split(",")]
HERE=os.path.dirname(os.path.abspath(__file__))
W,H,FPS=1080,1920,30
navy=(8,24,90); white=(255,255,255); gold=(255,205,40)
BLUE_SHELL=(25,85,225); GOLD_SHELL=(245,176,18)
fp="/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
_fc={}
def F(s):
    s=max(8,int(s))
    if s not in _fc: _fc[s]=ImageFont.truetype(fp,s)
    return _fc[s]
badge_path=spec.get("badge") or os.path.join(HERE,"badge.png")
bimg=Image.open(badge_path).convert("RGB").resize((1080,1080),Image.LANCZOS)
bm=Image.new("L",(4320,4320),0); ImageDraw.Draw(bm).ellipse([2160-2136,2160-2136,2160+2136,2160+2136],fill=255)
badge=bimg.convert("RGBA"); badge.putalpha(bm.resize((1080,1080),Image.LANCZOS))
_bc={}
def badge_at(w):
    w=int(w)
    if w not in _bc:
        if len(_bc)>40: _bc.clear()
        _bc[w]=badge.resize((w,w),Image.LANCZOS)
    return _bc[w]
bg=Image.new("RGB",(W,H)); bd=ImageDraw.Draw(bg)
for y in range(H):
    k=y/H; bd.line([(0,y),(W,y)],fill=(int(120+75*k),int(8+14*k),int(20+22*k)))
yy,xx=np.mgrid[0:H,0:W]
radial=Image.fromarray((80*np.clip(1-np.sqrt((xx-W/2)**2+(yy-1180)**2)/1050,0,1)**1.1).astype(np.uint8),"L")
gy,gx=np.mgrid[0:256,0:256]; gd=np.sqrt((gx-127.5)**2+(gy-127.5)**2)/128
glow=Image.fromarray((255*np.clip(1-gd,0,1)**2).astype(np.uint8),"L")
rnd=random.Random(7)
sparks=[(rnd.uniform(0,W),rnd.uniform(0,H),rnd.uniform(30,90),rnd.uniform(6,15),rnd.uniform(0,6.28)) for _ in range(42)]
Y0=805
games=spec["games"]; K=len(games)
def gap_for(n): return 24 if n<=4 else 18
def r_for(n): return int(min(110,(860-gap_for(n)*(n-1))/(2*n)))
# timeline
APPEAR=0.15
scenes=[("intro",0.0,2.6)]; t=2.6
glocks=[]
for gi,g in enumerate(games):
    n=len(g["balls"]); locks=[1.0+0.45*i for i in range(n)]; glocks.append(locks)
    dur=locks[-1]+1.4; scenes.append((f"g{gi}",t,dur)); t+=dur
scenes.append(("final",t,3.8+0.0)); TOTAL=t+3.8
S={n:(s,d) for n,s,d in scenes}
def ob(x):
    c1=1.70158;c3=c1+1;x-=1;return 1+c3*x**3+c1*x**2
def pop(t,st,dur=0.35): return 0.0 if t<st else ob(min(1,(t-st)/dur))
def oc(x): x=min(1,max(0,x)); return 1-(1-x)**3
_sp={}; _sh={}
def sprite(r,digit,shell):
    key=(r,digit,shell)
    if key in _sp: return _sp[key]
    R=2*r; N=2*R
    y,x=np.mgrid[0:N,0:N]; x=x-N/2+0.5; y=y-N/2+0.5
    d=np.sqrt(x*x+y*y); nx=x/R; ny=y/R; nz=np.sqrt(np.clip(1-nx*nx-ny*ny,0,1))
    l=np.array([-0.45,-0.6,0.66]); l/=np.linalg.norm(l)
    diff=np.clip(nx*l[0]+ny*l[1]+nz*l[2],0,1)
    h=l+np.array([0,0,1.0]); h/=np.linalg.norm(h)
    spec_=np.clip(nx*h[0]+ny*h[1]+nz*h[2],0,1)**45
    shade=0.5+0.6*diff; disc=(d<0.62*R)
    base=np.zeros((N,N,3)); wcol=np.zeros((N,N,3))
    for i in range(3): base[:,:,i]=shell[i]*shade; wcol[:,:,i]=255*(0.78+0.3*diff)
    rgb=np.where(disc[:,:,None],wcol,base)
    edge=(np.abs(d-0.62*R)<2.5); rgb=np.where(edge[:,:,None],rgb*0.7,rgb)
    rgb=np.clip(rgb+spec_[:,:,None]*(0.55*255),0,255).astype(np.uint8)
    a=(np.clip((R-d)/1.8,0,1)*255).astype(np.uint8)
    im=Image.fromarray(rgb,"RGB").convert("RGBA"); im.putalpha(Image.fromarray(a,"L"))
    fs=R*1.0 if len(digit)==1 else R*0.78
    ImageDraw.Draw(im).text((N/2,N/2+R*0.03),digit,font=F(fs),fill=navy,anchor="mm")
    _sp[key]=im; return im
def shadow(r):
    if r in _sh: return _sh[r]
    w=int(3.0*r); h=int(0.8*r)
    m=Image.new("L",(w+40,h+40),0); ImageDraw.Draw(m).ellipse([20,20,20+w,20+h],fill=150)
    _sh[r]=m.filter(ImageFilter.GaussianBlur(12)); return _sh[r]
def star(d,cx,cy,rad,col,inner=0.25):
    pts=[]
    for i in range(8):
        a=i*math.pi/4-math.pi/2; rr=rad if i%2==0 else rad*inner
        pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
    d.polygon(pts,fill=col)
def shells(g):
    n=len(g["balls"]); main=BLUE_SHELL if g.get("color","blue")=="blue" else GOLD_SHELL
    return [GOLD_SHELL if (g.get("bonus") and i==n-1) else main for i in range(n)]
CONF=[gold,white,(90,150,255),(255,130,140)]
# confetti events
ev=[]
def addballs(ss,n,r,gap,cy,starts,cnt):
    tot=n*2*r+(n-1)*gap; x=(W-tot)/2
    for i in range(n): ev.append((ss+starts[i],x+r+i*(2*r+gap),cy,cnt))
def final_layout():
    if K==1:
        n=len(games[0]["balls"]); r=min(100,int((860-gap_for(n)*(n-1))/(2*n)))
        return [(Y0+130,Y0+400,r)]
    out=[]
    for i in range(K):
        n=len(games[i]["balls"]); r=min(80,int((860-gap_for(n)*(n-1))/(2*n)))
        out.append((Y0+20+i*305,Y0+205+i*315,r))
    return out
FL=final_layout()
F_STARTS=[[0.15+0.12*i+0.55*gi for i in range(len(g["balls"]))] for gi,g in enumerate(games)]
for gi,g in enumerate(games):
    n=len(g["balls"]); addballs(S[f"g{gi}"][0],n,r_for(n),gap_for(n),Y0+400,glocks[gi],26)
    addballs(S["final"][0],n,FL[gi][2],gap_for(n),FL[gi][1],F_STARTS[gi],8)
cr=random.Random(3); parts=[]
for (t0,cx,cy,n) in ev:
    for _ in range(n):
        a=cr.uniform(0,6.283); sp=cr.uniform(250,750)
        parts.append((t0,cx,cy,math.cos(a)*sp,math.sin(a)*sp-300,cr.choice(CONF),cr.uniform(9,18)))
locks_abs=[S[f"g{gi}"][0]+x for gi in range(K) for x in glocks[gi]]
fr=random.Random(11)
fall=[(fr.uniform(0,W),fr.uniform(0,2.5),fr.uniform(350,650),fr.uniform(8,16),fr.uniform(14,26),fr.choice(CONF),fr.uniform(0,6.28)) for _ in range(90)]
def ctext_c(d,t,cy,size,fill,shadow_col=(60,0,10),so=6):
    f=F(size)
    d.text((W/2+so,cy+so),t,font=f,fill=shadow_col,anchor="mm"); d.text((W/2,cy),t,font=f,fill=fill,anchor="mm")
def fit(d,text,maxw,size):
    while size>30 and d.textlength(text,font=F(size))>maxw: size-=4
    return size
def ball(im,d,cx,cy,r,s,digit,since,shell):
    if s<=0: return
    if 0<since<0.5:
        k=since/0.5; gs=int(2*r*2.6*(0.6+k))
        gm=glow.resize((gs,gs),Image.BILINEAR).point(lambda v:int(v*0.8*(1-k)))
        im.paste((255,215,80),(int(cx-gs/2),int(cy-gs/2)),gm)
    if 0<since<0.35:
        k=since/0.35; rr=r*(1+1.0*k); a=1-k
        col=(int(150*(1-a)+255*a),int(20*(1-a)+205*a),int(20*(1-a)+40*a))
        d.ellipse([cx-rr,cy-rr,cx+rr,cy+rr],outline=col,width=max(2,int(9*a)))
        if k<0.7: star(d,cx+r*0.55,cy-r*0.7,r*0.35*(1-k),white)
    sh=shadow(r); sw=max(2,int(sh.width*s)); shh=max(2,int(sh.height*s))
    shs=sh.resize((sw,shh),Image.BILINEAR).point(lambda v:int(v*0.55))
    im.paste((40,0,10),(int(cx-sw/2),int(cy+r*0.88*s-shh/2)),shs)
    sp=sprite(r,digit,shell); dia=max(2,int(2*r*s)); spr=sp.resize((dia,dia),Image.LANCZOS)
    im.paste(spr,(int(cx-dia/2),int(cy-dia/2)),spr)
PILL={"blue":((10,50,200),(60,120,255)),"gold":((180,120,0),(240,175,30))}
def pill(im,d,text,y,color,off=0):
    fill,hi=PILL[color]; x0=140+off; x1=W-140+off
    d.rounded_rectangle([x0+4,y+8,x1+4,y+104],radius=48,fill=(50,0,10))
    d.rounded_rectangle([x0,y,x1,y+96],radius=48,fill=fill,outline=gold,width=5)
    d.rounded_rectangle([x0+12,y+8,x1-12,y+44],radius=30,fill=hi)
    fs=fit(d,text,x1-x0-60,54)
    d.text((W/2+off+3,y+55),text,font=F(fs),fill=(30,0,20),anchor="mm"); d.text((W/2+off,y+52),text,font=F(fs),fill=white,anchor="mm")
def row(im,d,lt,g,r,gap,cy,locks,spin,ex=1.0,pulse=0.0):
    balls=g["balls"]; n=len(balls); sh=shells(g)
    tot=n*2*r+(n-1)*gap; x0=(W-tot)/2
    for i,ch in enumerate(balls):
        mx=g.get("bonus_max",g.get("max",9)) if (g.get("bonus") and i==n-1) else g.get("max",9)
        mn=g.get("min",0)
        if spin:
            s=pop(lt,APPEAR+0.05*i,0.3); lock=locks[i]
            if lt>=lock: s*=1+0.2*max(0,1-(lt-lock)/0.3)**2
            span=mx-mn+1
            show=ch if lt>=lock else str(mn+int(lt*22+i*3+int(ch))%span)
            wob=math.sin(lt*45+i*2)*3 if lt<lock else 0
        else:
            lock=locks[i]; s=pop(lt,lock,0.35); show=ch; wob=0
        ball(im,d,x0+r+i*(2*r+gap),cy+wob,r,s*ex*(1+pulse),show,lt-lock,sh[i])
def badge_params(t):
    if t<0.3: return 0.0,540,800
    if t<2.0: return 0.85*pop(t,0.3,0.55)*(1+0.012*math.sin(t*3)),540,800
    k=oc((t-2.0)/0.6); s=0.85+(0.52-0.85)*k; cy=800+(471-800)*k
    if t>2.6: s=0.52*(1+0.008*math.sin((t-2.6)*4)); cy=471
    return s,540,cy
def frame(t):
    im=bg.copy()
    sm=Image.new("L",(W//4,H//4),0); sd=ImageDraw.Draw(sm)
    off=t*0.18; n=18; cx0,cy0=W/8,1180/4
    for i in range(n):
        a0=off+i*2*math.pi/n; a1=a0+math.pi/n
        sd.polygon([(cx0,cy0),(cx0+900*math.cos(a0),cy0+900*math.sin(a0)),(cx0+900*math.cos(a1),cy0+900*math.sin(a1))],fill=255)
    rays=sm.filter(ImageFilter.GaussianBlur(1.2)).resize((W,H),Image.BICUBIC)
    mask=ImageChops.multiply(rays,radial.point(lambda v:v*3)).point(lambda v:min(255,v//4))
    im.paste((255,110,120),(0,0),mask)
    d=ImageDraw.Draw(im)
    for (x,y,sp,sz,ph0) in sparks:
        y2=(y-sp*t)%H; a=0.2+0.8*math.sin(t*2.6+ph0)**2
        pc=im.getpixel((int(x)%W,int(y2)%H)); col=tuple(int(pc[i]*(1-a)+255*a) for i in range(3))
        star(d,x,y2,sz*(0.6+0.4*a),col,0.3)
    name,ss,dur=[s for s in scenes if s[1]<=t<s[1]+s[2]][0] if t<TOTAL else scenes[-1]
    lt=t-ss
    if name=="final":
        for (x,dl,sp,w,h,col,ph0) in fall:
            y=-30+(lt-dl)*sp
            if 0<y<H+30:
                xx2=x+math.sin(lt*3+ph0)*25; d.rectangle([xx2-w/2,y-h/2,xx2+w/2,y+h/2],fill=col)
    bs,bcx,bcy=badge_params(t)
    if bs>0.02:
        wpx=1080*bs
        sh=Image.new("L",(int(wpx)+120,int(wpx)+120),0); ImageDraw.Draw(sh).ellipse([60,70,60+int(wpx),70+int(wpx)],fill=140)
        sh=sh.filter(ImageFilter.GaussianBlur(22)); im.paste((40,0,10),(int(bcx-wpx/2-60),int(bcy-wpx/2-60)),sh)
        b=badge_at(wpx); im.paste(b,(int(bcx-wpx/2),int(bcy-wpx/2)),b)
        d=ImageDraw.Draw(im); R=534*bs+18
        for i in range(40):
            a=i*2*math.pi/40-math.pi/2; on=((i+int(t*10))%3==0)
            bx=bcx+R*math.cos(a); by=bcy+R*math.sin(a); rr=max(3,9*bs/0.52*0.55)
            d.ellipse([bx-rr,by-rr,bx+rr,by+rr],fill=(255,244,170) if on else (150,105,15))
    d=ImageDraw.Draw(im)
    header=spec["header"]
    if name=="intro":
        ex=max(0.0,1-max(0,lt-2.0)/0.3)
        s1=pop(lt,1.0,0.45)*ex; s2=pop(lt,1.25,0.4)*ex
        if s1>0:
            fs=fit(d,spec["title"],960,104); ctext_c(d,spec["title"],1390,fs*s1,gold,so=7)
        if s2>0:
            w=620*s2; h=92*s2
            d.rounded_rectangle([W/2-w/2,1510-h/2,W/2+w/2,1510+h/2],radius=46*s2,fill=(10,50,200),outline=gold,width=5)
            d.text((W/2,1512),spec["date_label"],font=F(52*s2),fill=white,anchor="mm")
    elif name.startswith("g"):
        gi=int(name[1:]); g=games[gi]; n=len(g["balls"])
        ctext_c(d,header,Y0-5,fit(d,header,900,46),white,so=4)
        ex=min(1.0,max(0.0,(dur-lt)/0.2))
        pill(im,d,g["name"],Y0+90,g.get("color","blue"),off=(1-oc(lt/0.4))*(-900 if gi%2==0 else 900)+(1-ex)*(900 if gi%2==0 else -900))
        row(im,d,lt,g,r_for(n),gap_for(n),Y0+400,glocks[gi],True,ex)
    else:
        ctext_c(d,header,Y0-10,fit(d,header,900,46),white,so=4)
        pu=0.04*math.sin(2*math.pi*1.4*lt) if lt>1.2 else 0
        for gi,g in enumerate(games):
            py,rcy,r=FL[gi]; n=len(g["balls"]); dl=0.55*gi
            pill(im,d,g["name"],py,g.get("color","blue"),off=(1-oc((lt-dl)/0.35))*(-900 if gi%2==0 else 900) if lt-dl<0.35 else 0)
            row(im,d,lt,g,r,gap_for(n),rcy,F_STARTS[gi],False,1.0,pu)
        ft=0.55*K+0.85
        s=pop(lt,ft,0.45)
        if s>0 and ft<lt+1:
            blink=1.0 if lt<ft+0.6 else (1.0 if int((lt-ft-0.6)*2.5)%2==0 else 0.6)
            col=(int(120*(1-blink)+255*blink),int(20*(1-blink)+205*blink),int(20*(1-blink)+40*blink))
            yb=(Y0+680) if K==2 else (Y0+620)
            ctext_c(d,"DID YOU HIT?",yb,84*s,col,so=6); ctext_c(d,"Comment below!",yb+70,44*s,white,so=3)
    d=ImageDraw.Draw(im)
    for (t0,cx,cy,vx,vy,col,sz) in parts:
        dt=t-t0
        if 0<dt<1.0:
            x=cx+vx*dt; y=cy+vy*dt+900*dt*dt/2; q=sz*(1-dt)
            d.rectangle([x-q/2,y-q/2,x+q/2,y+q/2],fill=col)
    pk=max([0.03*(1-(t-la)/0.12) for la in locks_abs if 0<=t-la<0.12]+[0])
    if pk>0:
        z=1+pk; big=im.resize((round(W*z),round(H*z)),Image.BILINEAR)
        l=(big.width-W)//2; tp=(big.height-H)//2; im=big.crop((l,tp,l+W,tp+H))
    return im
def audio(path):
    sr=44100; n=int(TOTAL*sr)+sr; a=np.zeros(n)
    def add(t0,sig,amp):
        i=int(t0*sr); j=min(n,i+len(sig))
        if i<n: a[i:j]+=amp*sig[:j-i]
    def ding(f,dur=0.5):
        x=np.arange(int(dur*sr))/sr
        return (np.sin(2*np.pi*f*x)+0.35*np.sin(2*np.pi*2*f*x)+0.15*np.sin(2*np.pi*3*f*x))*np.exp(-x*7)
    def thud(f=170,dur=0.25):
        x=np.arange(int(dur*sr))/sr; return np.sin(2*np.pi*(f*np.exp(-x*8))*x)*np.exp(-x*14)
    def sweep(f0,f1,dur=0.3):
        x=np.arange(int(dur*sr))/sr; return np.sin(2*np.pi*(f0*x+(f1-f0)*x**2/(2*dur)))*np.sin(np.pi*x/dur)
    def tick():
        x=np.arange(int(0.02*sr))/sr; return np.sin(2*np.pi*1700*x)*np.exp(-x*220)
    add(0.3,sweep(200,700,0.4),0.3)
    for tt in (0.35,1.0,1.25): add(tt,thud(),0.7)
    for i,f in enumerate([783.99,1046.5,1318.5]): add(1.6+0.1*i,ding(f,0.6),0.25)
    add(2.0,sweep(900,250,0.5),0.22)
    notes=[523.25,587.33,659.25,783.99,880.0,1046.5]
    for gi in range(K):
        s0=S[f"g{gi}"][0]; locks=glocks[gi]; add(s0,sweep(250,900),0.25)
        k=s0+APPEAR; tk=tick()
        while k<s0+locks[-1]:
            add(k,tk,0.14); k+=0.055
        for i,st in enumerate(locks):
            add(s0+st,ding(notes[min(i,5)]),0.5); add(s0+st,thud(140,0.2),0.55)
    f0=S["final"][0]; add(f0,sweep(250,900),0.2)
    ft=0.55*K+0.85
    for i,f in enumerate([1046.5,1318.5,1568.0,2093.0]): add(f0+ft+0.09*i,ding(f,0.8),0.3)
    a=a[:int(TOTAL*sr)]; a=np.clip(a,-1,1); fade=int(0.3*sr); a[-fade:]*=np.linspace(1,0,fade)
    with wave.open(path,"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((a*30000).astype("<i2").tobytes())
if PREVIEW:
    base=os.path.splitext(OUT)[0]
    for t in PREVIEW: frame(t).save(f"{base}_p{t:.2f}.png")
    print("scenes",[(n,round(s,2),round(d,2)) for n,s,d in scenes],"total",round(TOTAL,2))
else:
    wav=OUT+".fx.wav"; audio(wav); tmp=OUT+".tmp.mp4"
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",wav,"-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",tmp],stdin=subprocess.PIPE)
    for i in range(int(TOTAL*FPS)): p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close(); rc=p.wait()
    if rc==0: os.rename(tmp,OUT); os.remove(wav)
    print("rc",rc,"duration",round(TOTAL,2))
