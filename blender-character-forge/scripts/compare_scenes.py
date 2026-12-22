"""Compare matching characters across two saved studio scenes. Run with Blender -b.

This is an extra diagnostic for rebuilds of the same design, not a replacement
for the strict in-project checks or for viewing real frames. It does not modify
either input. Both assets need the studio conventions and matching part names.
"""
from pathlib import Path
import sys, argparse, hashlib, re
import bpy
import numpy as np

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio_utils as st
from render_job import appearance


def topology(mesh):
    lengths=np.empty(len(mesh.polygons),np.int32)
    loops=np.empty(len(mesh.loops),np.int32)
    mesh.polygons.foreach_get("loop_total",lengths)
    mesh.loops.foreach_get("vertex_index",loops)
    return lengths,loops


def cycles(item,ids):
    """Sort faces but retain directed winding. Allow cyclic index shifts."""
    lengths,loops=item
    def directed(face):
        row=ids[face].tolist()
        p=row.index(min(row))
        return tuple(row[p:]+row[:p])
    return sorted(directed(f) for f in np.split(loops,np.cumsum(lengths)[:-1]))


def align_curve_names(old,meshes,curves):
    """Only pair unique truncated curve labels verified by the entire evaluated surface.
    Do not guess from the label, number, origin, or bounding box alone.
    """
    lost=old["curves"]-curves
    new=curves-old["curves"]
    pairs={}
    possible={}
    for item in new:
        if item in old["meshes"]:
            continue
        matches=[]
        for label in lost:
            if label in meshes:
                continue
            short,long=sorted([label,item],key=lambda n:len(n.encode("utf-8")))
            stem=re.sub(r"\.[0-9]{3,}$","",short)
            if len(long.encode("utf-8"))<=63 or len(stem.encode("utf-8"))<42 or not long.startswith(stem):
                continue
            a=old["meshes"][label]
            b=meshes[item]
            if a[0].shape!=b[0].shape:
                continue
            err,_=check_part(a,b)
            if err is not None and err<=old["record"]["height"]*1.e-6:
                matches.append(label)
        possible[item]=matches
    for item,labels in possible.items():
        if len(labels)==1 and sum(labels[0] in v for v in possible.values())==1:
            pairs[item]=labels[0]
    return dict(sorted(pairs.items()))


def snapshot(file, old=None):
    scene,asset,cams=st.readback(file)
    def packed(o):
        return tuple(x for row in o.matrix_world for x in row)
    cameras={k:(o.data.type,*packed(o),o.data.lens,o.data.ortho_scale,o.data.sensor_width,
                o.data.sensor_fit,o.data.shift_x,o.data.shift_y,o.data.clip_start,o.data.clip_end)
             for k,o in cams.items()}
    lights=sorted((o.data.type,*packed(o),o.data.energy,*o.data.color,getattr(o.data,"size",None))
                  for o in scene.objects if o.type=="LIGHT")
    t=scene.view_settings
    transform=(t.view_transform,t.look,t.exposure,t.gamma)
    meshes={}
    raw={}
    curves=set()
    vertices=triangles=0
    low,high=float("inf"),-float("inf")
    for ob,me,xyz in st.evaluated(asset):
        low=min(low,float(xyz[:,2].min()))
        high=max(high,float(xyz[:,2].max()))
        vertices+=len(xyz)
        triangles+=len(me.loops)-2*len(me.polygons)
        meshes[ob.name]=(xyz.astype(np.float32),topology(me))
        if ob.type=="CURVE":
            curves.add(ob.name)
        if ob.type=="MESH":
            co=np.empty(len(ob.data.vertices)*3,np.float32)
            ob.data.vertices.foreach_get("co",co)
            h=hashlib.sha256()
            for a in (*topology(ob.data),co):
                h.update(a.tobytes())
            raw[ob.name]=h.hexdigest()
    st.need(high>low,"Invalid asset height")
    aliases=align_curve_names(old,meshes,curves) if old else {}
    for item,label in aliases.items():
        meshes[label]=meshes.pop(item)
    return dict(meshes=meshes,raw=raw,curves=curves,matched_labels=aliases,
                materials=appearance(asset,aliases=aliases),lights=lights,
                transform=transform,cameras=cameras,
                record=dict(sha256=st.digest(file),height=high-low,objects=len(meshes),
                            vertices=vertices,triangles=triangles,views=len(cameras)))


