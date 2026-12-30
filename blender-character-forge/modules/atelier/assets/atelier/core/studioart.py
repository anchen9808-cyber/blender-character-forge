from math import *
from mathutils import Vector,Euler,Matrix
from geometry import Sculpt, Profile, Track, relief_field, patch, finish, smooth, spow, grid_faces, saturate
from form_utils import interpolate,frames,ring_faces
import numpy as np, random, bpy
from studio_utils import pbr

LR=(-1,1)
X=(1,0,0);Y=(0,1,0);Z=(0,0,1)
def mix(a,b,t):return a+(b-a)*t
def ga(t):return exp(-t*t) if abs(t)<6 else 0
def series(a,b,n):return [mix(a,b,j/n) for j in range(n+1)]
def ang(a):return atan2(sin(a),cos(a))
def turn(rot):return Euler(tuple(radians(a) for a in rot)).to_matrix()
def axes(a,xx=0,zz=0):
    return turn((xx,0,a))@turn((0,0,zz))
def orient(ob,R):
    ob.rotation_mode='QUATERNION';ob.rotation_quaternion=R.to_quaternion()
    return ob
def sat(a):return min(1,max(0,a))
def circ(c,rx,ry=None,e=1,normal=Z,count=72,phi=0,orient=None):
    if ry==None:ry=rx
    R=orient if orient!=None else (Vector(normal).to_track_quat('Z','Y').to_matrix() if normal!=Z else Matrix.Identity(3))
    return [tuple(Vector(c)+R@Vector((rx*spow(cos(t+phi),e),ry*spow(sin(t+phi),e),0))) for t in series(0,tau,count)]
def rect(x,z,w,h,r,n=6):
    out=[]
    for j,(a,b) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for t in series(j*pi/2,(j+1)*pi/2,n):
            out.append((x+a*(w/2-r)+r*cos(t),z+b*(h/2-r)+r*sin(t)))
    extra=[]
    for p,q in zip(out,out[1:]+[out[0]]):
        ln=hypot(p[0]-q[0],p[1]-q[1])
        count=max(1,ceil(ln/1.057))
        for j in range(count):extra.append((mix(p[0],q[0],j/count),mix(p[1],q[1],j/count)))
    return extra+[out[0]]
def ringpath(profile,z,lift=0,a=-pi,b=pi,n=96):
    zs=z if callable(z) else lambda _a:z
    return [(x+lift*sin(t),y-lift*cos(t),u) for t in series(a,b,n) for x,y,u in [profile.at(t,zs(t))]]
def grp(k):return '.L' if k>0 else '.R'
def shaped(p,x,z,d=0):return (x,p.front(x,z,strict=False)-d,z)
def slab(b,name,outline,front,mat,shift=0.,depth=1.8,rounding=.35):
    # outline is a convex CCW list, in x,z. Keep surfaces close to the coat.
    if outline[0]==outline[-1]:outline=outline[:-1]
    n=len(outline);cx,cz=np.mean(outline,axis=0)
    v=[(cx,front(cx,cz)-shift,cz)];f=[]
    for j,t in enumerate([.095,.19,.28,.38,.49,.59,.68,.76,.83,.89,.945,.986,1.]):
        for x,z in outline:
            a,c=mix(cx,x,t),mix(cz,z,t)
            v.append((a,front(a,c)-shift+rounding*t**32,c))
        for k in range(n):
            a=1+n*j+k;d=1+n*j+(k+1)%n
            f.append((0,a,d) if j==0 else (a-n,a,d,d-n))
    o=b.s.mesh(name,v,f,b.mat(mat))
    return finish(o,thickness=depth,offset=-1)
