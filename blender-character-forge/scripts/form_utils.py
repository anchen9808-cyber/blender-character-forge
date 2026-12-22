"""Image-specific construction primitives. Import inside a project's build(ctx).
One design unit is the intended overall height before the final normalization.
X right, Y away from viewer, Z up. Positions are relative to the given parent.
These helpers do not assign a hairstyle, outfit, anatomy, age or expression.
"""
import math
from math import sin,cos,pi,sqrt
import bpy
import numpy as np
from mathutils import Vector, Quaternion
import studio_utils as studio

need=studio.need


def interpolate(rows, steps=4):
    """Open Catmull-Rom samples with linear endpoint extensions, any channel count."""
    a=np.asarray(rows,dtype=float)
    need(a.ndim==2 and len(a)>1 and steps>=1 and np.isfinite(a).all(),"Supply finite control rows")
    if steps==1:
        return a
    q=np.concatenate(([2*a[0]-a[1]],a,[2*a[-1]-a[-2]]))
    s=np.arange(steps,dtype=float).reshape(1,steps,1)/steps
    p0,p1,p2,p3=(q[i:i+len(a)-1,None,:] for i in range(4))
    out=.5*(2*p1+(-p0+p2)*s+(2*p0-5*p1+4*p2-p3)*s*s+(-p0+3*p1-3*p2+p3)*s**3)
    return np.vstack((out.reshape(-1,a.shape[1]),a[-1]))


def ring_faces(count,n,cap=True):
    need(count>=2 and n>=3,"Need at least two rings with three vertices each")
    faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
           for i in range(count-1) for j in range(n)]
    if cap:
        faces.extend([tuple(reversed(range(n))),tuple(range((count-1)*n,count*n))])
    return faces


def frames(xyz,guide):
    """Parallel-transport a width direction without flipping on a near-vertical lock."""
    prev=Vector(guide)
    xyz=[Vector(v) for v in xyz]
    old=None
    for i,p in enumerate(xyz):
        tangent=xyz[min(i+1,len(xyz)-1)]-xyz[max(0,i-1)]
        need(tangent.length>1.e-8,"Duplicate or folded-back guide point")
        tangent.normalize()
        if old is not None:
            prev=old.rotation_difference(tangent)@prev
        wide=prev-tangent*prev.dot(tangent)
        if wide.length<.0001:
            wide=tangent.orthogonal()
        wide.normalize()
        yield p,wide,tangent.cross(wide).normalized()
        prev,old=wide,tangent


def check_envelope(s, limits):
    """Reject extreme geometry in design units before scale and camera selection."""
    need(len(limits)==3 and all(len(pair)==2 and all(math.isfinite(t) for t in pair) and
         0<=pair[0]<pair[1] for pair in limits),"Use three finite min/max spans in X,Y,Z order")
    from inspect_asset import geometry, bounds
    objs = studio.visible_geometry(s.asset)
    rows = geometry(objs, bpy.context.evaluated_depsgraph_get())
    lo, hi = bounds(rows.values())
    spans = hi - lo
    bad = [i for i, (a, b) in enumerate(limits)
           if not a <= spans[i] <= b]
    if bad:
        contributors = {k for i in bad for k, d in rows.items()
                        if d["lo"][i] == lo[i] or d["hi"][i] == hi[i]}
        longest = sorted(rows, key=lambda k: rows[k]["longest"], reverse=True)[:5]
        raise ValueError(f"XYZ {spans.tolist()}, extremes {sorted(contributors)}, long edges {longest}")
    return rows