def check_part(first,second):
    a,x=first
    b,y=second
    if a.shape!=b.shape or len(x[0])!=len(y[0]) or len(x[1])!=len(y[1]):
        return None,False
    def peak(v,w):
        return float(np.max(np.linalg.norm(v-w,axis=1)))
    # Same raw order is preferable. Do not reorder vertices just to minimize a difference.
    if all(np.array_equal(m,n) for m,n in zip(x,y)):
        return peak(a,b),False
    ids=np.arange(len(a))
    if cycles(x,ids)==cycles(y,ids):
        return peak(a,b),True
    # A thread-dependent modifier can emit vertices in a different order.
    # Only accept the fallback when the mapped directed face sets also agree.
    i=np.lexsort(a.T)
    j=np.lexsort(b.T)
    lookup=np.empty_like(i)
    lookup[j]=i
    if cycles(x,ids)!=cycles(y,lookup):
        return None,False
    return peak(a[i],b[j]),True


def compare(a,b):
    common=a["meshes"].keys() & b["meshes"].keys()
    peak=0.
    changed=[]
    reindexed=[]
    unmatched=[]
    tol=a["record"]["height"]*1.e-6
    for name in sorted(common):
        err,order=check_part(a["meshes"][name],b["meshes"][name])
        if order:
            reindexed.append(name)
        if err is None:
            unmatched.append(name)
            continue
        peak=max(peak,err)
        if err>tol:
            changed.append([name,err])
    missing=sorted(a["meshes"].keys()-common)
    extra=sorted(b["meshes"].keys()-common)
    cams=sorted(k for k,v in a["cameras"].items() if b["cameras"].get(k)!=v)
    complete=bool(common) and not (unmatched or missing or extra)
    data=dict(baseline=a["record"],candidate=b["record"],tolerance_m=tol,
              all_vertices_paired=complete,peak_on_paired_m=peak if len(common)>len(unmatched) else None,
              reindexed=reindexed,matched_shortened_curves=b["matched_labels"],
              unmatched_topology=unmatched,moved=changed,
              missing=missing,extra=extra,
              base_mesh_match=a["raw"]==b["raw"],
              geometry_within_tolerance=complete and not changed,
              materials_match=a["materials"]==b["materials"],
              lights_match=a["lights"]==b["lights"],display_match=a["transform"]==b["transform"],
              changed_or_missing_views=cams,additional_views=sorted(b["cameras"].keys()-a["cameras"].keys()))
    data["check_passed"]=all(data[k] for k in ("base_mesh_match","geometry_within_tolerance",
                                  "materials_match","lights_match","display_match")) and not cams
    return data


def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("baseline","candidate","out"):
        p.add_argument("--"+k,required=True,type=Path)
    p.add_argument("--match-shortened",action="store_true",help="Pair unique shortened curve names only after checking all directed faces and coordinates")
    p.add_argument("--require-match",action="store_true",help="Exit with failure after reporting any mismatch")
    args=p.parse_args(argv)
    st.no_gui()
    old,new=[f.expanduser().resolve(strict=True) for f in (args.baseline,args.candidate)]
    dst=args.out.expanduser().resolve()
    st.need(old!=new and not old.samefile(new),"Choose different files")
    st.need(dst.suffix.lower()==".json" and not dst.exists(),"Choose a new report ending in .json")
    first=snapshot(old)
    data=compare(first,snapshot(new,first if args.match_shortened else None))
    data["blender"]=bpy.app.version_string
    dst.parent.mkdir(exist_ok=True,parents=True)
    st.write_json(dst,data)
    print("COMPARE",data["check_passed"],"matched",data["all_vertices_paired"],
          "peak on paired",data["peak_on_paired_m"],"reindexed",len(data["reindexed"]),"shortened",len(data["matched_shortened_curves"]),flush=True)
    if args.require_match:
        st.need(data["check_passed"],"Rebuild differs. Inspect the JSON report and rendered frames.")


if __name__=="__main__":
    main(sys.argv[sys.argv.index("--")+1:])
