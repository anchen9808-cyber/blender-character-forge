"""Transfer garment patterns and textile frequencies from the material descriptions to glTF."""
import json,zlib,struct,functools
from pathlib import Path
import numpy as np

def srgb(x):return np.where(x<=.0031308,x*12.92,np.maximum(x,0.)**(1/2.4)*1.055-.055)
def hexlin(s):
    x=np.array([int(s[i:i+2],16) for i in (0,2,4)],'f')/255
    return np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4)
def png(data):
    def piece(tag,b):return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b))
    q=np.rint(np.clip(data,0.,1.)*255.).astype('u1')
    h,w=q.shape[:2];hdr=struct.pack('>2I5B',w,h,8,0 if q.ndim==2 else 2,0,0,0)
    raw=b''.join(b'\0'+line.tobytes() for line in q)
    return b'\x89PNG\r\n\x1a\n'+piece(b'IHDR',hdr)+piece(b'IDAT',zlib.compress(raw,7))+piece(b'IEND',b'')
def normalize(d):return (d-np.mean(d))/max(.00001,np.std(d))
def field(rng,x,y,k,b=1.):
    nx=int(k);ny=max(int(k*b),2)
    p=rng.normal(0,1,(ny,nx))
    x=x*nx;y=y*ny
    ix=np.floor(x).astype(int)%nx;iy=np.floor(y).astype(int)%ny
    u=x%1;v=y%1;u=u*u*(3.-2*u);v=v*v*(3.-2*v)
    nx1=(ix+1)%nx;ny1=(iy+1)%ny
    return normalize((p[iy,ix]*(1.-u)+p[iy,nx1]*u)*(1.-v)+(p[ny1,ix]*(1.-u)+p[ny1,nx1]*u)*v)
@functools.lru_cache(None)
def tile(kind):
    size=192 if kind in ('fine','grain') else 256
    y,x=(np.indices((size,size))+.5)/size
    rng=np.random.default_rng({'felt':192,'twill':342,'knit':44,'fine':83,'grain':1583}.get(kind,712))
    tau=np.pi*2
    a=field(rng,x,y,11);b=field(rng,x,y,41);c=field(rng,x,y,92)
    micro=field(rng,x,y,size)
    if kind=='twill':
        d=np.sin((x*49.+y*43.)*tau+b*.033)+.34*np.sin((x*-87.+y*72.)*tau)
        h=.33*b+.75*d+.22*c+.35*micro;l=.44*a+.46*b+.593*d+.34*c
    elif kind=='knit':
        d=np.sin(x*45*tau+.93*np.cos(y*31*tau))*np.cos(y*32*tau)
        h=.23*b+.774*c+.536*d+.34*micro;l=.31*a+.64*b+.48*c+.623*d+.282*micro
    elif kind=='felt':
        h=.52*b+.77*c+.41*micro+.24*a
        l=.56*b+.76*c+.337*micro+.54*a
    elif kind=='grain':
        d=np.sin((y*36.+x*.08)*tau+.23*field(rng,x,y,5.,3.6)+.06*np.sin(17*tau*x))
        h=.36*b+.47*c+.16*d+.48*micro;l=.23*a+.47*b+.43*c+.681*d+.197*micro
    else:
        h=.56*b+.594*c+.46*micro;l=.51*a+.517*b+.72*c
    sx=np.roll(h,-1,1)-np.roll(h,1,1);sy=np.roll(h,-1,0)-np.roll(h,1,0)
    n=np.stack([-sx,-sy,np.full_like(sx,2.1)],2)
    n/=np.linalg.norm(n,axis=2,keepdims=True)
    delta={'twill':.077,'felt':.152,'knit':.086,'fine':.05,'grain':.112}[kind]
    mx=1+1.78*delta
    rgb=np.clip((1.+delta*np.clip(normalize(l),-2.15,1.78))/mx,0,1)
    return png(srgb(rgb)),png(.5+.5*n),mx
