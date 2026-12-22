"""Shared coordinate fields for editable character surfaces. Front = -Y, up = Z.
All dimensions are in the caller's local space. Angles in surface functions are radians.
"""
import math
import bisect
import numpy as np
from mathutils import Vector
from form_utils import Sculpt,interpolate,frames,ring_faces
from studio_utils import need


def saturate(x):
    return min(1.,max(0.,x))


def smooth(a,b,x):
    """Cubic step. Reversing the two bounds reverses the effect."""
    need(a!=b,"Distinct blend limits required")
    u=saturate((x-a)/(b-a))
    return u*u*(3.-2.*u)


def spow(x,p):
    return math.copysign(abs(x)**p,x)


def bump(x,z,cx,cz,rx,rz):
    return math.exp(-((x-cx)/rx)**2-((z-cz)/rz)**2)


class Track:
    """C1 shape-preserving interpolation of irregularly spaced (t,value,...) samples."""
    def __init__(self,rows):
        pts=np.asarray(rows,float)
        need(pts.ndim==2 and min(pts.shape)>=2 and np.isfinite(pts).all(),"Missing profile values")
        h=np.diff(pts[:,0])
        need((h>0).all(),"Profile heights must be strictly increasing")
        d=np.diff(pts[:,1:],axis=0)/h[:,None]
        m=np.zeros_like(pts[:,1:])
        m[0],m[-1]=d[0],d[-1]
        for j in range(1,len(m)-1):
            a,b=d[j-1],d[j]
            w,v=2*h[j]+h[j-1],h[j]+2*h[j-1]
            ok=a*b>0
            m[j,ok]=(w+v)/(w/a[ok]+v/b[ok])
        self.x=pts[:,0].tolist()
        self.y=pts[:,1:].tolist()
        self.d=m.tolist()

    def __call__(self,t):
        if t<=self.x[0]:return tuple(self.y[0])
        if t>=self.x[-1]:return tuple(self.y[-1])
        i=bisect.bisect_right(self.x,t)-1
        h=self.x[i+1]-self.x[i]
        u=(t-self.x[i])/h
        a=u*u*(3-2*u)
        b=h*u*(1-u)**2
        c=-h*u*u*(1-u)
        return tuple(p+(q-p)*a+v*b+w*c for p,q,v,w in
                     zip(self.y[i],self.y[i+1],self.d[i],self.d[i+1]))


def grid_faces(n,m,*,wrap=False,flip=False):
    """n columns, m rows. With wrap, don't duplicate the terminal column."""
    need(n>=2 and m>=2 and (not wrap or n>=3),"Grid dimensions")
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
           for j in range(m-1) for i in range(n if wrap else n-1)]
    return [q[::-1] for q in faces] if flip else faces


def finish(obj,*,subdivide=0,thickness=0.,offset=-1.,bevel=0.,segments=3,even_offset=False):
    """Keep modifiers editable. Normals must face outwards. Coefficients are local."""
    if subdivide:
        m=obj.modifiers.new("Surface","SUBSURF")
        m.levels=m.render_levels=int(subdivide)
    if thickness:
        m=obj.modifiers.new("Lining","SOLIDIFY")
        m.thickness=thickness
        m.offset=offset
        m.use_even_offset=bool(even_offset)
    if bevel:
        m=obj.modifiers.new("Rounded edge","BEVEL")
        m.width=bevel
        m.segments=segments
        m.limit_method="ANGLE"
        m.harden_normals=True
        m=obj.modifiers.new("Edge normals","WEIGHTED_NORMAL")
        m.keep_sharp=True
    return obj


def patch(s,name,fn,mat,*,nu=48,nv=20,wrap=False,flip=False,parent=None,
          paint=None,**finish_options):
    """fn(u,v) for u,v in [0,1]. Normal follows du cross dv. paint takes xyz."""
    n=nu if wrap else nu+1
    v=[tuple(fn(i/nu,j/nv)) for j in range(nv+1) for i in range(n)]
    f=grid_faces(n,nv+1,wrap=wrap,flip=flip)
    ob=s.mesh(name,v,f,mat,parent=parent,paint=paint)
    return finish(ob,**finish_options)


