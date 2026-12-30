"""Colour decisions shared by the editable sources and portable display.
Colours here are linear RGB unless specified as sRGB hex. No changes to geometry."""
import math,numpy as np
landmarks={}
def eyeprofile(i,q):
    x,y,z=q.T
    minus,plus=[np.array(landmarks[str(i)]['gaze'][k]) for k in ('-1','1')]
    cx,w,ix,iz,ir,mid,tilt,a,d=np.where((x<0)[:,None],minus,plus).T
    ux=np.clip((x-cx)*np.sign(cx)/w,-1.1,1.1)
    u=np.clip(ux,-1,1);v=np.maximum(0.0001,1.-u*u)
    upper=mid+tilt*u+v**.807*(a+.116*u)
    lower=mid+tilt*u-v**.493*(d-.331*u-.852*u*u)
    return ix,iz,ir,upper,lower,ux
def bell(dx,dz,rx,rz):
    return np.exp(-np.minimum(42.,(dx/rx)**2+(dz/rz)**2))
def hexlin(s):
    x=np.array([int(s[i:i+2],16) for i in (0,2,4)],'f')/255
    return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def unit(t):return np.clip(t,0.,1.)
def step(t):
    u=unit(t)
    return u*u*(3.-2.*u)
def lerp(a,b,r):
    return a+(b-a)*np.asarray(r,dtype='f')[...,None]
def mult(rgb,v):return rgb*np.asarray(v,dtype='f')
def chroma(c,s=.9,g=1.):
    y=c@np.array([.253,.662,.085],'f')
    return mult(lerp(y[...,None],c,s),g)
def roll(c,threshold=.83):
    d=np.maximum(c-threshold,0.)
    return np.minimum(c,threshold)+(1-threshold)*(1.-np.exp(-d/(1-threshold)))
def anyof(s,words):return any(w in s for w in words.split('|'))
def classify(n):
    if '面部' in n:return 'skin'
    if '雀斑' in n:return 'spots'
    if '眼白' in n:return 'eyes'
    if '瞳光' in n:return 'glint'
    if '琥珀虹膜' in n:return 'iris'
    if anyof(n,'瞳孔|虹膜外环|睫毛|眼缘'):return 'liner'
    if anyof(n,'耳廓|颈部|脸颊|手指|指节|掌心|手背|手臂'):return 'ear'
    if anyof(n,'唇线|鼻翼'):return 'lip'
    if n.startswith('04 ') and anyof(n,'胎发底|单丝|发束'):return 'hair'
    if anyof(n,'细眉|眉形'):return 'brow'
    if anyof(n,'偏光|镜面|镜片|光圈|玻璃|晶粒|晶体|积雪|雪粒|闪点'):return 'glass'
    if anyof(n,'铜|镍|金属|枪灰|镀铬|钢|铝|铆钉'):return 'metal'
    if anyof(n,'防水面|雨衣|雨靴|樱桃红|橡胶|防水胶'):return 'rubber'
    if anyof(n,'皮革|植鞣|油蜡皮|防水革|麂皮|翻毛皮|皮带|皮面'):return 'leather'
    if anyof(n,'羊圈绒|内垫|绒线|羊羔绒|摇粒绒|圈绒'):return 'felt'
    if anyof(n,'毛衣|毛线|羊毛|呢大衣|罗纹|毛羽|绞花|细针织|针目|纱线|呢绒|翻边'):return 'knit'
    return 'fabric'
