"""Test a rigid showcase character after reopening. Run with Blender in background mode.

Translate the asset's root, then rotate one optional pivot. Evaluate every vertex,
including beveled curves, and compare motion with the controller's actual world
transform. Match expected moving and stationary parts independently by group.
Undo each temporary motion in memory. The input scene is never written.
"""
from pathlib import Path
import argparse
import fnmatch
import math
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Vector
import studio_utils as st
need=st.need


def match(objects, expressions):
    picked=set()
    for expr in expressions:
        prefix,sep,pattern=expr.partition(":")
        if not sep:
            prefix,pattern="obj",expr
        need(prefix in ("obj","col") and pattern,"Use col:<glob> or obj:<glob>")
        def applies(o):
            names=[o.name] if prefix=="obj" else [c.name for c in o.users_collection]
            return any(fnmatch.fnmatchcase(name,pattern) for name in names)
        found={o.name for o in objects if applies(o)}
        need(found,"No geometry for "+expr)
        picked.update(found)
    return picked


def motion(asset,control,points,height,expected,rotate=False):
    """Validate world movement on evaluated geometry, independently of parenting."""
    old=control.matrix_world.copy()
    location=control.location.copy()
    rotation=control.rotation_euler.copy()
    peak=0.
    tolerance=1.e-5*height
    count=0
    try:
        if rotate:
            need(control.rotation_mode not in ("QUATERNION","AXIS_ANGLE"),
                 "Use an XYZ or other Euler pivot for this rigid rotation check")
            control.rotation_euler.z+=math.radians(5.)
        else:
            control.location+=Vector((.011*height,-.013*height,.009*height))
        bpy.context.view_layer.update()
        step=np.asarray(control.matrix_world@old.inverted(),dtype=np.float64)
        need(np.max(np.abs(step-np.eye(4)))>1.e-7,"Controller did not move")
        for ob,mesh,coords in st.evaluated(asset):
            original=points[ob.name]
            need(coords.shape==original.shape,"Mesh changed on moving "+ob.name)
            follow=ob.name in expected
            if follow:
                target=original@step[:3,:3].T+step[:3,3]
            else:
                target=original
            delta=float(np.linalg.norm(coords-target,axis=1).max())
            need(math.isfinite(delta) and delta<=tolerance,
                 f"{control.name} deviation {delta:g} m at {ob.name} (expected moving={follow})")
            peak=max(peak,delta)
            count+=1
        need(count==len(points),"Lost a part on pivot motion")
    finally:
        control.location=location
        if rotate:
            control.rotation_euler=rotation
        bpy.context.view_layer.update()
    return dict(control=control.name,action="local rotation 5 degrees" if rotate else "translation",
                moving=len(expected),stationary=len(points)-len(expected),max_error_m=peak,
                tolerance_m=tolerance)


def probe(path,pivot,moving,fixed):
    before=st.digest(path)
    scene,asset,cams=st.readback(path)
    roots=[o for o in asset.all_objects if o.get("root_asset")==asset.name]
    need(len(roots)==1,"Indicate exactly one root using the builder contract")
    pts={}
    inv=st.inventory(asset,pts)
    objects=st.visible_geometry(asset)
    total=set(pts)
    results=[motion(asset,roots[0],pts,inv["height"],total)]
    if pivot:
        choices=[o for o in asset.all_objects if o.type=="EMPTY" and fnmatch.fnmatchcase(o.name,pivot)]
        need(len(choices)==1 and choices[0]!=roots[0],"Choose a single non-root pivot by name or glob")
        control=choices[0]
        target={o.name for o in control.children_recursive}&total
        need(target,"Select a pivot with rigid child geometry")
        actual=match(objects,moving)
        stationary=match(objects,fixed)
        need(not actual & stationary,"Ambiguous moving and stationary groups")
        need(actual<=target,"Orphaned moving parts "+str(sorted(actual-target)[:6]))
        need(not stationary & target,"Stationary parts follow pivot "+str(sorted(stationary & target)[:6]))
        results.append(motion(asset,control,pts,inv["height"],target,True))
    else:
        need(not moving and not fixed,"--follow and --stay require --pivot")
    restored={}
    after=st.inventory(asset,restored)
    deviation=st.verify_shape(inv,after,pts,restored)
    need(st.digest(path)==before,"File changed during test")
    summary=dict(scene=path.name,sha256=before,controls=results,
                  max_restore_error_m=deviation,geometry=inv["geometry"],triangles=inv["triangles"],
                  vertices=inv["vertices"],objects=inv["objects"],cameras=len(cams),
                  files_packed_or_generated=True)
    print("RIGID",path.name,inv["objects"],"restore",deviation,"checks",len(results),flush=True)
    return summary,inv,pts


def main(argv):
    st.no_gui()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--other",type=Path,help="Optional matching second material variant")
    p.add_argument("--pivot",help="Optional empty name or wildcard")
    p.add_argument("--follow",action="append",default=[],help="Repeat for every required moving group")
    p.add_argument("--stay",action="append",default=[],help="Repeat for required stationary groups")
    p.add_argument("--out",required=True,type=Path,help="Unused JSON report path")
    args=p.parse_args(argv)
    need(not args.out.exists() and args.out.suffix.lower()==".json","Supply a fresh JSON path")
    mainfile=args.input.resolve(strict=True)
    brief,inv,points=probe(mainfile,args.pivot,args.follow,args.stay)
    output=dict(blender=bpy.app.version_string,scenes=[brief],follow=args.follow,stay=args.stay)
    if args.other:
        other=args.other.resolve(strict=True)
        need(other!=mainfile,"Select distinct files")
        second,alt,verts=probe(other,args.pivot,args.follow,args.stay)
        output["scenes"].append(second)
        output["paired_error_m"]=st.verify_shape(inv,alt,points,verts)
        print("PAIRED",output["paired_error_m"])
    st.write_json(args.out,output)


if __name__=="__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