def pattern(m):
    nodes={a['label']:a for a in m['nodes'].values()}
    if '纱线颜色' in nodes:
        colors=np.array(nodes['纱线颜色']['ramp'])[:,1:4]
        w=nodes['线宽']['inputs'][-1][1];f=nodes['相位']['inputs'][-1][1]
        dim=256 if len(colors)>2 else 12
        y,x=(np.indices((dim,256))+.5)/np.array([dim,256])[:,None,None]
        k=((x+f)%1<w).astype(int)
        if len(colors)>2:k+=((y+f)%1<w).astype(int)
        return png(srgb(colors[k]))
    if '经纱' in nodes and '纬纱' in nodes:
        y,x=(np.indices((384,384))+.5)/384
        def clr(uv,label):
            pal=np.array(nodes[label]['ramp'])
            return pal[np.searchsorted(pal[:,0],uv,side='right')-1,1:4]
        a=clr(x,'经纱');b=clr(y,'纬纱')
        col=.628*(a+b)*.5+.372*np.minimum(a,b)
        col*=1+.055*np.sin((x*94.+y*94.)*np.pi*2)[:,:,None]
        return png(srgb(col))
    return None
def fabric(m,count):
    name=m['name'];nodes={a['label']:a for a in m['nodes'].values()}
    if '纱线颜色' in nodes or '格距' in nodes:return 'pattern'
    if '微表面' not in nodes or count<570 or m['metal']>.3 or '单丝' in name:return None
    if any(key in name for key in ('绒  ·  内垫','羊圈绒','霜蓝  ·  羊','内衬  ·  贴身','贝雷帽  ·  深','呢大衣  ·  孔','羊羔绒  ·  内')):return 'felt'
    if any(key in name for key in ('绒线','纤维','单丝','针目','拉毛','细绒','车线','线迹','边线','飞絮','明线')):return None
    if '木纹' in name or '枫木  ·  板' in name:return 'grain'
    if m['prop'].get('Weft') or any(k in name for k in ('牛仔','丹宁','工装裤','卡其','帆布','雪裤','紫','夹克')):return 'twill'
    if m['rough']>.725:return 'knit'
    if m['rough']>.38:return 'fine'
    return None
def charts(data,tri,kind):
    if kind is None:return data,tri,None
    if kind=='pattern':return data,tri,data[:,12:14].copy()
    a,b,c=np.moveaxis(data[tri,:3],1,0)
    face=np.cross(b-a,c-a)
    axis=np.argmax(np.abs(face),axis=1)
    # Small repeated projections in local coordinates, with seams only at major direction changes.
    ix,idx=np.unique((tri+len(data)*axis[:,None]).ravel(),return_inverse=True)
    v=data[ix%len(data)];ax=ix//len(data)
    q=v[:,6:9]
    uv=np.empty((len(v),2),'f')
    for j,(r,s) in enumerate(((1,2),(0,2),(0,1))):
        t=ax==j;uv[t]=q[t,r,None]*np.array([1,0])+q[t,s,None]*np.array([0,-1])
    if kind=='grain':uv[:]=q[:,[2,0]]
    uv/=dict(twill=39.,knit=27.,felt=23.,fine=31.,grain=62.)[kind]
    uv-=np.floor(uv.min(0))
    return v,idx.reshape(-1,3).astype('i'),uv
