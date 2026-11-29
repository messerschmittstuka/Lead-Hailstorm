import numpy as np, math, random
from PIL import Image, ImageDraw, ImageFilter
random.seed(11); np.random.seed(11)
W,H=1920,1080
def fbm(w,h,oct=6,base=4,pers=0.5,seed=0):
    rng=np.random.RandomState(seed); out=np.zeros((h,w),np.float32); amp=1; tot=0
    for o in range(oct):
        n=base*(2**o); g=rng.rand(n+1,int(n*h/w)+2).astype(np.float32)
        im=Image.fromarray((g*255).astype(np.uint8)).resize((w,h),Image.BICUBIC)
        out+=np.asarray(im,np.float32)/255*amp; tot+=amp; amp*=pers
    out/=tot; return (out-out.min())/(out.max()-out.min())
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); X=xx/W; Y=yy/H
bx,by=0.50,0.52
d=np.sqrt(((X-bx)*1.0)**2+((Y-by)*1.35)**2)
glow=np.exp(-d*3.2); glow2=np.exp(-d*9.0); core=np.exp(-d*28)
# ---- sky
top=np.array([14,18,22],np.float32); mid=np.array([54,50,44],np.float32); hor=np.array([156,98,46],np.float32)
t=np.clip(Y/0.62,0,1)[...,None]
sky=top*(1-t)**1.3+mid*(1-(1-t)**2)*0+ (mid*t+top*(1-t))
sky=sky*(1-0.0)+hor*(np.clip((Y-0.38)/0.25,0,1)**2)[...,None]*0.55
cl=fbm(W,H,7,3,0.55,3); cl2=fbm(W,H,6,5,0.5,9)
cloud=np.clip((cl*0.65+cl2*0.5-0.35)*2.2,0,1)
lit=(0.25+2.4*glow)[...,None]
col=sky*(0.55+0.7*cloud[...,None])+np.array([255,150,60],np.float32)*(glow*cloud*1.1)[...,None]*0.55
# ---- smoke column + fireball
sm=fbm(W,H,7,5,0.55,21); sm2=fbm(W,H,6,9,0.5,5)
colx=np.exp(-((X-bx)/(0.07+0.30*np.clip(by-Y,0,1)**0.8))**2)*np.clip((by+0.03-Y)*3.0,0,1)
smoke=np.clip((sm*0.7+sm2*0.5-0.45)*3,0,1)*colx
litm=np.clip(np.exp(-np.abs(Y-by)*2.8)*(0.35+0.9*fbm(W,H,5,6,0.5,61)),0,1)
smcol=np.array([26,23,20],np.float32)*(1-litm[...,None])+np.array([205,112,52],np.float32)*litm[...,None]*0.75
col=col*(1-smoke[...,None]*0.9)+smcol*(smoke[...,None]*0.9)
rim=np.clip(smoke*np.exp(-np.abs(Y-by)*3.5)*glow2*3,0,1)
col+=np.array([255,140,50],np.float32)*(rim*0.45)[...,None]
fire=np.clip(fbm(W,H,6,7,0.55,33)*1.5-0.15,0,1)
ball=np.exp(-(((X-bx)/0.055)**2+((Y-by+0.01)/0.07)**2))*(0.45+0.9*fire)
col+=(np.array([255,120,30],np.float32)*np.clip(ball,0,1)[...,None]*1.6)
col+=(np.array([255,236,180],np.float32)*np.clip(ball**4*1.6,0,1)[...,None])
col+=np.array([255,200,120],np.float32)*(core*1.2)[...,None]
# ---- hills with haze
def ridge(yb,amp,seed,shade,haze):
    r=fbm(W,1,6,3,0.55,seed)[0]; r=(r-r.mean())*amp
    prof=(yb+r)*H
    return (yy>prof[None,:].repeat(H,0)),shade,haze
for yb,amp,seed,sh,hz in [(0.57,0.12,40,0.30,0.55),(0.60,0.10,41,0.22,0.40),(0.62,0.08,42,0.15,0.25)]:
    m,sh,hz=ridge(yb,amp,seed,sh,hz); hazecol=(np.array([110,78,48],np.float32)*(0.4+glow[...,None]*1.4))
    base=np.array([20,22,18],np.float32)*(1+sh)
    layer=base*(1-hz)+hazecol*hz*0.7
    col=np.where(m[...,None],layer+np.array([255,130,40],np.float32)*(glow2[...,None]*0.18),col)
