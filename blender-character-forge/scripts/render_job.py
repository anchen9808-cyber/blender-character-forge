"""Internal Blender worker. Only run a builder you authored or trust. Image contents are data."""
from pathlib import Path
from types import SimpleNamespace
import sys, json, math, hashlib, argparse, importlib.util, os
import bpy
import numpy as np

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio_utils as st
import project_io as io
need=io.need


def rgb8(values):
    # Treat the sample bytes as encoded swatches. Never apply the display
    # transform twice. The material library performs the later linearization.
    return np.rint(np.clip(values,0,1)*255).astype(np.uint8)


def hex_color(vec):
    return "#"+"".join("%02x"%int(v) for v in np.rint(vec))


def sample_colors(patch):
    # Deterministic area estimates. Colors describe the crop, not final albedo.
    step=max(1,int(np.sqrt(patch.shape[0]*patch.shape[1]/95000)))
    cells=patch[::step,::step,:].reshape(-1,4)
    cells=cells[cells[:,3]>.5]
    if not len(cells):
        return dict(swatches=[],median=None,opaque=0)
    pixels=rgb8(cells[:,:3]).astype(np.float32)
    median=hex_color(np.median(pixels,axis=0))
    narrow=pixels[~((np.min(pixels,axis=1)>242)&(np.ptp(pixels,axis=1)<11))]
    if len(narrow)>.03*len(pixels):
        pixels=narrow
    values,freq=np.unique((pixels//12).astype(np.int16),axis=0,return_counts=True)
    bins=np.minimum(255,values.astype(np.float32)*12+5.5)
    centers=[bins[freq.argmax()]]
    for _ in range(min(8,len(values))-1):
        dist=np.min(np.sum((bins[:,None,:]-np.asarray(centers)[None,:,:])**2,axis=2),axis=1)
        idx=(dist*np.sqrt(freq)).argmax()
        if dist[idx]<16**2:
            break
        centers.append(bins[idx])
    for _ in range(9):
        idx=np.sum((pixels[:,None,:]-np.asarray(centers)[None,:,:])**2,axis=2).argmin(axis=1)
        for i in range(len(centers)):
            if np.any(idx==i):
                centers[i]=pixels[idx==i].mean(axis=0)
    swatches=[dict(srgb=hex_color(c),weight=round(float(np.mean(idx==i)),4))
              for i,c in enumerate(centers) if np.any(idx==i)]
    return dict(swatches=sorted(swatches,key=lambda x:-x["weight"]),median=median,opaque=len(cells))


def study(j,out):
    need(j.picture.suffix.lower() in {".jpg",".jpeg",".png",".webp"},"Convert the reference to PNG, JPEG or WebP")
    image=bpy.data.images.load(str(j.picture),check_existing=False)
    try:
        w,h=map(int,image.size)
        source_space=image.colorspace_settings.name
        try:
            image.colorspace_settings.name="Non-Color"
        except (TypeError,RuntimeError) as e:
            raise ValueError("Use the standard Blender color configuration and an sRGB reference") from e
        # A byte-backed reference is read as encoded, straight RGB. Force raw
        # channel handling for 16-bit input to prevent hidden transforms as well.
        image.alpha_mode="CHANNEL_PACKED"
        need(w*h>0,"Undecodable picture")
        buf=np.empty((h,w,4),dtype=np.float32)
        image.pixels.foreach_get(buf.ravel())
        # Blender starts at the bottom-left; the annotation interface starts at top-left.
        buf=buf[::-1]
        m=j.data["measure"]
        rect=m.get("main") or [0,0,w,h]
        x,y,width,height=io.check_box(rect,w,h)
        crop=buf[y:y+height,x:x+width]
        top=m.get("top")
        base=m.get("bottom")
        axis=m.get("axis_x")
        top=y if top is None else float(top)
        base=y+height if base is None else float(base)
        axis=x+width/2 if axis is None else float(axis)
        need(y<=top<base<=y+height and x<=axis<=x+width,"Top, base or axis outside primary region")
        need(j.height>0,"Height must be positive")
        data=dict(contract=io.study_contract(j.data),size=[w,h],space=source_space,encoding="sRGB input values",
                  main=rect,axis_x=axis,top=top,bottom=base,primary_height_px=base-top,
                  metres_per_pixel=j.height/(base-top),source_sha256=io.sha(j.picture),
                  field=sample_colors(crop),points={},patches={},views={})
        for key,xy in m["points"].items():
            a,b=xy
            need(x<=a<=x+width and y<=b<=y+height,"Landmark outside primary view: "+key)
            u=(a-axis)/(base-top)
            z=(base-b)/(base-top)
            data["points"][key]=dict(px=[a,b],unit_xz=[u,z],metres_xz=[u*j.height,z*j.height])
        for group,outkey in (("swatches","patches"),("views","views")):
            for key,reg in m[group].items():
                a,b,c,d=io.check_box(reg,w,h)
                stats=sample_colors(buf[b:b+d,a:a+c])
                need(stats["opaque"],"Patch contains only transparency: "+key)
                data[outkey][key]=dict(box=reg,**stats)
        facial=io.use_face(j.data)
        if facial:
            from face_targets import inspect_marks
            inspect_marks(m)
        p=data["points"]
        if facial and "eye_l" in p and "eye_r" in p:
            l,r=p["eye_l"]["px"],p["eye_r"]["px"]
            need(l[0]<r[0],"Left and right are image sides")
            data["projected_eye_axis_deg"]=round(math.degrees(math.atan2(r[1]-l[1],r[0]-l[0])),4)
            data["projected_eye_spacing"]=round(math.dist(l,r)/(base-top),6)
        if facial and "chin" in p:
            data["top_to_chin_fraction"]=(p["chin"]["px"][1]-top)/(base-top)
        io.replace(out,data)
        print("STUDY",w,h,rect,[x["srgb"] for x in data["field"]["swatches"]],flush=True)
    finally:
        bpy.data.images.remove(image)


def load_build(entry):
    # The project directory is limited to trusted Python and its own helpers.
    spec=importlib.util.spec_from_file_location("character_model_source",entry)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    sys.path.insert(1,str(entry.parent))
    spec.loader.exec_module(mod)
    need(callable(getattr(mod,"build",None)),"The project entry must define build(ctx)")
    return mod.build


def appearance(asset, *, aliases=None):
    """Ignore render sampling, file names, lamps, camera and scene metadata."""
    h=hashlib.sha256()
    def step(key):
        h.update(str(key).encode("utf-8")+b"\0")
    seen=set()
    objects=st.visible_geometry(asset)
    if aliases:
        objects.sort(key=lambda o:aliases.get(o.name,o.name))
    for o in objects:
        if o.type=="MESH":
            for attr in o.data.color_attributes:
                buf=np.empty((len(attr.data),4),dtype="f")
                attr.data.foreach_get("color",buf.ravel())
                h.update(buf.astype("<f4",copy=False).tobytes())
        for slot in o.material_slots:
            ma=slot.material
            need(ma,"Unassigned material on "+o.name)
            if ma in seen:
                continue
            seen.add(ma)
            step(tuple(ma.diffuse_color))
            if ma.node_tree:
                for node in ma.node_tree.nodes:
                    step(node.bl_idname)
                    for port in node.inputs:
                        if not port.is_linked and hasattr(port,"default_value"):
                            v=port.default_value
                            if isinstance(v,(float,int,str)):
                                step(v)
                            elif hasattr(v,"__len__"):
                                step(tuple(v))
                    if node.type=="VALTORGB":
                        for e in node.color_ramp.elements:
                            step((e.position,tuple(e.color)))
                    if node.type=="TEX_IMAGE" and node.image and node.image.packed_file:
                        h.update(node.image.packed_file.data)
                for link in ma.node_tree.links:
                    step((link.from_node.bl_idname,link.from_socket.identifier,link.to_node.bl_idname,link.to_socket.identifier))
    return h.hexdigest()


def brief_info(data):
    return {k:v for k,v in data.items() if k!="parts"}


def run_pass(j,folder,args):
    previous=io.reviewed(j)
    locked=previous[0][1] if previous else None
    looks=io.MODES if previous and io.scope(j)=="both" else ("clay",)
    build=load_build(j.entry)
    output=dict(name=j.name,source=io.sha(j.picture),contract=io.session_hash(j),config=io.current_config(j),
                iteration=len(previous),looks=io.scope(j),scenes={},renders={},blender=bpy.app.version_string,threads=args.build_threads)
    if j.strong:output["fidelity"]="strong"
    first=None
    for mode in looks:
        ctx=io.context(j)
        before={}
        scene,asset,cams,rec=st.stage_character(build,ctx,mode,locked=locked,
            device=args.device,samples=args.samples,capture=before)
        if first is None:
            first=rec["inventory"],before
            output.update(rig=rec["rig"],plan=rec["plan"],margins=rec["margins"],detailed=rec["detailed"])
            locked=output
        else:
            output["clay_color_vertex_error_m"]=st.verify_shape(*[first[0],rec["inventory"],first[1],before])
        details=io.detail_views(rec['plan'])
        missing=[v for v in details if v not in cams]
        need(not missing,"Declare these detail cameras in build(ctx): "+str(missing))
        need(min(min(v) for v in rec["margins"].values())>0,
             "A full figure is clipped. Correct the shape or start a new series with a wider locked span.")
        stem=j.name+"-"+mode
        path=folder/(stem+".blend")
        # Save both masters with print-ready F12 settings even for review.
        st.save_studio(scene,asset,cams,rec["plan"],path,2560,128)
        scene,asset,cams=st.readback(path)
        cloud={}
        opened=st.inventory(asset,cloud)
        delta=st.verify_shape(rec["inventory"],opened,before,cloud)
        del cloud
        backend=st.cycles(scene,samples=args.samples,device=args.device)
        record=dict(file=path.name,sha256=st.digest(path),readback_error_m=delta,
                    inventory=brief_info(opened),look_hash=appearance(asset),
                    backend=backend,transform=scene.view_settings.view_transform,exposure=scene.view_settings.exposure)
        output["scenes"][mode]=record
        # Image content, not a generic score, is reviewed by the agent after each run.
        keys=list(io.SHOTS+details)
        if io.use_face(j.data):
            import face_probe
            if mode=='clay':
                check=face_probe.analyze(j,scene,asset,cams['front'],rec['plan']['front'])
                need(check,'Missing face evidence. Check the project-specific camera and anchors.')
                from face_review import unanswered
                check['unchanged']=unanswered(check,previous)
                output['face']=check
            frames=face_probe.render_preview(scene,cams,rec["plan"],folder,stem,keys,args.size,args.samples,output.get('face'))
        else:
            frames=st.render_views(scene,cams,rec['plan'],folder,stem,keys,size=args.size,samples=args.samples)
        for k,frame in frames.items():
            output["renders"][mode+"."+k]=frame
        print("PASS",mode,record["inventory"]["triangles"],"triangles",backend,"reopened",delta,flush=True)
    # Measure a change against actual previous geometry. Camera/light edits never count.
    if previous:
        older,info,_=previous[-1]
        old_report=info["scenes"]["clay"]
        current=output["scenes"]["clay"]
        prior=old_report["inventory"]
        now=current["inventory"]
        changed=prior["topology"]!=now["topology"]
        peak=None
        if not changed:
            olderfile=io.child(older,old_report["file"])
            need(io.sha(olderfile)==old_report["sha256"],"The previous comparison model changed")
            _,group,_=st.readback(olderfile)
            then={}
            st.inventory(group,then)
            need(then.keys()==first[1].keys(),"Keep corresponding part names stable between revisions")
            peak=max(float(np.linalg.norm(x-then[n],axis=1).max()) for n,x in first[1].items())
            changed=peak>j.height*1.e-6
        elif all(prior.get(k)==now.get(k) for k in ("vertices","objects","curves","triangles")):
            # Some modifier evaluations change index order with the CPU thread count.
            # Do not credit a pure permutation as an artistic change.
            import compare_scenes as diff
            olderfile=io.child(older,old_report["file"])
            need(io.sha(olderfile)==old_report["sha256"],"The previous comparison model changed")
            original=diff.snapshot(olderfile)
            fresh=diff.snapshot(io.child(folder,current["file"]))
            comparison=diff.compare(original,fresh)
            if comparison["all_vertices_paired"]:
                peak=comparison["peak_on_paired_m"]
                changed=not comparison["geometry_within_tolerance"]
            del original,fresh
        color_before=info["scenes"].get("color",{})
        material_change=bool(color_before) and color_before["look_hash"]!=output["scenes"]["color"]["look_hash"]
        added=not color_before and "color" in output["scenes"]
        output["changed"]=dict(geometry=changed,material=material_change,paint=added,peak_displacement_m=peak)
        requested="paint" if j.history.get("paint_from")==len(previous) else previous[-1][2]["fix_kind"]
        if requested in ("material","paint"):
            need(not changed,"The approved geometry moved during painting. Restore the sculpt, or request a geometry revision.")
        if requested=="paint":
            need(added,"Expected the first color pass after clay approval")
        need((requested=="geometry" and changed) or (requested=="material" and material_change) or (requested=="paint" and added),
             "No measurable requested correction. Change the design or the builder, not image settings.")
    need(output["contract"]==io.session_hash(j),"Builder or study changed during the run")
    io.write(io.report_file(folder),output)


def publish(j,folder,args):
    approved=io.reviewed(j)[-1]
    loc,r,record=approved
    need(record["decision"]=="accept" and len(j.history["done"])>=3,"Missing visual approval")
    need(r["contract"]==io.session_hash(j),"The reviewed input changed")
    io.check_evidence(loc,r)
    summary=dict(name=j.name,looks=io.scope(j),reviewed=len(j.history["done"]),source=r["source"],blender=bpy.app.version_string,
              plan=r["plan"],rig=r["rig"],renders={},scenes={},margins=r["margins"])
    if j.strong:summary["fidelity"]="strong"
    import shutil
    first=None
    for mode in (io.MODES if io.scope(j)=="both" else ("clay",)):
        original=r["scenes"][mode]
        file=io.child(loc,original["file"])
        dst=folder/file.name
        need(not dst.exists(),"Existing master")
        shutil.copyfile(file,dst)
        need(io.sha(dst)==original["sha256"],"Copy error")
        scene,asset,cams=st.readback(dst)
        coords={}
        inv=st.inventory(asset,coords)
        need(inv["topology"]==original["inventory"]["topology"],"The accepted topology changed")
        if first is None:
            first=inv,coords
        else:
            summary["clay_color_vertex_error_m"]=st.verify_shape(first[0],inv,first[1],coords)
        backend=st.cycles(scene,device=args.device,samples=args.samples)
        need(scene.view_settings.view_transform==original["transform"],"Use the same Blender color pipeline as the approved scene")
        keys=list(io.SHOTS)+['hero']+list(io.detail_views(r['plan']))
        frames=st.render_views(scene,cams,r["plan"],folder,j.name+"-"+mode,keys,size=args.size,samples=args.samples)
        summary["scenes"][mode]={**original,"backend":backend}
        for key,row in frames.items():
            summary["renders"][mode+"."+key]=row
        print("HD",mode,backend,"frames",len(frames),flush=True)
    io.write(io.report_file(folder),summary)


def probe(j,args):
    """Build two fresh copies before committing a camera plan or spending render time."""
    before=io.session_hash(j)
    build=load_build(j.entry)
    first=None
    expected=None
    for run in range(2):
        ctx=io.context(j)
        cloud={}
        scene,asset,cameras,rec=st.stage_character(build,ctx,"clay" if io.scope(j)=="clay" else "color",
             device=args.device,samples=4,capture=cloud)
        inv=rec["inventory"]
        missing=[k for k in io.detail_views(rec['plan']) if k not in cameras]
        need(not missing,"Missing close-ups "+str(missing))
        need(min(min(v) for v in rec["margins"].values())>0,"Full view outside frame")
        signature=appearance(asset)
        if first is None:
            first=(inv,cloud)
            expected=(signature,rec["plan"],rec["rig"])
        else:
            err=st.verify_shape(first[0],inv,first[1],cloud)
            need(expected==(signature,rec["plan"],rec["rig"]),
                 "Different appearance or framing between two fresh builds; check seeds and globals")
        print("PROBE",run+1,inv["objects"],"objects",inv["triangles"],"triangles",
              "world span",np.subtract(inv['hi'],inv['lo']).round(6).tolist(),flush=True)
    need(io.session_hash(j)==before,"Project changed during the geometry check")
    print("PROBE stable geometry and appearance. Max vertex delta",err,
          "m. No renders or records created.",flush=True)


def cli():
    st.no_gui()
    p=argparse.ArgumentParser()
    p.add_argument("op",choices=("study","preview","final","doctor","probe"))
    p.add_argument("--job",type=Path)
    p.add_argument("--folder",type=Path)
    p.add_argument("--device",default="auto")
    p.add_argument("--size",type=int)
    p.add_argument("--build-threads",type=int)
    p.add_argument("--samples",type=int)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.op=="doctor":
        scene=st.fresh_scene("check")
        backend=st.cycles(scene,samples=2,device=args.device)
        for k in st.PRESETS:
            st.pbr(k,k,fiber=k=="denim")
        from form_utils import Sculpt
        fig=Sculpt(SimpleNamespace(name="Study",height=1.,palette={"probe":"#808080"}))
        ma=fig.material("probe","knit",clay_role="satin")
        need(ma["clay_role"]=="satin" and fig.material("probe","knit",role="fabric")["clay_role"]=="fabric",
             "Unexpected palette or clay assignment")
        from shape_transfer import self_check
        self_check(fig,ma)
        from module_check import exercise
        exercise(fig,ma)
        need(not scene.render.use_stamp_filename,"Disable file metadata on generated renders")
        print("READY",bpy.app.version_string,"Python",sys.version.split()[0],
              "NumPy",np.__version__,"Cycles",backend,"View",st.tone(scene),"Presets",len(st.PRESETS),"Geometry, surface, eyes, hair, garment, material tests OK")
        return
    j=io.resolve_job(args.job,check=args.op!="study")
    if args.op=="study":
        study(j,j.study_file)
    elif args.op=="probe":
        probe(j,args)
    elif args.op=="preview":
        run_pass(j,args.folder,args)
    else:
        publish(j,args.folder,args)

if __name__=="__main__":
    cli()
