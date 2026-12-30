"""Swept, split locks. One guide sample carries a location and a local width.
No particles, billboard planes, baked images or external textures.
"""
from studioart import *
def hermite(data,n,power=.78):
    a=np.array(data,dtype=float)
    delta=np.maximum(.001,np.linalg.norm(np.diff(a[:,:3],axis=0),axis=1))**power
    time=np.r_[0,np.cumsum(delta)]
    v=np.linspace(0,time[-1],n)
    prev=np.clip(np.searchsorted(time,v)-1,0,len(a)-2)
    dt=delta[prev,None];t=(v-time[prev])[:,None]/dt
    diff=np.diff(a,axis=0)/delta[:,None]
    tangent=np.vstack((diff[0],(a[2:]-a[:-2])/(time[2:]-time[:-2])[:,None],diff[-1]))
    return a[prev]+t*t*(3-2*t)*(a[prev+1]-a[prev])+dt*t*(1-t)*((1-t)*tangent[prev]-t*tangent[prev+1])
def project(px,py,y):
    root=-.264417381;r=-.0855211
    x=((px-525)/4.23-6.-sin(r)*y)/cos(r)
    z=41+(645-py)/4.23
    return cos(root)*x-sin(root)*z,y,sin(root)*x+cos(root)*z
def screen(pts):return [(*project(u,v,d),*r) for u,v,d,*r in pts]
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),.00001)
def loft(guide,n,side,roll,bend):
    pts=hermite(guide,n)
    for _ in range(3 if len(guide)>7 else 2):
        pts[1:-1,:3]=.52*pts[1:-1,:3]+.24*(pts[:-2,:3]+pts[2:,:3])
    c=pts[:,:3];t=np.linspace(0,1,n)
    tang=unit(np.gradient(c,axis=0))
    up=unit(c-np.array([0,0,57])) if side is None else np.repeat(np.array(side,dtype=float)[None,:],n,axis=0)
    target=up-(up*tang).sum(1)[:,None]*tang
    N=unit(target)
    old=None;result=[]
    for i,(P,T) in enumerate(zip(N,tang)):
        axis=Vector(T);eye=Vector(P)
        if i:
            vec=old.rotation_difference(axis)@vec
            if eye.dot(vec)<0:eye=-eye
            vec=vec.lerp(eye,min(.275,7/n)*min(1,2*eye.length)).normalized()
        else:
            vec=eye.normalized() if eye.length>.05 else axis.orthogonal().normalized()
        old=axis
        result.append(tuple(vec))
    N=unit(np.array(result))
    F=np.cross(tang,N)
    phi=roll*(t-.24)+.168*np.sin(t*5.36+bend)
    A=N*np.cos(phi[:,None])+F*np.sin(phi[:,None]);B=np.cross(tang,A)
    return c,tang,A,B,np.maximum(.003,pts[:,3]),t
def weave(b,label,paths,radius,mat):
    if len(paths)==0:return
    cu=bpy.data.curves.new(label,'CURVE')
    cu.dimensions='3D';cu.resolution_u=1;cu.bevel_depth=radius;cu.bevel_resolution=0;cu.use_fill_caps=True
    cu.twist_mode='MINIMUM';cu.materials.append(b.mat(mat))
    for a in paths:
        pl=cu.splines.new('POLY')
        pl.points.add(len(a)-1)
        co=np.ones((len(a),4),dtype=np.float32);co[:,:3]=a[:,:3]
        pl.points.foreach_set('co',co.ravel())
        pl.points.foreach_set('radius',np.ascontiguousarray(np.maximum(.012,a[:,3]),dtype='f'))
    ob=bpy.data.objects.new(label,cu)
    b.s.group.objects.link(ob);ob.parent=b.s.parent
    return ob