class Sculpt:
    def __init__(self,ctx):
        self.ctx=ctx
        self.asset=studio.make_collection("Character · "+ctx.name,bpy.context.scene.collection)
        self.group=self.asset
        self.root=studio.link_object(self.asset,"ROOT",None)
        self.root.empty_display_size=.08
        self.groups={}
        self.parent=self.root

    def layer(self,label,parent=None):
        if label not in self.groups:
            self.groups[label]=studio.make_collection(label,self.asset)
        self.group=self.groups[label]
        self.parent=parent if parent is not None else self.root
        return self.group

    def pivot(self,name,xyz,angles=(0,0,0),parent=None):
        ob=studio.link_object(self.group,name,None)
        ob.parent=parent if parent is not None else self.parent
        ob.empty_display_type="SPHERE"
        ob.empty_display_size=.012
        ob.location=xyz
        ob.rotation_euler=tuple(math.radians(n) for n in angles)
        return ob

    def material(self,key=None,preset="vinyl",*,clay_role=None,**kwargs):
        """Pick a palette key. Override clay grouping with clay_role= or pbr's role=."""
        if key is None:
            key=kwargs.pop("role",None)
        need(isinstance(key,str) and key,"Supply a palette key")
        if clay_role is not None:
            need("role" not in kwargs,"Choose just one of role and clay_role")
            kwargs["role"]=clay_role
        color=kwargs.pop("color",self.ctx.palette.get(key))
        kwargs.setdefault("scale",self.ctx.height)
        return studio.pbr(key,preset,color,**kwargs)

    def point(self,key):
        """Measured projected (x,z) / height. Use the side view to infer y."""
        return tuple(self.ctx.study["points"][key]["unit_xz"])

    def mesh(self,label,vertices,faces,material,*,parent=None,paint=None):
        data=bpy.data.meshes.new(label)
        data.from_pydata(vertices,[],faces)
        need(not data.validate(verbose=False),"Invalid mesh "+label)
        data.update()
        studio.smooth_mesh(data)
        data.materials.append(material)
        if paint:
            cols=data.color_attributes.new(name="Albedo",type="FLOAT_COLOR",domain="POINT")
            colors=np.asarray([(*studio.linear(paint(*v)),1.) for v in vertices],dtype="f")
            cols.data.foreach_set("color",colors.ravel())
        o=studio.link_object(self.group,label,data)
        o.parent=parent if parent is not None else self.parent
        return o

    def ellipsoid(self,label,center,radii,material,*,sides=48,angles=(0,0,0),parent=None):
        """Deterministic latitude rings. Explicit triangles at the two poles."""
        need(len(radii)==3 and all(math.isfinite(v) and v>0 for v in radii)
             and isinstance(sides,int) and sides>=8,"Invalid ellipsoid")
        n,m=sides,max(6,sides//2)
        rx,ry,rz=radii
        verts=[(0.,0.,-rz)]
        bearing=[(math.cos(math.tau*i/n),math.sin(math.tau*i/n)) for i in range(n)]
        for k in range(1,m):
            angle=math.pi*(k/m-.5)
            r,z=math.cos(angle),rz*math.sin(angle)
            verts.extend((rx*r*x,ry*r*y,z) for x,y in bearing)
        north=len(verts)
        verts.append((0.,0.,rz))
        faces=[(0,1+(i+1)%n,1+i) for i in range(n)]
        for j in range(m-2):
            a=1+j*n
            for i in range(n):
                left,right=a+i,a+(i+1)%n
                faces.append((left,right,right+n,left+n))
        faces.extend((north-n+i,north-n+(i+1)%n,north) for i in range(n))
        ob=self.mesh(label,verts,faces,material,parent=parent)
        ob.location=center
        ob.rotation_euler=tuple(math.radians(n) for n in angles)
        return ob

    def loft(self,label,rows,material,*,n=64,steps=5,warp=None,paint=None,exponent=1.,cap=True,parent=None):
        """Horizontal profiles (z, x_center, y_center, x_radius, y_radius), ascending.
        warp(angle,x,y,z) returns xyz, useful for sockets, cheeks and compression folds.
        Pass a material with attribute="Albedo" when using paint(x,y,z).
        """
        a=interpolate(rows,steps)
        need(a.shape[1]==5 and np.all(np.diff(a[:,0])>0) and np.all(a[:,3:]>0),
             "Invalid or inverted ring profile: "+label+". Equalize spacing or set steps=1.")
        def signed(t):
            return math.copysign(abs(t)**exponent,t)
        verts=[]
        for z,x,y,rx,ry in a:
            for j in range(n):
                angle=j*2*pi/n
                a1=x+rx*signed(cos(angle))
                a2=y+ry*signed(sin(angle))
                verts.append(warp(angle,a1,a2,z) if warp else (a1,a2,z))
        return self.mesh(label,verts,ring_faces(len(a),n,cap),material,paint=paint,parent=parent)

    def sweep(self,label,rows,material,*,guide=(1,0,0),steps=5,n=12,twist=0.,grooves=0.,parent=None,cap=True):
        """Profile rows (x,y,z,half_width,half_depth). Twist in degrees end to end.
        Reuse for a tapered lock, brow, sleeve, toe piping or flat strap. A cut
        hair tip uses a small positive radius. Keep adjacent rings separated.
        """
        a=interpolate(rows,steps)
        need(a.shape[1]==5 and min(np.asarray(rows)[:,3:].min(),1.)>0,"Non-positive sweep radius")
        verts=[]
        for i,(c,x,y) in enumerate(frames(a[:,:3],guide)):
            rx,ry=np.maximum(.000008,a[i,3:])
            t=i/(len(a)-1)
            # Rotate the ellipse axes, not just the sampling phase.
            angle=math.radians(twist)*t
            wide,deep=x*cos(angle)+y*sin(angle),y*cos(angle)-x*sin(angle)
            for j in range(n):
                f=2*pi*j/n
                factor=1.+grooves*(.63*cos(5*f+t*2)+.37*cos(9*f-t))
                verts.append(tuple(c+(wide*(rx*cos(f))+deep*(ry*sin(f)))*factor))
        return self.mesh(label,verts,ring_faces(len(a),n,cap),material,parent=parent)

    def strokes(self,label,paths,material,*,width=.00024,steps=4,bevel=1,parent=None):
        """Batch fine lines in one data block. Per-point radius multiplier is optional."""
        data=bpy.data.curves.new(label,"CURVE")
        data.dimensions="3D"
        data.resolution_u=1
        data.bevel_depth=width
        data.bevel_resolution=bevel
        data.use_fill_caps=True
        data.materials.append(material)
        for path in paths:
            points=interpolate(path,steps)
            s=data.splines.new("POLY")
            s.points.add(len(points)-1)
            for point,v in zip(s.points,points):
                point.co=(*v[:3],1)
                point.radius=max(.012,v[3]) if len(v)==4 else 1.
        need(len(data.splines),"No curves in "+label)
        ob=studio.link_object(self.group,label,data)
        ob.parent=parent if parent is not None else self.parent
        return ob

    def finalize(self,details,*,notes,span=None,detailed=True):
        """Details use pre-normalization coordinates relative to the asset, not HEAD.
        Each row is (target_xyz, vertical_span, azimuth, elevation[, focal_mm]).
        """
        limits=getattr(self.ctx,"design",{}).get("limits")
        if limits is not None:
            check_envelope(self,limits)
        scale=studio.normalize(self.asset,self.root,self.ctx.height)
        result=dict(asset=self.asset,root=self.root,notes=notes,details={},detailed=detailed)
        for key,(target,width,az,el,*lens) in details.items():
            target=self.root.matrix_world@Vector(target)
            result["details"][key]=dict(target=list(target),span=width*scale,az=az,el=el,lens=lens[0] if lens else None)
        if span is not None:
            result.update(rig=dict(base=[0,0,0],height=self.ctx.height,span=self.ctx.height*span))
        return result

    def aperture(self,label,center,half_width,top,bottom,surface,materials,iris,*,steps=76,rim=.0018):
        """An actual eyelid aperture and clipped iris. All heights in design units.
        center=(x,z). top(t), bottom(t) are offsets from center for t in [-1,1].
        surface(x,z) is the sculpted corneal Y, evaluated inside the opening.
        materials uses sclera/iris/pupil/upper/lower/glint. iris=(dx,dz,radius,pupil_fraction).
        Use the same surface to build the adjoining skin. Do not leave a full
        unoccluded sphere protruding from the face. Only the visible patch is made.
        """
        cx,cz=center
        dx,dz,radius,fraction=iris
        need(half_width>0 and 0<fraction<1 and radius>0 and rim>0,"Invalid aperture")
        def limits(x):
            t=max(-1.,min(1.,(x-cx)/half_width))
            return cz+bottom(t),cz+top(t)
        def point(x,z,depth=0):
            return (x,surface(x,z)-depth,z)
        def patch(kind,r=None,depth=0.):
            x0,x1=cx-half_width,cx+half_width
            if r:
                x0=max(x0,cx+dx-r)
                x1=min(x1,cx+dx+r)
            vertices=[]
            faces=[]
            last=None
            count=24
            for j in range(steps+1):
                s=.5-.5*cos((j+.03)/(steps+.06)*pi)
                x=x0+(x1-x0)*s
                lo,hi=limits(x)
                if r:
                    half=sqrt(max(0,r*r-(x-cx-dx)**2))
                    lo=max(lo,cz+dz-half)
                    hi=min(hi,cz+dz+half)
                if hi-lo<1.e-8:
                    last=None
                    continue
                start=len(vertices)
                for k in range(count+1):
                    vertices.append(point(x,lo+(hi-lo)*k/count,depth))
                if last is not None:
                    faces.extend([(last+k,start+k,start+k+1,last+k+1) for k in range(count)])
                last=start
            if faces:
                return self.mesh(label+" · "+kind,vertices,faces,materials[kind])
            return None
        objects={"sclera":patch("sclera"),"iris":patch("iris",radius,.18*rim),
                 "pupil":patch("pupil",radius*fraction,.34*rim)}
        need(all(objects.values()),"Aperture hides one of the requested patches")
        glint_x=cx+dx-.24*radius
        glint_z=cz+dz+.35*radius
        lo,hi=limits(glint_x)
        if "glint" in materials and lo+.12*radius<glint_z<hi-.12*radius:
            objects["glint"]=self.ellipsoid(label+" · gleam",point(glint_x,glint_z,.42*rim),
                                            (radius*.091,rim*.35,radius*.091),materials["glint"],sides=18)
        for key,fn,mult in (("upper",top,1),("lower",bottom,.55)):
            spine=[]
            for a in np.linspace(.035,pi-.035,32):
                t=-cos(a)
                x=cx+half_width*t
                z=cz+fn(t)
                w=mult*rim*(.2+.85*sin(a)**.46)
                spine.append((*point(x,z,.5*rim),w,w*.91))
            objects[key]=self.sweep(label+" · "+key,spine,materials[key],guide=(0,0,1),steps=2,n=12)
        return objects