# Hair remains brunette, raven, copper or honey. Recover cool linear-light separation
# in the deepest strands, and make the front wisps share the lock's pigment family.
strands={}
def tintskin(c,q,i):
    # Preserve the individual facial paint, open warmly lit cheeks and cool the orbital recess.
    x,y,z=q.T;ax=np.abs(x)
    front=step((-y-15.)/20.)
    boy=i in (2,3,6,7)
    def bell(dx,dz,rx,rz):
        return np.exp(-np.minimum(28.,(dx/rx)**2+(dz/rz)**2))
    val=mult(c,[.992,.974,.992] if not boy else [.986,1.026,1.076])
    if i==7:val=mult(c,[1.035,1.034,1.027])
    val=chroma(val,.923 if boy else .954,1.)
    # Reduced width pink on the bridge with a diffuse transition instead of a line of red.
    flush=front*(.89*bell(ax-30,z-22.6,16.,8.6)+.41*bell(x,z-23.4,13.4,7.6))
    cloud=step((ax-6.)/6.)*bell(ax-26,z-33.,19.,7.75)*front
    red=hexlin(('CD6950' if i!=7 else 'AE6146') if boy else 'ED9184')
    val=lerp(val,red,(.044 if boy else .105)*flush)
    val=lerp(val,hexlin('653F45' if boy else '9C6970'),cloud*(.204 if boy else .145))
    lip=front*bell(x,z-12.,12.,3.2)
    val=lerp(val,hexlin('BC674B' if boy else 'D98073'),.048*lip)
    # Amber shadow toward the ears and a restrained soft pink at the chin.
    marks=landmarks[str(i)]
    nx,nz,kx,kz,npower=marks['nose']
    mx,mz,mw,mr,ma,md=marks['lip']
    # Layer the soft coral of the cheek, the lower eyelid and the warm bridge.
    under=front*bell(ax-30.4,z-25.7,18.78,8.49)
    under+=front*.43*bell(ax-17.,z-26.,22.5,7.8)
    bright=(.167,.224,.067,.043,.284,.238,.061,.047,.194)[i]
    val=lerp(val,hexlin('EA6656' if not boy else 'CA5E47' if i!=7 else '944733'),under*bright)
    bridge=front*bell(x-nx,z-nz,6.24*kx,5.65*kz)
    val=lerp(val,hexlin('DB584B' if i!=7 else 'C44E3F'),(.365 if boy else .235)*bridge)
    # A thin veil of cooler ivory keeps the muzzle clear around the bridge.
    clear=front*(.58*bell(x,z-20.1,20.6,6.35)+.82*bell(ax-27.5,z-21.65,24.76,7.27))
    pink=hexlin('F7C7AB' if i!=7 else 'DE9572') if boy else hexlin('F6C2B3')
    clear*=1.-.96*bell(x-nx,z-nz,9.6,8.74)
    val=lerp(val,pink,clear*(.219 if boy and i!=7 else .108 if boy else .094))
    # Shadow is keyed to each character's own lid curve and remains in place when the head is rotated.
    for key,spec in marks['gaze'].items():
        k=int(key);cx,w,ix,iz,ir,up,tilt,arc,dip=spec
        u=(x-cx)*k/w;v=np.clip(1.-u*u,0,1)
        upper=up+tilt*u+v**.807*(arc+.116*u)
        lower=up+tilt*u-v**.493*(dip-.331*u-.852*u*u)
        mask=front*step((1.20-np.abs(u))/.39)
        umbra=bell(z-lower+.35,u,3.17,1.56)+.36*bell(z-lower-1.,u,6.24,1.22)
        socket=(.25,.243,.318,.566,.256,.239,.303,.536,.218)[i]
        val=lerp(val,hexlin('512C34' if boy else '964F4F'),mask*umbra*socket)
        # The warm lower roll and darker fold let the eyelid keep its volume in colour.
        val=lerp(val,hexlin('8F4647' if not boy else '763A39'),.317*mask*bell(z-upper-4.22,u,1.67,1.35))
        val=lerp(val,hexlin('FBB8A5' if not boy else 'EAA281' if i!=7 else 'CE7459'),.412*mask*bell(z-upper-1.67,u,1.07,1.23))
        if not boy:
            val=lerp(val,hexlin('F0A497'),.216*mask*bell(z-lower+1.29,u,.96,1.47))
        elif i in (3,6,7):
            val=lerp(val,hexlin('442937'),.286*mask*bell(z-lower+.94,u,2.14,1.31))
    t=np.clip((x-mx)/mw,-1.76,1.76)
    curve=mz+ma*t+mr*t*t+md*t**3
    val=lerp(val,hexlin('D6655F' if not boy else 'AD4E41'),front*.276*bell(x-mx,z-curve+.76,mw,.935))
    val=lerp(val,hexlin('F49B87' if not boy else 'CE805D'),front*.231*bell(x-mx,z-curve+1.7,mw,1.26))
    grain=.54*np.sin(x*2.643+.689*np.cos(4.47*z))+.47*np.cos(3.48*z+x*.425)+.194*np.cos(4.03*z+.92*x)
    val*=1.+((.004+.014*np.minimum(under,1.))*grain)[:,None]
    return np.clip(val,0.,1.)
