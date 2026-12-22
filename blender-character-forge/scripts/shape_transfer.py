"""Optional primitives for a new character. Use inside build(ctx), before normalization.
Use only measured image data and the current project's own mesh objects.
"""
from math import cos, sin, pi, radians, isfinite
from random import Random
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from form_utils import interpolate, frames, ring_faces
from studio_utils import need


def pair_sections(ctx, view, side_axis, side_top, side_bottom, rows, *,
                  facing_right=True, max_height_error=.025):
    """Aligned front + profile pixels to Sculpt.loft rows, one unit per total height.
    rows: (front_y,left_x,right_x,side_y,near_face_x,back_x), from feet toward head.
    near_face_x is the character's anterior outline, even when facing screen left.
    The view boxes share source pixels, but each has its own scale and center.
    """
    m=ctx.measure
    rect=m["main"]
    profile=m["views"][view]
    H=float(m["bottom"]-m["top"])
    S=float(side_bottom-side_top)
    need(H>0 and S>0 and max_height_error>=0,"Invalid height basis")
    def inside(r,x,y):
        return r[0]<=x<=r[0]+r[2] and r[1]<=y<=r[1]+r[3]
    need(inside(profile,side_axis,side_top) and inside(profile,side_axis,side_bottom),
         "Invalid profile axis or silhouette limits")
    sign=1. if facing_right else -1.
    result=[]
    for i,(fy,x0,x1,sy,face,back) in enumerate(rows):
        need(inside(rect,x0,fy) and inside(rect,x1,fy) and inside(profile,face,sy) and inside(profile,back,sy),
             f"Section {i} leaves a registered view")
        z=(m["bottom"]-fy)/H
        other=(side_bottom-sy)/S
        need(abs(z-other)<=max_height_error,f"Different projected heights at section {i}. Check pose or rescale.")
        x=((x1+x0)*.5-m["axis_x"])/H
        y=(side_axis-(face+back)*.5)*sign/S
        w=(x1-x0)*.5/H
        depth=(face-back)*.5*sign/S
        need(w>0 and depth>0 and (not result or z>result[-1][0]),
             "Sections ascend in Z. Check left/right and the facing direction of the profile.")
        result.append((z,x,y,w,depth))
    need(len(result)>=2,"Need at least two cross-sections")
    return result


def lock_family(sculpt,label,guide,material,*,seed,axis=(1,0,0),twist=0.,sub=2,
                fibers=18,strand_material=None,filament_radius=.00011,steps=6,parent=None):
    """One designed volume lock, asymmetrical secondary ridges and tapered flyaways.
    Guide rows (x,y,z,half_width,half_depth) use local coordinates; root and tip
    must be explicitly placed. Pass a different stable integer seed for each clump.
    Reuse a strand material. fibers=0 builds a volume-only occlusion test.
    """
    need(isinstance(seed,int) and isinstance(sub,int) and sub>=0 and isinstance(fibers,int) and fibers>=0,
         "Use integer group seeds and nonnegative counts")
    need(steps>=2 and isfinite(twist) and filament_radius>0 and len(guide)>=3,"Supply a bent, tapered guide")
    main=sculpt.sweep(label,guide,material,guide=axis,steps=steps,n=22,twist=twist,grooves=.053,parent=parent)
    sample=interpolate(guide,steps)
    basis=[]
    for i,(p,x,y) in enumerate(frames(sample[:,:3],axis)):
        t=i/(len(sample)-1)
        q=radians(twist)*t
        wide=x*cos(q)+y*sin(q)
        deep=y*cos(q)-x*sin(q)
        w,h=np.maximum(.000008,sample[i,3:])
        basis.append((p,wide*w,deep*h,t,min(w,h)))
    secondary=[]
    strands=[]
    for j in range(sub+fibers):
        small=j>=sub
        index=j-sub if small else j
        # Split streams so changing the number of strands never reshapes the bodies.
        rng=Random(f"{seed}/{int(small)}/{index}")
        phase=2*pi*(index+rng.uniform(.06,.91))/(fibers if small else sub)
        drift=rng.uniform(-.45,.45)
        scatter=rng.uniform(1.04,1.27) if small else rng.uniform(.82,.99)
        loose=small and rng.random()<.12
        loosen=rng.uniform(.19,.74) if loose else rng.uniform(.02,.11)
        end_shift=(basis[-1][0]-basis[-2][0]).normalized()*max(k[4] for k in basis)*rng.uniform(-.42,.77)
        path=[]
        for p,x,y,t,r in basis:
            a=phase+t*drift+.089*sin(5.2*t+phase)
            radius=scatter*(.55+.45*min(1.,t*6))+loosen*sin(pi*t)
            v=p+(x*cos(a)+y*sin(a))*radius+end_shift*t**5*(1 if loose else .29)
            if small:
                path.append((*v,max(.024,(.52+.48*sin(pi*t))*(1.-t**4))))
            else:
                scale=max(.000009,(.237+.115*sin(pi*t))*r)
                path.append((*v,scale,scale*.72))
        if small:
            strands.append(path)
        else:
            secondary.append(sculpt.sweep(label+" · split",path,material,guide=axis,n=10,steps=1,
                                          twist=twist,grooves=.035,parent=parent))
    fine=None
    if strands:
        fine=sculpt.strokes(label+" · fibres",strands,strand_material or material,
                            width=filament_radius,steps=1,parent=parent)
    main["secondary_locks"]=sub
    main["fiber_paths"]=fibers
    return main,secondary,fine