class Profile:
    """Measured asymmetric stack of cross-sections.

    rows=(z,center_x,center_y,half_width,depth_to_front[,depth_to_back])
    relief(x,z) is positive outwards on the front. exponent=1 gives an ellipse.
    Optional warp(theta,x,y,z) modifies the full perimeter, including the back.
    front(x,z) corresponds to the same surface before the optional free warp.
    """
    def __init__(self,rows,*,exponent=1.,relief=None,warp=None):
        a=[(*r,r[-1]) if len(r)==5 else tuple(r) for r in rows]
        need(all(len(r)==6 and min(r[3:])>0 for r in a) and exponent>0,"Profile radii")
        self.track=Track(a)
        self.low,self.high=self.track.x[0],self.track.x[-1]
        self.relief,self.warp,self.exp=relief,warp,exponent

    def front(self,x,z,*,strict=True):
        cx,cy,w,f,b=self.track(z)
        d=abs((x-cx)/w)
        if strict:
            need(self.low<=z<=self.high and d<=1.000001,"Surface sample outside the measured section")
        u=max(0.,1.-d**(2/self.exp))
        mask=smooth(0.,.38,math.sqrt(u))
        return cy-f*u**(self.exp*.5)-(self.relief(x,z)*mask if self.relief else 0.)

    def at(self,theta,z):
        cx,cy,w,f,b=self.track(z)
        si,co=math.sin(theta),math.cos(theta)
        x=cx+w*spow(si,self.exp)
        y=cy-(f if co>=0 else b)*spow(co,self.exp)
        if co>0 and self.relief:
            y-=smooth(0.,.38,co)*self.relief(x,z)
        return self.warp(theta,x,y,z) if self.warp else (x,y,z)

    def mesh(self,s,name,mat,*,around=160,levels=120,paint=None,
             parent=None,cap=True,heights=None,**finish_options):
        zs=tuple(heights) if heights is not None else tuple(np.linspace(self.low,self.high,levels+1))
        need(self.low<=zs[0]<zs[-1]<=self.high and all(y>x for x,y in zip(zs,zs[1:])),"Vertical samples")
        vertices=[tuple(self.at(math.tau*i/around,float(z))) for z in zs for i in range(around)]
        ob=s.mesh(name,vertices,ring_faces(len(zs),around,cap),mat,paint=paint,parent=parent)
        return finish(ob,**finish_options)


def relief_field(controls):
    """Additive Gaussian landmarks. (x,z,half_span_x,half_span_z,outward[,rotation_deg]).
    Use positive volume at a bridge, tip, lips or cheek and negative volume at a socket or crease.
    """
    zones=[]
    for x,z,w,h,a,*roll in controls:
        need(min(w,h)>0,"Nonpositive landmark width")
        r=math.radians(roll[0] if roll else 0.)
        zones.append((x,z,1/w,1/h,a,math.cos(r),math.sin(r)))
    def f(x,z):
        total=0.
        for u,v,fw,fh,strength,c,d in zones:
            dx,dz=x-u,z-v
            k=((dx*c+dz*d)*fw)**2+((dz*c-dx*d)*fh)**2
            if k<30:total+=strength*math.exp(-k)
        return total
    return f


def local_detail(pivot,xyz,span,az,el,lens=None):
    """Point a closeup at a local landmark before Sculpt.finalize()."""
    import bpy
    bpy.context.view_layer.update()
    target=pivot.matrix_world@Vector(xyz)
    return tuple(target),span,az,el,lens


def attach_curve(s,label,front,xzr,material,*,offset,steps=6,n=12,
                 normal_ratio=.6,parent=None):
    """Follow a curved frontage, varying half-width along x,z. End widths stay positive."""
    a=interpolate(xzr,steps)
    line=[(x,front(x,z)-offset,z,max(w,1.e-6),max(w*normal_ratio,1.e-6)) for x,z,w in a]
    return s.sweep(label,line,material,steps=1,n=n,guide=(0,0,1),parent=parent)