def featherFace(v,m):
    # Join the illumination at the overlap of the original eyelid and cheek patches.
    # Work only on shading attributes. Silhouette vertices, UVs and face colors are untouched.
    if '面部' not in m['name']:return
    x,depth,z=v[:,6:9].T
    xabs=abs(x)
    mask=(depth<-22)&(xabs<50)&(z>12.)&(z<65.)
    if not mask.any():return
    ax=xabs[mask];az=z[mask]
    def transition(t):
        h=np.clip(t,0,1);return h*h*(3.-2.*h)
    lower=transition((az-17.)/3.6)*transition((35.0-az)/6.2)
    upper=transition((az-43.)/5.9)*transition((58.-az)/5.)
    outer=transition((ax-34.)/5.)*transition((az-24.)/6.)*transition((47.-az)/5.5)
    effect=np.maximum.reduce([lower,upper,outer])*transition((ax-7.9)/5.9)*transition((49.-ax)/6.3)
    # Splat onto the head's own x/z surface domain, convolve with a normalized tent,
    # sample back bilinearly. Handles disconnected patches and uneven tessellation.
    xx=(x[mask]+56.)*2.;yy=(z[mask]-5.)*2.
    W,H=224,140
    ix=xx.astype(int);iy=yy.astype(int);dx=xx-ix;dy=yy-iy
    idx=iy*W+ix
    bins=[(idx,(1-dx)*(1-dy)),(idx+1,dx*(1-dy)),(idx+W,(1-dx)*dy),(idx+W+1,dx*dy)]
    features=np.column_stack([np.ones(len(xx)),v[mask,3:6],v[mask,14:17]])
    weights=np.stack([sum(np.bincount(e,weights=k*col,minlength=W*H) for e,k in bins) for col in features.T],axis=1).reshape(H,W,-1)
    for rep in range(2):
        for axis in [0,1]:
            weights=sum(np.roll(weights,j,axis)*w for j,w in enumerate((1.,3.,5.,6.,5.,3.,1.),-3))
    flat=weights.reshape(H*W,-1)
    blurred=sum(flat[e]*k[:,None] for e,k in bins)
    out=blurred[:,1:]/np.maximum(blurred[:,0:1],1.e-7)
    # Do not blur gaze, actual lip corners and nostril normals.
    q=effect[:,None]**.64
    normal=v[mask,3:6]*(1.-q*.92)+out[:,:3]*(q*.92)
    v[mask,3:6]=normal/np.maximum(.001,np.linalg.norm(normal,axis=1,keepdims=True))
    factor=np.maximum(q,transition((ax-7.8)/5.)[:,None]*.56)
    v[mask,14:17]=v[mask,14:17]*(1.-factor)+out[:,3:6]*factor

def colorize(data,m,num):
    nm=m['name'];meta=m['prop']
    c=data[:,9:12].copy()
    ao=np.clip(data[:,14]*.524+data[:,15]*.341+data[:,16]*.135,0.,1.)
    skin='Warmth'==meta.get('Surface tint');hair=meta.get('clay_role')=='hair'
    if '单丝' in nm:
        # Soften tiny white glints without changing the source swatches or the lock gradient.
        if nm.endswith('亮'):c*=.774
        elif nm.endswith('浅'):c*=.89
    if '玳瑁' in nm or '琥珀镜' in nm:
        q=data[:,6:9]
        u=np.sin(q[:,0]*.996+q[:,2]*2.83+q[:,1]*2.46)*.5+np.cos(q[:,2]*.945+q[:,1]*3.15-q[:,0]*1.865)*.36+.26
        w=np.clip((u-.42)/.32,0.,1.)[:,None]
        c=hexlin('241614')*(1.-w)+hexlin('935026')*w
    if 'Tweedy' in meta:
        m0=next((a for a in m['nodes'].values() if a['label'].startswith('固有色')),None)
        if m0:
            r=np.array(m0['ramp'])[:,1:4]
            v=np.mean(r,axis=0)/np.maximum(.01,m['diffuse'][:3])
            c*=np.clip(1.+(v-1.)*.61,.72,1.48)
    strength=.87
    if skin:strength=.478
    if '眼白' in nm:strength=.42
    if hair:strength=.775 if '单丝' not in nm else .678
    if m['metal']>.4:strength=.493
    if '瞳光' in nm:strength=.04
    light=1.-ao*strength
    if skin:
        c[:,0]*=1.+ao*.087
        c[:,1]*=1.-ao*.084
        c[:,2]*=1.-ao*.087
    if any(k in nm for k in ('睫毛','瞳孔','眉形','鼻翼','虹膜外环','唇线')):c*=.83
    if hair:
        c*=.987 if num==8 else .932
    if num!=9:
        ground=np.clip(1.-data[:,2]/.062,0.,1.)**2
        light*=1.-.255*ground
    c*=np.maximum(.085,light)[:,None]
    contact=.665 if skin else .54 if '眼白' in nm else .927
    return np.clip(c,0.,1.35),np.clip(1.-ao*contact,.104,1.)