def project_band(sculpt,label,over,route,material,*,clearance=.0006,thickness=.003,
                 back=False,across=8,steps=9,parent=None,max_step=None):
    """Build a strap conforming to chosen garment meshes, viewed along +/-Y.
    route = (x,z,half_width) guide rows in the intended parent's coordinates.
    Ray cast each cross-row, not only the centerline. Fails on holes or large
    jumps if max_step is set. Add a separate free sweep for a suspended span.
    Return (band, outer edges) for edge sewing. BVH intersections still need testing.
    """
    need(over and len(route)>=2 and across>=2 and steps>=1 and thickness>0 and clearance>=0,"Invalid band setup")
    parent=parent if parent is not None else sculpt.parent
    bpy.context.view_layer.update()
    inv=parent.matrix_world.inverted()
    dg=bpy.context.evaluated_depsgraph_get()
    verts=[]
    faces=[]
    for mesh_object in over:
        ev=mesh_object.evaluated_get(dg)
        me=ev.to_mesh()
        try:
            need(me is not None and len(me.polygons)>0,"Expected a garment surface")
            mat=inv@ev.matrix_world
            offset=len(verts)
            verts.extend(mat@v.co for v in me.vertices)
            faces.extend(tuple(offset+j for j in f.vertices) for f in me.polygons)
        finally:
            ev.to_mesh_clear()
    bvh=BVHTree.FromPolygons(verts,faces)
    sign=-1 if back else 1
    ray=Vector((0,sign,0))
    start=(max(v.y for v in verts)+thickness+1. if back else min(v.y for v in verts)-thickness-1.)
    guide=interpolate(route,steps)
    need(guide.shape[1]==3 and guide[:,2].min()>0,"Expected (x,z,positive half-width) rows")
    points=[]
    edges=([],[])
    last=None
    for i,(x,z,width) in enumerate(guide):
        dx,dz=guide[min(i+1,len(guide)-1),:2]-guide[max(i-1,0),:2]
        norm=float(np.hypot(dx,dz))
        need(norm>1.e-8,"Coincident or folded-back band guides")
        transverse=Vector((dz,0,-dx))*(sign/norm)
        line=[]
        for j in range(across+1):
            loc=Vector((x,start,z))+transverse*(width*(2*j/across-1))
            hit,normal,face,distance=bvh.ray_cast(loc,ray)
            need(hit is not None,f"Band misses garment at row {i}, column {j}. Divide bridges from contact paths.")
            out=hit-ray*(clearance+thickness)
            if max_step is not None:
                need((not line or (out-line[-1]).length<=max_step) and
                     (not last or (out-last[j]).length<=max_step),f"Band jumps at row {i}, column {j}")
            line.append(out)
        for k,s in enumerate((line[0],line[-1])):
            edges[k].append(tuple(s))
        points.extend(tuple(v) for v in line)
        points.extend(tuple(v+ray*thickness) for v in reversed(line))
        last=line
    band=sculpt.mesh(label,points,ring_faces(len(guide),2*(across+1)),material,parent=parent)
    return band,edges


def self_check(fig,ma):
    """Disposable, synthetic geometric tests for the doctor's empty scene only."""
    from types import SimpleNamespace
    ctx=SimpleNamespace(measure=dict(main=[0,0,100,100],axis_x=50,top=0,bottom=100,
                                views={"profile":[110,0,50,100]}))
    sections=pair_sections(ctx,"profile",135,0,100,[(80,30,70,80,149,124),(40,30,70,40,149,124)])
    need(np.allclose(sections,[(.2,0.,-.015,.2,.125),(.6,0.,-.015,.2,.125)]),"Front/side axis conversion")
    plate=fig.loft("Sample layer",sections,ma,n=64,steps=2)
    for back in (False,True):
        band,edges=project_band(fig,"Test projection",[plate],[(0,.3,.01),(0,.52,.01)],
                                ma,thickness=.003,clearance=.002,across=4,steps=6,back=back,max_step=.05)
        point=band.data.vertices[2].co
        need(abs(point.y-(.115 if back else -.145))<1.e-5,"Wrong strap projection depth")
    lock,split,hair=lock_family(fig,"Test lock",[(0,0,.65,.012,.003),(0,0,.76,.012,.003),(0,0,.88,.012,.003)],
                                ma,seed=3,twist=90.,sub=2,fibers=4,steps=3)
    pts=np.array([tuple(v.co) for v in lock.data.vertices])
    lower,upper=pts[:22],pts[-22:]
    need(np.ptp(lower[:,0])>3*np.ptp(lower[:,1]) and np.ptp(upper[:,1])>3*np.ptp(upper[:,0]),
         "Lock axes did not rotate 90 degrees")
    need(len(split)==2 and len(hair.data.splines)==4,"Incomplete fiber family")