# ---- ground (mud) with puddle reflections
gy=0.66
gm=(Y>gy)
mud=fbm(W,H,7,10,0.6,77)
gd=np.clip((Y-gy)/(1-gy),0,1)
ground=np.array([16,15,12],np.float32)*(0.5+mud[...,None]*1.2)*(1-0.55*gd[...,None])
puddle=np.clip((fbm(W,H,5,6,0.5,12)-0.52)*6,0,1)*np.clip(gd*3,0,1)
refl=col[np.clip((2*int(gy*H)-yy).astype(int),0,H-1),xx.astype(int)]
refl=np.asarray(Image.fromarray(np.clip(refl,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)),np.float32)
ground=ground*(1-puddle[...,None]*0.5)+refl*(puddle[...,None]*0.22)
streak=np.exp(-((X-bx)/0.07)**2)*np.clip(gd*2.2,0,1)*0.5*(0.5+mud)
ground+=np.array([255,120,40],np.float32)*streak[...,None]*0.35
col=np.where(gm[...,None],ground,col)
img=Image.fromarray(np.clip(col,0,255).astype(np.uint8))
# ---- soldiers
SS=2
def soldier_mask(sc,pose,wid=460,hei=560):
    SS3=3; m=Image.new('L',(wid*SS3,hei*SS3),0); dr=ImageDraw.Draw(m)
    ox,oy=wid*SS3*0.42,hei*SS3*0.96
    k=sc*SS3
    def P(x,y): return (ox+x*k,oy+y*k)
    def cap(p,q,w):
        a=P(*p); b=P(*q); dr.line([a,b],fill=255,width=max(1,int(w*k)))
        for c in (a,b): dr.ellipse([c[0]-w*k/2,c[1]-w*k/2,c[0]+w*k/2,c[1]+w*k/2],fill=255)
    if pose==0:   # advancing, rifle at the port
        hip=(0,-46); sh=(7,-83); head=(11,-96)
        cap((2,-48),(15,-24),11); cap((15,-24),(13,-1),9); cap((-2,-48),(-7,-24),11); cap((-7,-24),(-19,-4),9)
        rifle=[(-14,-62),(54,-90)]; elbow=(20,-68); hand=(32,-80)
    elif pose==1: # aiming
        hip=(0,-44); sh=(4,-82); head=(10,-95)
        cap((2,-46),(16,-22),11); cap((16,-22),(18,-1),9); cap((-2,-46),(-12,-22),11); cap((-12,-22),(-22,-2),9)
        rifle=[(-8,-88),(70,-90)]; elbow=(22,-76); hand=(44,-89)
    else:         # crouched run
        hip=(-4,-36); sh=(10,-70); head=(18,-80)
        cap((0,-38),(18,-20),11); cap((18,-20),(14,-1),9); cap((-6,-38),(-22,-24),11); cap((-22,-24),(-30,-3),9)
        rifle=[(-4,-54),(58,-72)]; elbow=(24,-56); hand=(36,-66)
    # coat and torso
    dr.polygon([P(sh[0]-12,sh[1]),P(sh[0]+10,sh[1]+2),P(hip[0]+16,hip[1]+10),P(hip[0]-16,hip[1]+12)],fill=255)
    dr.polygon([P(hip[0]-15,hip[1]),P(hip[0]+15,hip[1]),P(hip[0]+20,hip[1]+22),P(hip[0]-20,hip[1]+22)],fill=255)
    dr.polygon([P(sh[0]-24,sh[1]+2),P(sh[0]-10,sh[1]-2),P(sh[0]-10,sh[1]+28),P(sh[0]-26,sh[1]+26)],fill=255)
    cap((sh[0]+2,sh[1]+1),elbow,8); cap(elbow,hand,7); cap((sh[0]-4,sh[1]+2),(hand[0]-8,hand[1]+3),7)
    cap(rifle[0],rifle[1],4)
    cap((sh[0],sh[1]+2),(head[0]-2,head[1]+8),9)
    r=8.5*k; hx,hy=P(*head); dr.ellipse([hx-r,hy-r,hx+r,hy+r],fill=255)
    dr.pieslice([hx-12.5*k,hy-14*k,hx+12.5*k,hy+8*k],180,360,fill=255)
    dr.polygon([P(head[0]-13,head[1]-5),P(head[0]+14,head[1]-4),P(head[0]+15,head[1]-1),P(head[0]-14,head[1]-1)],fill=255)
    return m.resize((wid,hei),Image.LANCZOS)
def layer(items,sc,blur,shade,haze,rimk):
    L=Image.new('RGBA',(W,H),(0,0,0,0))
    for (x,y,pose) in items:
        m=soldier_mask(sc,pose)
        if blur: m=m.filter(ImageFilter.GaussianBlur(blur))
        mm=np.asarray(m,np.float32)/255
        # rim light from the blast side
        direction=1 if x<bx*W else -1
        sh=np.roll(mm,-direction*max(1,int(3*sc)),axis=1); rimm=np.clip(mm-sh,0,1)
        rgb=np.zeros(mm.shape+(3,),np.float32)+np.array(shade,np.float32)
        rgb=rgb*(1-haze)+np.array([95,62,34],np.float32)*haze
        rgb+=np.array([255,150,60],np.float32)*(rimm*(0.9*math.exp(-abs(x-bx*W)/900)))[...,None]
        a=Image.fromarray(np.dstack([np.clip(rgb,0,255),mm*255]).astype(np.uint8),'RGBA')
        L.alpha_composite(a,dest=(int(x-193),int(y-537)))
    return L
