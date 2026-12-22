"""Layered editable grooming. The caller specifies the shape, growth map, direction and trim.
Head space uses +X to screen right, -Y forward, +Z up. Surface angles are radians.
"""
import math
import random
import numpy as np
from mathutils import Vector
from form_utils import interpolate,frames,ring_faces
from geometry import smooth
from studio_utils import need


class Scalp:
    """Elliptic backing, optional custom shape. edge(azimuth) = polar angle from top.
    azimuth zero faces forward. t is a fraction from crown (0) toward hairline (1).
    shape(azimuth,t,point,normal) may reshape a cap or follow an asymmetric skull.
    """
    def __init__(self,center,radii,edge,*,shape=None):
        need(min(radii)>0 and callable(edge),"Supply scalp radii and hairline function")
        self.center=Vector(center)
        self.radii=tuple(radii)
        self.edge=edge
        self.shape=shape

    def sample(self,a,t):
        angle=self.edge(a)
        need(.001<angle<math.pi-.001,"Hairline is a polar angle in radians")
        p=angle*t
        unit=math.sin(p)*math.sin(a),-math.sin(p)*math.cos(a),math.cos(p)
        normal=Vector([k/r for k,r in zip(unit,self.radii)]).normalized()
        pt=self.center+Vector([k*r for k,r in zip(unit,self.radii)])
        if self.shape:
            pt,normal=self.shape(a,t,pt,normal)
            normal=Vector(normal).normalized()
        return Vector(pt),normal

    def shell(self,s,label,material,*,inset=0.,around=160,levels=60,parent=None):
        """Inset can be a scalar or function of (azimuth,t). Positive is inward.
        The trim closes toward the inside of the cranium. Check against skin separately.
        """
        verts=[]
        for j in range(levels+1):
            t=1.-.9996*j/levels
            for i in range(around):
                a=math.tau*i/around
                p,n=self.sample(a,t)
                d=inset(a,t) if callable(inset) else inset
                verts.append(tuple(p-d*n))
        # Close the swept opening to a hidden point, avoiding a nonplanar n-gon at the lower rim.
        fs=ring_faces(levels+1,around,False)
        k=len(verts)
        verts.append(tuple(self.center))
        fs.extend((k,(i+1)%around,i) for i in range(around))
        fs.append(tuple(range(levels*around,(levels+1)*around)))
        return s.mesh(label,verts,fs,material,parent=parent)

    def comb(self,groom,*,start,end,count,span,half_width,half_depth,
             sector=(0.,math.tau),drift=0.,lift=0.,variation=.1,sub=1,
             fibers=0,twist=0.,seed=0,flow=None,steps=4,sides=14):
        """Stagger one rank of clumps. start,end bound the ROOTS in scalp t.
        span = length in t, drift = azimuthal deviation in radians. Do not assume
        complete coverage. Flow callback (index, phase, azimuth, t) returns (a,t,offset).
        Use several ranks with changing directions and custom fringe/tip guides.
        """
        need(count>0 and 0<=start<=end<=1 and span>0 and 0<=variation<=.6,"Comb limits")
        rng=random.Random(seed)
        result=[]
        for i in range(count):
            a=sector[0]+(sector[1]-sector[0])*(i+.5+rng.uniform(-.38,.38)*variation*2)/count
            t0=rng.uniform(start,end)
            dist=span*(1+rng.uniform(-variation,variation))
            angular=drift+rng.uniform(-variation,variation)*.56
            breadth=half_width*(1+rng.uniform(-variation,variation))
            depth=half_depth*(1+rng.uniform(-variation,variation))
            path=[]
            for j in range(8):
                f=j/7.
                v=t0+f*dist
                u=a+angular*f
                if flow:
                    u,v,h=flow(i,f,u,v)
                else:h=0.
                p,n=self.sample(u,v)
                delta=lift*math.sin(math.pi*f)+depth*(1.15*smooth(0.,.29,f)-.34)+h
                p+=n*delta
                taper=(.38+.62*math.sin(math.pi*f)**.69)*(1.-smooth(.52,1.,f))
                path.append((*p,breadth*max(.018,taper),depth*max(.019,taper)))
            result.append(groom.lock(path,axis=(math.cos(a),math.sin(a),0.),
                        twist=twist+rng.uniform(-variation,variation)*64,sub=sub,fibers=fibers,
                        seed=seed*100003+i,steps=steps,sides=sides))
        return result