def facevalue(c,n,i,q=None,blender=False):
    group=classify(n);boy=i in (2,3,6,7)
    if group=='skin':
        return tintskin(c,q,i) if q is not None else chroma(c,.965)
    if group=='ear':return chroma(c,.92,[1.,1.,1.028])
    if group=='spots':return lerp(c,hexlin('AD7461' if i!=7 else '955439'),.448)
    if group=='eyes':
        val=mult(chroma(c,.87),[.605,.602,.584] if not boy else [.671,.66,.653])
        if q is not None:
            ix,iz,ir,upper,lower,u=eyeprofile(i,q)
            f=step((q[:,2]-lower)/np.maximum(.01,upper-lower))
            shade=.78*step((f-.32)/.66)+.26*step((.19-f)/.2)
            val=lerp(val,mult(val,[.725,.628,.625]),shade)
        if blender:val*=1.28
        return val
    if group=='iris':
        b=mult(chroma(c,.734),[.857,1.036,1.08])
        if q is not None:
            ix,iz,ir,upper,lower,u=eyeprofile(i,q)
            f=step((upper-q[:,2])/np.maximum(.01,upper-lower))
            b*=(.52+.552*step(f*1.56))[:,None]
            # Delicate stroma striations, confined inside the original limbal ring.
            dx,dz=(q[:,0]-ix)/ir,(q[:,2]-iz)/ir
            a=np.arctan2(dx,dz);r=np.hypot(dx,dz)
            filaments=.241*np.sin(39*a+.93*np.cos(8*a)+4.76*r)+.205*np.cos(54*a-2.56*r)+.118*np.sin(82*a+5.24*r)
            band=step((r-.617)/.089)*step((.999-r)/.131)
            depth=step((-dz+.075)*1.191)
            b+=hexlin('834920')*(band*(.034+depth*(.168+.624*filaments)))[:,None]
        return np.clip(b,0.,1.)
    if group=='lip':
        if '鼻翼' in n:return lerp(c,hexlin('924D42'),.395)
        return lerp(c,hexlin('8C4740' if i!=7 else '78352B'),.43)
    if group=='liner':
        if '瞳孔' in n:return mult(c,[.55,.724,.86])
        if '睫毛' in n:return lerp(c,hexlin('341B20'),.28)
        if '眼缘' in n:return lerp(c,hexlin('8E5A56'),.32)
        return mult(chroma(c,.78),.857)
    if group=='brow':return chroma(c,.845,.922 if i==8 else 1.025)
    if group=='hair':
        light=i in (8,5)
        if '单丝' in n:
            ix=next((j for j,a in enumerate(('暗','中','浅','亮')) if a in n),1)
            val=lerp(c,hexlin(strands[i][ix]),.904 if i==8 else .788)
            if i==8:val=mult(val,[.872,.788,.758])
            elif i in (2,3,5):val*=.835
        else:
            gains={1:.842,2:.733,3:.731,4:.88,5:.701,6:.886,7:.914,8:.672}
            val=chroma(c,.735 if i not in (5,8) else .776,gains[i])
            if i==8:val=mult(val,[1.075,1.,.914])
            if '胎发' in n:val*=.72
            if i in (1,4,6,7):val+=np.array([.00076,.00051,.00055])
        if blender and i in (1,4,6,7):val*=1.195
        return val
    return c
def clothvalue(c,n,i,metal=0):
    kind=classify(n)
    if kind=='glass':return c
    if kind=='metal' or metal>.4:return chroma(c,.9,.968)
    if i==9:return chroma(c,.95,.965)
    s=[0.,.882,.875,.879,.898,.896,.893,.894,.917][i]
    c=chroma(c,s)
    # Adapt the density of the dye to each garment. Retain almost-white piping,
    # natural dark thread and a visibly different warm/cool response.
    mid=np.max(c,axis=-1)
    low=1.-step((mid-.019)/.112)
    boost=[0.,.10,.19,.16,.112,.24,.11,.104,.113][i]
    c=c*(1.+boost*low)[...,None]
    if kind=='felt':c=mult(c,[1.014,1.007,1.023])
    if i==8:
        if anyof(n,'霜蓝|羊圈绒|绒衣'):c=mult(c,[.891,.977,1.071])
        elif anyof(n,'内垫|纤维|米白帆布|压褶'):c=mult(c,[.986,1.,1.037])
        elif anyof(n,'藏蓝|防水革|手套|罗纹'):c=mult(c,[.998,1.065,1.06])
    if i==2 and anyof(n,'墨绿|水洗帆布|斜纹布|深绿'):c=mult(c,[1.044,1.015,1.017])
    if i==1 and anyof(n,'珊瑚|樱桃|雨衣|帽沿|翻边'):c=mult(c,[1.033,.873,.865])
    if i==4 and anyof(n,'梅子|罗纹|领口|夹克|烟紫'):c=mult(c,[1.036,.987,.992])
    if i==5 and anyof(n,'呢|青|收边|拉毛'):c=mult(c,[.955,1.041,1.013])
    if i==6 and anyof(n,'姜黄|金黄|绞花|纱线|针脚|毛羽|罗纹'):c=mult(c,[1.012,.975,.882])
    if i==7 and anyof(n,'橙|羽绒|车线|滚边'):c=mult(c,[1.075,1.009,.876])
    return np.clip(c,0.,1.)
def paint(c,n,i,q=None,metal=0,blender=False):
    group=classify(n)
    if group in ('skin','ear','spots','eyes','lip','liner','iris','hair','brow','glint'):
        return facevalue(c,n,i,q,blender)
    return clothvalue(c,n,i,metal)
