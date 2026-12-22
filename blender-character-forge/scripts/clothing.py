"""Garments driven by measured panels, construction lines and stress folds."""
import math
import bisect
import numpy as np
from mathutils import Vector
from geometry import Profile,Track,smooth,patch,finish,interpolate
from shape_transfer import project_band
from studio_utils import need


def folds(rows,*,lobes=(),base=None):
    """Return a Profile.warp function. Front azimuth is zero. Angles in radians.
    rows: (azimuth,z,angular_span,vertical_width,dz_per_rad,outward[,curvature])
    Each crease has a ridge, narrow trough and a local falloff.
    lobes: (frequency,phase,amplitude,low_z,high_z,angular_twist_per_z).
    """
    fields=[]
    for a,z,w,h,k,d,*c in rows:
        need(min(w,h)>0,"Fold widths")
        fields.append((a,z,w,h,k,d,c[0] if c else 0.))
    def warp(a,x,y,z):
        offset=0.
        for center,elev,spread,h,slope,depth,curvature in fields:
            dx=(a-center+math.pi)%math.tau-math.pi
            if abs(dx)>3.2*spread:continue
            v=(z-elev-slope*dx-curvature*dx*dx)/h
            if abs(v)>5:continue
            ridge=math.exp(-v*v)-.62*math.exp(-1.6*(v+1.37)**2)
            offset+=depth*ridge*math.exp(-(dx/spread)**2)
        for freq,phase,amp,lo,hi,twist in lobes:
            if lo<z<hi:
                u=(z-lo)/(hi-lo)
                offset+=amp*math.sin(math.pi*u)**2*math.sin(freq*a+phase+twist*(z-lo))
        x+=offset*math.sin(a)
        y-=offset*math.cos(a)
        return base(a,x,y,z) if base else (x,y,z)
    return warp


def along(profile,path,*,lift=0.,steps=5):
    """Lay a seam on the SAME deformed garment. Path rows (unwrapped angle,z)."""
    result=[]
    for a,z in interpolate(path,steps):
        need(profile.low-1.e-6<=z<=profile.high+1.e-6,"Seam extends beyond garment")
        x,y,h=profile.at(a,z)
        result.append((x+lift*math.sin(a),y-lift*math.cos(a),h))
    return result


def stitches(s,label,path,material,*,pitch,width,duty=.64,parent=None,closed=False):
    """Arc-length stitch placement. Pitch is start-to-start distance in local space."""
    need(pitch>0 and width>0 and 0<duty<1,"Thread spacing")
    p=np.asarray(path,dtype=float)
    need(p.ndim==2 and p.shape[1]==3 and len(p)>1,"Supply XYZ sewing line")
    if closed and np.linalg.norm(p[-1]-p[0])>1.e-9:
        p=np.vstack((p,p[0]))
    distances=np.r_[0.,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    length=float(distances[-1])
    need(length>width,"Sewing line too short")
    count=max(1,round(length/pitch))
    a=np.arange(count)[:,None]+np.array([.5-duty/2,.5,.5+duty/2])
    samples=a*length/count
    arr=np.stack([np.interp(samples,distances,v) for v in p.T],axis=2)
    strokes=[[(*r[0],.65),(*r[1],1.),(*r[2],.65)] for r in arr]
    return s.strokes(label,strokes,material,width=width,steps=1,bevel=1,parent=parent)


def panel(s,label,front,rows,material,*,lift,thickness,bevel=0.,nu=42,nv=56,
          contour=None,parent=None):
    """Fitted open-front patch with hems. rows = (z,left_x,right_x) in ascending z.
    front(x,z) is the support surface under this panel. contour(u,v,x,z) returns
    a final (x,z,extra_outward) for non-horizontal cuts and rolled corners.
    """
    track=Track(rows)
    z0,z1=track.x[0],track.x[-1]
    def coords(u,v):
        z=z0+(z1-z0)*v
        l,r=track(z)
        need(l<r,"Crossed panel sides")
        x=l+(r-l)*u
        x,z,add=contour(u,v,x,z) if contour else (x,z,0.)
        return x,front(x,z)-lift-add,z
    o=patch(s,label,coords,material,nu=nu,nv=nv,thickness=thickness,bevel=bevel,parent=parent)
    return o,coords


def binding(s,name,uv,route,mat,*,radius,clearance=None,steps=10,parent=None):
    """Polyline through (u,v) guide points with linear interpolation, offset along the normal."""
    need(len(route)>1 and steps>0 and radius>0,"Binding needs at least two UV pairs")
    path=[]
    dist=radius*.46 if clearance is None else clearance
    for j,((a,b),(c,d)) in enumerate(zip(route,route[1:])):
        for i in range(1 if j else 0,steps+1):
            t=i/steps
            u=a+(c-a)*t
            v=b+(d-b)*t
            pos=Vector(uv(u,v))
            du=Vector(uv(min(u+.0001,1),v))-Vector(uv(max(0.,u-.0001),v))
            dv=Vector(uv(u,min(v+.0001,1)))-Vector(uv(u,max(0.,v-.0001)))
            path.append(tuple(pos+du.cross(dv).normalized()*dist))
    return s.strokes(name,[path],mat,width=radius,steps=1,bevel=2,parent=parent),path


def fastener(s,label,center,normal,material,*,radius,depth,thread=None,eyelets=0,parent=None):
    """Local +Z faces outward. Model a turned edge, recessed center, lip and optional thread."""
    need(radius>0 and depth>0 and Vector(normal).length>0,"Fastener size / axis")
    obj=s.pivot(label,center,parent=parent)
    obj.rotation_mode="QUATERNION"
    obj.rotation_quaternion=Vector((0.,0.,1.)).rotation_difference(Vector(normal).normalized())
    def coords(u,v):
        a=math.tau*u
        x,y=(math.cos(a),math.sin(a))
        # Sample a rolled edge along a monotone parameter instead of height.
        r,h=curve(v)
        return x*radius*r,y*radius*r,h*depth
    curve=Track([(0.,.01,0.),(.20,.83,0.),(.33,.986,.21),(.45,1.,.65),
                 (.54,.9,.98),(.61,.76,1.),(.7,.69,.68),(.79,.59,.55),(1.,.012,.54)])
    patch(s,label+".body",coords,material,nu=44,nv=28,wrap=True,parent=obj)
    s.ellipsoid(label+".hub",(0,0,depth*.35),(.56*radius,.56*radius,depth*.21),material,parent=obj,sides=24)
    if thread and eyelets:
        need(eyelets in (2,4),"Use two or four thread anchors")
        ends=[]
        for i in range(eyelets):
            t=i*math.tau/eyelets+(.25*math.pi if eyelets==4 else 0.)
            pos=(.34*radius*math.cos(t),.34*radius*math.sin(t),.56*depth)
            s.ellipsoid(label+".hole",pos,(radius*.116,radius*.116,depth*.09),thread,parent=obj,sides=16)
            ends.append(pos)
        paths=[]
        for a,b in zip(ends[::2],ends[1::2]):
            paths.append([a,((a[0]+b[0])/2,(a[1]+b[1])/2,.81*depth),b])
        s.strokes(label+".sewn",paths,thread,width=radius*.053,steps=4,parent=obj)
    return obj
