"""Parametric facial details that all use the same frontage y=front(x,z).
Supply measurements and color choices from the current design. All offsets are local.
"""
import math
import random
import bisect
import numpy as np
from geometry import patch,attach_curve,saturate,smooth,interpolate
from materials import mix
from studio_utils import need,linear

def eye(s,label,front,mats,*,center,half_width,upper,lower,iris,pupil_ratio,
        bulge,lip,slope=0.,iris_color=None,lids=(1.,1.),crease=True,
        glints=(),lashes=(),steps=96,parent=None):
    """Local x goes to screen right. iris=(x_offset,z_offset,radius) relative to center.
    upper/lower are positive peak heights, or functions of u in [-1,1] returning
    distances from the tilted baseline. slope = right corner z offset in local units.
    mats: white, iris, pupil, rim, skin, optional lower, glint, crease. When
    iris_color is supplied use an iris material with attribute='Albedo'.
    glints: (dx,dz,radius) relative to the visible iris center, local units.
    lashes: (u,dx,dz,length_towards_camera) measured at the upper margin.
    """
    w=half_width
    cx,cz=center
    dx,dz,radius=iris
    ix,iz=cx+dx,cz+dz
    need(min(w,radius,lip,bulge)>0 and 0<pupil_ratio<1 and min(lids)>0 and steps>=24,
         "Eye width, radius, bulge, rim width and sampling")
    def boundary(u):
        u=max(-1.,min(1.,u))
        arc=math.sqrt(max(.0,1-u*u))
        up=upper(u) if callable(upper) else upper*arc
        down=lower(u) if callable(lower) else lower*arc
        need(up+down>=-1.e-9,"Inverted eye opening")
        return cz+slope*u-down,cz+slope*u+up
    def depth(x,z):
        u=(x-cx)/w
        low,high=boundary(u)
        q=((z-low)/max(high-low,1.e-9)-.5)*2
        return front(x,z)-.60*lip-bulge*max(0.,1-u*u)*(.66+.34*max(0.,1-q*q))
    def samples(i):
        # Resolve the two corners without duplicated zero-area faces.
        return -.99998*math.cos(math.pi*i)
    def white(a,b):
        u=samples(a)
        low,high=boundary(u)
        x=cx+u*w
        z=low+b*(high-low)
        return (x,depth(x,z),z)
    objs=[patch(s,label+".white",white,mats["white"],nu=steps,nv=max(24,steps//2),parent=parent)]
    # Use actual single-precision sclera vertices. Clip to the sampled polygon,
    # not just to the mathematical curve, especially near steep canthi.
    data=objs[0].data
    lx=[v.co.x for v in data.vertices[:steps+1]]
    lz=[v.co.z for v in data.vertices[:steps+1]]
    hz=[v.co.z for v in data.vertices[-steps-1:]]
    def polygon_limits(x):
        j=max(0,min(steps-1,bisect.bisect_right(lx,x)-1))
        f=saturate((x-lx[j])/(lx[j+1]-lx[j]))
        a,b=boundary((x-cx)/w)
        return max(a,lz[j]+(lz[j+1]-lz[j])*f),min(b,hz[j]+(hz[j+1]-hz[j])*f)
    def disk(suffix,material,ox,oz,r,offset,paint=None,res=None,required=False):
        # Intersect every vertical column with the aperture and the circle.
        start=max(ox-r,lx[0])
        end=min(ox+r,lx[-1])
        if end<=start:
            need(not required,"Iris outside opening")
            return
        count=res or steps
        rows=max(12,count//2)
        blocks=[]
        block=[]
        xs={float(np.float32((start+end)/2-(end-start)*.499999*math.cos(i*math.pi/count))) for i in range(count+1)}
        xs.update(x for x in lx if start<x<end)
        for x in sorted(xs):
            h=math.sqrt(max(0.,r*r-(x-ox)**2))
            a,b=polygon_limits(x)
            low,high=max(a,oz-h),min(b,oz+h)
            if high-low<=r*.00001:
                if len(block)>1:blocks.append(block)
                block=[]
                continue
            block.append((x,low,high))
        if len(block)>1:blocks.append(block)
        need(blocks or not required,"No visible iris. Check eye position or model a closed lid.")
        for pts in blocks:
            def sample(u,t):
                x,l,h=pts[round(u*(len(pts)-1))]
                z=l+(h-l)*t
                return (x,depth(x,z)-offset,z)
            objs.append(patch(s,label+"."+suffix,sample,material,nu=len(pts)-1,nv=rows,
                              paint=paint,parent=parent))
    col=linear(iris_color) if iris_color is not None else None
    def shade(x,y,z):
        u,v=(x-ix)/radius,(z-iz)/radius
        a=math.atan2(v,u)
        r=math.hypot(u,v)
        streak=.112*math.cos(87*a+3*r)+.066*math.sin(143*a-1.9*r)+.088*math.sin(37*a+.8)
        light=(1.12-.44*v+streak)*(1.-.78*smooth(.82,.995,r))
        light*=.61+.39*smooth(pupil_ratio,pupil_ratio+.1,r)
        return tuple(min(1.,k*max(.08,light)) for k in col)
    disk("iris",mats["iris"],ix,iz,radius,.081*lip,shade if col else None,required=True)
    disk("pupil",mats["pupil"],ix,iz,pupil_ratio*radius,.155*lip)
    for j,(gx,gz,r) in enumerate(glints):
        disk("light"+str(j),mats["glint"],ix+gx,iz+gz,r,(.245+.066*j)*lip,res=36)
    def edge(u,top):
        z=boundary(u)[int(top)]
        x=cx+w*u
        return x,depth(x,z),z
    for top in (False,True):
        side=1 if top else -1
        name=label+(".upper" if top else ".lower")
        def lid(a,t):
            u=samples(a)
            x,y,z=edge(u,top)
            envelope=math.sqrt(max(.0,1-u*u))
            width=lip*lids[0 if top else 1]
            # Radial fan at each corner and a rounded transition into the cheek.
            sx=x+u*width*.85*t
            sz=z+side*t*width*(.3+3.9*envelope)
            sink=front(sx,sz)+.36*lip
            lift=lip*(.26+.87*envelope)*math.sin(math.pi*t)*(1-.58*t)
            sy=(y-.24*lip)+(sink-y+.24*lip)*smooth(.0,1.,t)-lift
            return sx,sy,sz
        tissue=mats["skin"] if top else mats.get("lower",mats["skin"])
        objs.append(patch(s,name,lid,tissue,nu=steps,nv=22,flip=not top,parent=parent))
        rows=[]
        fold=[]
        for i in range(steps+1):
            a=i/steps
            u=samples(a)
            x,y,z=edge(u,top)
            breadth=(.09+math.sqrt(max(0.,1.-u*u)))*lip*(.61 if top else .25)
            rows.append((x,y-.25*lip,z,breadth,breadth*.78))
            if top and .13<a<.87:
                x1,y1,z1=lid(a,.77)
                fold.append((x1,y1-.018*lip,z1,.04+math.sin(math.pi*(a-.13)/.74)))
        objs.append(s.sweep(name+".margin",rows,mats["rim"] if top else mats.get("edge",tissue),
                            guide=(0,0,1),n=12,steps=1,parent=parent))
        if top and crease and "crease" in mats and len(fold)>1:
            objs.append(s.strokes(name+".fold",[fold],mats["crease"],width=.117*lip,steps=1,parent=parent))
    paths=[]
    for u,px,pz,out in lashes:
        x,y,z=edge(u,True)
        paths.append([(x,y-.23*lip,z,1.),(x+.48*px,y-out*.7,z+.34*pz,.8),
                      (x+px,y-out,z+pz,.03)])
    if paths:objs.append(s.strokes(label+".lashes",paths,mats["rim"],width=.37*lip,steps=5,parent=parent))
    return dict(objects=objs,boundary=boundary,surface=depth,iris_center=(ix,depth(ix,iz),iz))


def brow(s,name,front,rows,material,*,lift,seed=0,fibers=0,parent=None):
    """rows (x,z,half_width), ordered along the arch. Positive lift toward camera."""
    body=attach_curve(s,name,front,rows,material,offset=lift,normal_ratio=.46,parent=parent)
    if fibers:
        rng=random.Random(seed)
        a=interpolate(rows,10)
        paths=[]
        for _ in range(fibers):
            start=rng.randrange(len(a)-4)
            n=rng.randint(3,min(10,len(a)-start))
            offset=rng.uniform(-.93,.45)
            p=[]
            for i in range(n):
                x,z,w=a[start+i]
                f=i/(n-1)
                zz=z+w*(offset+.73*f)
                p.append((x,front(x,zz)-lift-.39*w,zz,(1-f)**.62))
            paths.append(p)
        s.strokes(name+".hair",paths,material,width=max(r[2] for r in rows)*.076,
                  bevel=0,steps=2,parent=parent)
    return body


def lips(s,name,front,rows,seam,upper,lower,*,volume,parent=None):
    """Measured (x,z,half_seam,upper_height,lower_height) along the closed lip line.
    Use a separate mouth cavity mesh for an open expression.
    """
    a=interpolate(rows,14)
    need(all(b[0]>p[0] for p,b in zip(a,a[1:])) and volume>0,"Order lip controls left to right")
    obs=[]
    for top in (False,True):
        def uv(u,v):
            x,z,w,t,b=a[round(u*(len(a)-1))]
            taper=(math.sin(math.pi*u)**.65)
            z+=(max(t,1.e-6) if top else -max(b,1.e-6))*v
            offset=volume*((.29+math.sin(v*math.pi)*(.62 if top else 1.))*(1-v**3)*taper-.10*v**4)
            return x,front(x,z)-offset,z
        obs.append(patch(s,name+(".top" if top else ".bottom"),uv,upper if top else lower,
                         nu=len(a)-1,nv=18,flip=not top,parent=parent))
    path=[]
    for i,(x,z,w,t,b) in enumerate(a):
        w=max(.000001,w)
        y=front(x,z)-volume*.33*math.sin(math.pi*i/(len(a)-1))**.65
        path.append((x,y,z,w,.71*w))
    obs.append(s.sweep(name+".line",path,seam,n=12,guide=(0,0,1),steps=1,parent=parent))
    return obs


def marks(s,label,front,discs,material,*,lift,sides=10,parent=None):
    """Individually sized conforming discs, e.g. freckles or face markings. One mesh."""
    verts=[]
    faces=[]
    for x,z,rx,rz in discs:
        need(min(rx,rz,lift)>0,"Positive radii and clearance")
        j=len(verts)
        verts.append((x,front(x,z)-lift,z))
        for i in range(sides):
            t=math.tau*i/sides
            a=x+rx*math.cos(t)
            b=z+rz*math.sin(t)
            verts.append((a,front(a,b)-lift,b))
            faces.append((j,j+1+i,j+1+(i+1)%sides))
    return s.mesh(label,verts,faces,material,parent=parent)