class Groom:
    """Batch tapered, fluted volume locks and loose filaments by material.

    Supply several related materials. Each batch retains its parent and a small count
    of control groups. Project source remains the editable guide representation.
    Instantiate and finish one Groom per layer before changing Sculpt.layer().
    """
    def __init__(self,s,name,materials,*,parent=None,radius=.0001,batch=24,
                 filament_factor=1.,bevel=0):
        need(materials and radius>0 and batch>=1 and filament_factor>=0,"Groom settings")
        self.s=s
        self.parent=parent if parent is not None else s.parent
        self.group=s.group
        self.name=name
        self.materials=tuple(materials)
        self.batch=batch
        self.radius=radius
        self.factor=filament_factor
        self.bevel=bevel
        self.bins={}
        self.objects=[]
        self.counts=dict(primary=0,secondary=0,fibers=0)
        self.done=False

    def _flush(self,index):
        need(self.s.group==self.group,"Finish grooming before changing collection")
        b=self.bins.pop(index,None)
        if not b:return
        verts,faces,paths,locks=b
        mat=self.materials[index]
        stem=self.name+"."+str(len(self.objects))
        if verts:
            obj=self.s.mesh(stem,verts,faces,mat,parent=self.parent)
            obj["volume_locks"]=locks
            self.objects.append(obj)
        if paths:
            obj=self.s.strokes(stem+".silk",paths,mat,parent=self.parent,
                               steps=1,width=self.radius,bevel=self.bevel)
            obj["fine_paths"]=len(paths)
            self.objects.append(obj)

    def _volume(self,centers,wide,deep,width,depth,index,sides,flute,phase):
        b=self.bins.setdefault(index,[[],[],[],0])
        t=np.linspace(0,1,len(width))[:,None]
        a=(math.tau/sides)*np.arange(sides)[None,:]
        relief=1+flute*(.6*np.cos(5*a+1.8*t+phase)+.4*np.sin(8*a-2*t+phase))
        points=centers[:,None,:]+(wide*width[:,None])[:,None,:]*(np.cos(a)*relief)[:,:,None]
        points+=(deep*depth[:,None])[:,None,:]*(np.sin(a)*relief)[:,:,None]
        k=len(b[0])
        b[0].extend(points.reshape((-1,3)).tolist())
        b[1].extend(tuple(v+k for v in f) for f in ring_faces(len(width),sides))
        b[3]+=1
        if b[3]>=self.batch:self._flush(index)

    def lock(self,guide,*,axis,seed,twist=0.,sub=2,fibers=12,
             steps=5,sides=16,flute=.072,looseness=.32,material=None):
        """Guide rows are (x,y,z,half_width,half_depth) in local space. twist in degrees.
        The width axis is transported along the guide. Clustering never randomizes the centerline.
        """
        need(not self.done and len(guide)>=3 and sub>=0 and fibers>=0 and sides>=8 and steps>=1 and
             0<=flute<.5 and min(min(r[-2:]) for r in guide)>0,"Guide radii and quality")
        rng=random.Random(seed)
        row=interpolate(guide,steps)
        c=row[:,:3]
        need(row.shape[1]==5,"Expected x,y,z,width,depth")
        axes=list(frames(c,axis))
        x=np.array([tuple(q[1]) for q in axes])
        y=np.array([tuple(q[2]) for q in axes])
        t=np.linspace(0.,1.,len(c))
        rot=math.radians(twist)*t[:,None]
        u=x*np.cos(rot)+y*np.sin(rot)
        v=y*np.cos(rot)-x*np.sin(rot)
        w,h=np.maximum(1.e-6,row[:,3]),np.maximum(1.e-6,row[:,4])
        idx=rng.randrange(len(self.materials)) if material is None else material
        need(0<=idx<len(self.materials),"Invalid material index")
        self._volume(c,u,v,w,h,idx,sides,flute,rng.uniform(0.,math.tau))
        self.counts["primary"]+=1
        # Children leave the edge of a broad parent in small, irregular fans.
        for j in range(sub):
            side=(-1 if j%2 else 1)
            ang=rng.uniform(-.97,.97)+rng.uniform(-.58,.58)*np.sin(t*math.pi)
            amp=rng.uniform(.64,1.14)
            fork=smooth(.02,.87,rng.random())*looseness*np.max(w)*t**3
            q=c+(side*(amp*w*np.cos(ang)+fork))[:,None]*u+(h*np.sin(ang))[:,None]*v
            size=rng.uniform(.14,.42)
            mi=rng.randrange(len(self.materials)) if rng.random()<.51 else idx
            self._volume(q,u,v,w*size,h*min(.68,size*1.47),mi,max(8,sides-4),flute*.72,j)
            self.counts["secondary"]+=1
        count=int(round(fibers*self.factor))
        sample=np.unique(np.round(np.linspace(0,len(t)-1,min(21,len(t)))).astype(int))
        for j in range(count):
            theta=math.tau*((j+rng.uniform(.05,.95))/count)
            a=theta+rng.uniform(-.57,.57)*t+rng.uniform(-.12,.12)*np.sin(math.tau*t)
            off=(1.+rng.uniform(-.055,.24))
            spread=rng.uniform(.05,1.3)*looseness*np.max(w)*t**2.7
            free=rng.uniform(-.19,.19)*looseness*np.max(w)*np.sin(math.pi*t)
            q=c+((off*w+spread)*np.cos(a)+free)[:,None]*u+((off*h+spread)*np.sin(a))[:,None]*v
            rad=rng.uniform(.49,1.24)*(.70+.30*np.sin(math.pi*t))*(1-t**3.4)
            mi=rng.randrange(len(self.materials)) if rng.random()<.3 else idx
            b=self.bins.setdefault(mi,[[],[],[],0])
            b[2].append([(*q[i],max(.022,rad[i])) for i in sample])
            if len(b[2])>=640:self._flush(mi)
        self.counts["fibers"]+=count
        return [tuple(r) for r in c]

    def finish(self):
        for k in sorted(self.bins):self._flush(k)
        self.done=True
        return dict(self.counts)