class Comb:
    def __init__(self,b,no,title):
        self.b=b;self.title=title;self.no=no
        self.ar=[];self.lines=[];self.n=0
    def fit(self,a):
        # Smooth the temple in profile and keep the wide crest above the cuffs of the earmuffs.
        mat=np.array(turn(self.b.user['tilt']))
        p=a[...,:3].reshape(-1,3).copy()
        def ramp(a):
            a=np.clip(a,0.,1.);return a*a*(3-2*a)
        if self.no in (4,5,6,7,8,9,35):
            x,y,z=p.T
            w=ramp((abs(x)-34.5)/9.5)*ramp((78-z)/28)*ramp((z+38)/41)*ramp((-y-16)/14)
            d=np.where(x<0,14.67,5.22)
            p[:,1]+=d*w*ramp((z+1)/35.3)
            p[:,0]+=np.sign(x)*w*(5.56*ramp((z-15)/24)-2.16)
        if 24<=self.no<=32:
            p=p@mat.T
            x,y,z=p.T
            z=z+326
            w=ramp((z-397)/84)
            p[:,2]-=4.3*ramp((z-449)/63)
            if self.no in (27,28,31):
                f=ramp((443-z)/73)
                p[:,0]-=f*.832*np.maximum(0.,x-36.)
                p[:,1]+=f*37.2
                p[:,2]+=f*7.51
            if self.no in (24,25,26,32):
                f=ramp((439-z)/55)
                p[:,0]*=1.-.204*f
            if self.no in (29,30):
                p[:,0]*=.837+.107*w
                p[:,1]+=ramp((468-z)/42)*1.7
            p=p@mat
        if self.no in (4,5,6,7,8,18,19,20,34,35,37,41,43,45):
            from wind import under_band
            under_band(self.b,p)
        a[...,:3]=p.reshape(a[...,:3].shape)
    def flush(self):
        for data in [self.ar,self.lines]:
            if not data:continue
            groups={}
            for j,m in enumerate(data):groups.setdefault(m.shape,[]).append(j)
            for jj in groups.values():
                batch=np.array([data[j] for j in jj]);self.fit(batch)
                for j,m in zip(jj,batch):data[j]=m
        if self.ar:
            ob=uvcloud(self.b,self.title+' | locks',self.ar,'hair')
            ob['Guides']=self.n;ob['Sections']=len(self.ar)
            from complexion import colour_locks
            sw=self.b.swatches
            colour_locks(ob,self.ar,self.title,self.no,sw)
        # Trace additional fine fibres along both sides of larger clumps.
        rng=np.random.default_rng(self.no*3701)
        for el in self.ar:
            n,k,_=el.shape
            if k<20:continue
            a=np.arange(n);u=a/(n-1.);base=el.mean(axis=1)
            for i in range(14 if k>25 else 9):
                phi=(rng.random()*k+np.sin(u*4.59+i)*rng.uniform(.24,1.11)+u*rng.uniform(-.71,1.47))%k
                z=phi.astype(int);w=(phi-z)[:,None]
                pos=el[a,z]*(1.-w)+el[a,(z+1)%k]*w
                lift=.977+np.sin(u*pi)**.6*rng.uniform(.061,.182)+.027*np.cos(10.7*u+i)
                strand=base+lift[:,None]*(pos-base)
                self.lines.append(np.c_[strand,rng.uniform(.45,.97)*(np.sin(u*pi)**.46+.05)])
        ob=weave(self.b,self.title+' | filaments',self.lines,.126,'silk')
        if ob:ob['Strands']=len(self.lines)
    def lock(self,data,w,d,normal=None,twist=0.,count=23,part=2,air=1.,mode='loose',prec=1):
        self.n+=1
        rg=np.random.default_rng(self.no*66191+self.n*1373);R=rg.uniform
        if len(data[0])==3:
            styles={'loose':[(0,.13),(.14,.86),(.26,1),(.52,.79),(.73,.51),(.9,.213),(1,.007)],
                    'fall':[(0,.16),(.14,.74),(.36,1),(.635,.846),(.825,.57),(.953,.217),(1,.005)],
                    'lift':[(0,.15),(.22,.93),(.49,1),(.72,.88),(.892,.53),(1,.08)],
                    'tie':[(0,.52),(.12,.875),(.31,1),(.67,.93),(.86,.79),(1,.56)],
                    'thread':[(0,.11),(.086,.86),(.32,.95),(.59,.624),(.86,.233),(1,.014)]}
            p=Track(styles[mode])
            g=[(*q,p(i/(len(data)-1))[0]) for i,q in enumerate(data)]
        else:g=data
        L=np.linalg.norm(np.diff(np.array(g)[:,:3],axis=0),axis=1).sum()
        n=round(max(len(g)*4,23,min(92,L*.336))*prec)
        c,T,A,B,th,t=loft(g,n,normal,twist,R(0,tau))
        a=R(0,tau)
        rx=d*th**.894*(1+.084*np.sin(9.12*t+a))
        ry=w*th*(1+.063*np.sin(6.58*t+a*.8))
        def section(o,N,E,h1,h2,k,seed):
            phi=np.arange(k)*tau/k
            f=np.sin(phi);z=np.cos(phi)
            wave=.074*np.cos(7*phi+seed+.63*t[:,None])+.047*np.sin(11*phi-2.1*seed-.74*t[:,None])+.028*np.cos(17*phi+t[:,None]+seed)
            U=h1[:,None]*((1.+wave)*z-.149*f*f)
            V=h2[:,None]*(f+.022*wave)
            self.ar.append(o[:,None,:]+N[:,None,:]*U[:,:,None]+E[:,None,:]*V[:,:,None])
        section(c,A,B,rx,ry,32 if w>4 else 22 if w>2 else 12,a)
        dc=0 if mode in ('tie','lift') else 1
        for j in range(part):
            ang=(-1)**j*R(.29,1.425)+R(-.76,.76)*t+.26*np.cos(7.27*t+a)
            taper=R(.122,.297)
            pitch=R(.63,1.123)
            end=(t*t*t*(.23+.77*dc)*air)[:,None]
            u=c+A*(np.cos(ang)*rx*pitch)[:,None]+B*(np.sin(ang)*ry*.976)[:,None]
            u+=end*(B*R(-w*.99,w*.99)+A*R(-d*.66,d*.99)+T*R(-.044,.046)*L)
            phi=(t*R(-.63,.83)+R(-.46,.46))[:,None]
            section(u,A*np.cos(phi)+B*np.sin(phi),B*np.cos(phi)-A*np.sin(phi),rx*(taper+.054),ry*taper,12,2*a+j)
        # Fine helices root under the same surface. Different lengths and leaf-shaped falloff.
        if count<1:return
        ns=round(max(19,len(g)*3,min(58,L*.221))*prec)
        u=np.linspace(0,1,ns)[None,:];shape=(count,1)
        scatter=R(0,1,shape)
        crop=R(.0,.191,shape)
        fly=(scatter<.152).astype(float)
        loose=(scatter<.36).astype(float)
        tip=R(-.232,.006,shape)+.053*loose+.062*fly
        r=crop*(1-u)+(1+tip)*u
        s=np.clip(r,0,1)
        raw=s*(n-1);ii=np.minimum(n-2,raw.astype(int))
        def get(values):
            lerp=(raw-ii)[...,None] if values.ndim==2 else (raw-ii)
            return values[ii]+lerp*(values[ii+1]-values[ii])
        e=R(-pi*.5,pi*.5,shape)+R(-.59,.78,shape)*s+R(-.19,.23,shape)*np.sin(s*5.3+R(0,tau,shape))
        phase=R(0,tau,shape)
        lift=air*(R(.024,.177,shape)+.29*loose+.474*fly)*np.sin(np.pi*s)**.79
        bend=air*R(-1,1,shape)*(.136+.67*loose+.825*fly)*np.sin(s*R(3,9,shape)+phase)*np.sin(np.pi*s)
        out=(.2+.8*dc)*air*s**2.23
        dx=get(rx)*(np.cos(e)*(.983+lift)-.154*np.sin(e)**2)+out*R(-d,d,shape)*(.249+.316*loose+.835*fly)
        dy=get(ry)*np.sin(e)*(1.016+lift*.715)+out*R(-w,w,shape)*(.193+.793*loose+1.38*fly)
        P=get(c)+get(A)*(dx+.285*bend)[...,None]+get(B)*(dy+bend)[...,None]
        P+=T[-1]*(min(74.,L)*.685*np.maximum(0,r-1))[...,None]
        radius=(.874-.147*loose+.38*(scatter>.846))*R(.725,1.31,shape)*(.34+.74*np.minimum(1,9*u))*np.maximum(.019,1-u**2.47)
        radius*=.94+.1*np.sin(6.24*u+phase)
        self.lines.extend(np.concatenate((P,radius[...,None]),axis=2))
    def wisp(self,g,r=.31,extras=2,fuzz=1.):
        self.lock(g,r,r*.605,(0,-1,0),.181,extras,0,fuzz,'thread',1.29)