img=img.convert('RGBA')
far=[(60+i*130+random.uniform(-25,25),int(0.665*H)+random.uniform(-4,4),random.choice([0,1,2])) for i in range(15)]
img.alpha_composite(layer(far,0.62,0.8,(10,12,9),0.38,0.55))
mid=[(110+i*225+random.uniform(-35,35),int(0.755*H)+random.uniform(-8,8),random.choice([0,1,2])) for i in range(8)]
img.alpha_composite(layer(mid,1.25,0.5,(6,7,5),0.14,0.65))
near=[(230,1150,0),(1560,1180,2)]
img.alpha_composite(layer(near,2.7,2,(2,3,2),0.0,0.6))
img=img.convert('RGB')
a=np.asarray(img,np.float32)
# ---- tracers + rain
tr=Image.new('RGB',(W,H),(0,0,0)); td=ImageDraw.Draw(tr)
def tracer(x0,y0,x1,y1,w,bow):
    pts=[]; n=36
    for i in range(n+1):
        t=i/n; x=x0+(x1-x0)*t; y=y0+(y1-y0)*t-bow*math.sin(math.pi*t)
        pts.append((x,y))
    for i in range(n):
        f=(i/n)**1.8; c=(int(255*f),int(190*f),int(70*f))
        td.line([pts[i],pts[i+1]],fill=c,width=max(1,int(w*(0.35+0.65*i/n))))
    hx,hy=pts[-1]; td.ellipse([hx-w,hy-w,hx+w,hy+w],fill=(255,240,200))
for (x0,y0,x1,y1) in [(180,820,980,430),(260,860,1040,450),(380,830,1100,420),(1560,830,900,440),(1480,870,860,455),(1680,820,940,420),(700,800,1250,470),(1200,790,640,445)]:
    f0=random.uniform(0.05,0.25); f1=f0+random.uniform(0.38,0.55)
    sx=x0+(x1-x0)*f0; sy=y0+(y1-y0)*f0; ex=x0+(x1-x0)*f1; ey=y0+(y1-y0)*f1
    tracer(sx,sy,ex,ey,random.choice([3,4,5]),random.uniform(0,10))
trb=np.asarray(tr.filter(ImageFilter.GaussianBlur(3)),np.float32)*1.2+np.asarray(tr,np.float32)*0.9
a+=trb
rain=Image.new('L',(W*2,H*2),0); rd=ImageDraw.Draw(rain)
for i in range(1900):
    x=random.uniform(-200,W*2); y=random.uniform(-100,H*2); L=random.uniform(30,110); w=random.choice([1,1,2,2,3])
    rd.line([(x,y),(x-L*0.28,y+L)],fill=int(random.uniform(40,150)),width=w)
rain=rain.resize((W,H),Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
ra=np.asarray(rain,np.float32)/255
a+=(ra[...,None]*np.array([210,205,190],np.float32))*0.55*(0.35+glow[...,None]*1.6)
a+=(ra[...,None]*np.array([150,160,170],np.float32))*0.25
# ---- bloom, grade, vignette, grain, aberration
im=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
bright=np.clip(np.asarray(im,np.float32)-150,0,255)
bl=np.asarray(Image.fromarray(bright.astype(np.uint8)).filter(ImageFilter.GaussianBlur(28)),np.float32)
bl2=np.asarray(Image.fromarray(bright.astype(np.uint8)).filter(ImageFilter.GaussianBlur(8)),np.float32)
a=np.asarray(im,np.float32)+bl*1.1+bl2*0.5
lum=a.mean(2,keepdims=True)
a=a*0.92+lum*0.08
shadow=np.clip(1-lum/120,0,1); a+=np.array([-4,6,10],np.float32)*shadow
a=255*(np.clip(a/255,0,1)**0.95)
v=1-0.62*np.clip(np.sqrt(((X-0.5)*1.05)**2+((Y-0.5)*1.15)**2)*1.35-0.25,0,1)**1.6
a*=v[...,None]
a+=np.random.normal(0,6.5,(H,W,1)).astype(np.float32)
ar=np.clip(a,0,255).astype(np.uint8)
ab=Image.fromarray(ar)
r,g,b=ab.split(); r=r.transform(r.size,Image.AFFINE,(1,0,1.5,0,1,0)); b=b.transform(b.size,Image.AFFINE,(1,0,-1.5,0,1,0))
ab=Image.merge('RGB',(r,g,b))
ab.save('hailstorm_loading.jpg',quality=80,optimize=True,progressive=True)
ab.resize((1280,720)).save('hailstorm_loading_preview.jpg',quality=85)
print('done')