class Study:
    def __init__(self,ctx,style):
        self.ctx=ctx;self.d=ctx.design;self.s=Sculpt(ctx)
        self.user=style;self.rev=self.d.get("rev",0);self.idname=style["name"]
        self.rng=random.Random(self.d['seed'])
        self.bottom=ctx.measure['bottom']
        self.chin=style['org'][2]
        # Initial role tags. Both studios render identical meshes.
        base={'porcelain':('body','eae8e5',.59),'skin':('body','e9e7e4',.55),'fold':('fabric','d5d4d4',.68),
            'cloth':('fabric','e6e5e3',.74),'rib':('satin','d9d7d5',.65),'trim':('body','f3f1ed',.53),
            'metal':('satin','d3d1cf',.39),'welt':('satin','c2c1c0',.57),'rubber':('fabric','dbdad7',.49),
            'hair':('hair','d7d5d3',.51),'silk':('hair','dfdedc',.48),
            'brow':('brow','b2afab',.58),'rim':('rim','8b8987',.45),'iris':('iris','a8a6a4',.5),
            'pupil':('pupil','595a5b',.34),'white':('white','fafaf8',.31),'shine':('white','fcfcfc',.21)}
        self.ms={k:pbr('Ivory | '+k,'clay',col,rough=r,role=role) for k,(role,col,r) in base.items()}
        self.s.root.empty_display_size=44
        self.s.root["Character"]=self.idname
        self.set('00   Controls')
        self.head=self.ctrl("Head | tilt",self.user['org'],self.user['tilt'],12)
        bpy.context.view_layer.update()
    def mat(self,m):return self.ms[m] if isinstance(m,str) else m
    def set(self,layer,par=None):self.s.layer(layer,par)
    def ball(self,name,c,r,m='cloth',rot=(0,0,0),n=24):
        if isinstance(r,(int,float)):r=(r,)*3
        return self.s.ellipsoid(name,c,r,self.mat(m),sides=n,angles=rot)
    def pr(self,name,rows,m='cloth',p=.9,n=56,l=45,warp=None,rel=None,detail=2,**kw):
        obj=Profile(rows,exponent=p,warp=warp,relief=rel)
        # resolve boundaries of cuffs and edges with exact sample rows
        zs=sorted(set([float(v) for j in range(len(rows)-1) for v in series(rows[j][0],rows[j+1][0],max(detail,round(l*(rows[j+1][0]-rows[j][0])/(rows[-1][0]-rows[0][0]))))]))
        obj.ob=obj.mesh(self.s,name,self.mat(m),around=n,heights=zs,**kw)
        return obj
    def line(self,name,pts,r,m='trim',st=3,bev=1):
        return self.lines(name,[pts],r,m,st,bev)
    def lines(self,name,paths,r,m='trim',st=3,bev=1):
        if not paths:return
        return self.s.strokes(name,paths,self.mat(m),width=r,steps=st,bevel=bev)
    def tube(self,name,pts,m='trim',axis=X,n=16,steps=4,twist=0,g=0):
        return self.s.sweep(name,pts,self.mat(m),guide=axis,n=n,steps=steps,twist=twist,grooves=g)
    def band(self,name,pts,w,h,m='trim',axis=X,n=16,st=3):
        return self.tube(name,[(*p,w,h) for p in pts],m,axis,n,st)
    def panel(self,name,fn,m='cloth',nu=40,nv=20,**kw):
        return patch(self.s,name,fn,self.mat(m),nu=nu,nv=nv,**kw)
    def box(self,name,c,size,bevel=1,m='trim',rot=(0,0,0),seg=4):
        x,y,z=(k*.5 for k in size)
        pts=[(a*x,b*y,u*z) for u in LR for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        o=self.s.mesh(name,pts,ring_faces(2,4),self.mat(m))
        o.location=c;o.rotation_euler=tuple(map(radians,rot))
        return finish(o,bevel=min(x*.94,y*.94,z*.94,bevel),segments=seg)
    def disc(self,name,c,r,h,m='metal',axis=(0,-1,0),edge=.3,n=32):
        # local Z is the face normal
        e=min(r*.49,h*.45,edge)
        p=self.pr(name,[(-h/2,0,0,r-e,r-e),(-h/2+e,0,0,r,r),(h/2-e,0,0,r,r),(h/2,0,0,r-e,r-e)],m,1,n,5,detail=2)
        p.ob.location=c;orient(p.ob,Vector(axis).to_track_quat('Z','Y').to_matrix())
        return p.ob
    def stitch(self,name,paths,m='trim',r=.205,pitch=2.2):
        rows=[]
        for sample in paths:
            arr=np.array(sample)[:,:3]; ds=np.r_[0,np.cumsum(np.linalg.norm(np.diff(arr,axis=0),axis=1))]
            n=max(1,int(ds[-1]/pitch));step=ds[-1]/n
            for i in range(n):
                rows.append([tuple(np.interp((i+v)*step,ds,arr[:,j]) for j in range(3)) for v in (.14,.81)])
        if rows:return self.lines(name,rows,r,m,1,0)
    def snap(self,name,c,r=3,normal=(0,-1,0),kind=0):
        d=Vector(normal).normalized();c=Vector(c)
        self.disc(name+' base',c,r,r*.44,'metal',d,r*.19)
        if kind==0:
            self.line(name+' bead',circ(c+d*(r*.22),r*.83,normal=tuple(d),count=28),r*.092,'trim',1)
            self.disc(name+' cap',c+d*(r*.27),r*.67,r*.23,'trim',d,r*.08,24)
        if kind==1:
            self.line(name+' lip',circ(c+d*(r*.22),r*.84,normal=tuple(d),count=28),r*.115,'trim',1)
            for a in LR:
                for h in LR:
                    self.ball(name+' notch',c+Vector((a*r*.23,0,h*r*.23))+d*(r*.215),r*.109,'rim',n=10)
            self.lines(name+' cotton',[[c+Vector((a*r*.23,0,h*r*.23))+d*(r*.29) for h in LR] for a in LR],r*.065,'cloth',1)
    def ctrl(self,label,c,rot=(0,0,0),size=6):
        em=self.s.pivot(label,c,rot);em.empty_display_size=size;return em

def profileheights(bands):
    return [a+(z-a)*j/n for a,z,n in bands for j in range(n)]+[bands[-1][1]]
def uvcloud(b,name,arr,mat):
    pts=[];fs=[]
    for row in arr:
        a=np.asarray(row,dtype=float);nr,n=a.shape[:2];k=len(pts)
        pts.extend(a.reshape((-1,3)).tolist())
        fs.extend(tuple(k+j for j in f) for f in ring_faces(nr,n))
    return b.s.mesh(name,pts,fs,b.mat(mat))
def screen(b,guide):
    x0,y0,zz,tilt=b.d['groom_plane']
    R=turn(tilt)
    M=np.asarray(R)
    A=np.linalg.inv(M[[0,2]][:,[0,2]])
    cx,cy,cz=0.,0.,zz
    base_x=x0
    ls=[]
    for px,py,depth,*tail in guide:
        x,z=A@np.array([px-base_x-cx-M[0,1]*depth,y0-py-cz-M[2,1]*depth])
        ls.append((x,depth,z,*tail))
    return ls
