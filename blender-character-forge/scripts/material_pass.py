"""A/B test material changes with one immutable camera, light rig and colour pipeline.
Run with Blender --background --factory-startup --disable-autoexec -P ... -- --help.
Loads optional matching clay materials, never saves either source. Static, lit asset only.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio_utils as studio
import numpy as np

def need(condition, message):
    if not condition:
        raise ValueError(str(message))

def digest(file):
    with file.open('rb') as f:
        r=hashlib.sha256()
        for block in iter(lambda:f.read(1<<20),b''):r.update(block)
        return r.hexdigest()

def one(items, prefix):
    items=list(items)
    hits=[x for x in items if x.name==prefix] or [x for x in items if x.name.startswith(prefix)]
    need(len(hits)==1,'Choose a unique name or prefix: '+prefix)
    return hits[0]

def scene_of(path,args):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(args.frame)
    collections=[scene.collection,*scene.collection.children_recursive]
    if args.asset=='AUTO':
        hits=[x for x in collections if x.asset_data]
        need(len(hits)==1,'Specify the asset collection with --asset')
        asset=hits[0]
    else:
        asset=one(collections,args.asset)
    objects={o.name:o for o in asset.all_objects if o.type in ('MESH','CURVE','SURFACE','FONT') and not o.hide_render}
    need(objects,'No visible geometry')
    for name,o in objects.items():
        need(o.name in bpy.context.view_layer.objects,'Check view layer '+name)
        need(len(o.material_slots)>0 and all(s.material for s in o.material_slots),'Missing material slot '+name)
    return scene,asset,objects

def evaluate(objects,cloud):
    # The optional material library must belong to the same asset.
    # Compare evaluated world positions, topology and polygon material indices.
    h=hashlib.sha256()
    dg=bpy.context.evaluated_depsgraph_get()
    for name in sorted(objects):
        h.update(name.encode('utf-8')+b'\0')
        item=objects[name].evaluated_get(dg)
        mesh=item.to_mesh()
        try:
            co=np.empty((len(mesh.vertices),3),dtype='f')
            mesh.vertices.foreach_get('co',co.ravel())
            m=np.array(item.matrix_world)
            xyz=co@m[:3,:3].T+m[:3,3]
            need(np.isfinite(xyz).all(),'Invalid vertices in '+name)
            cloud[name]=xyz.astype('<f4')
            h.update(np.asarray([len(xyz)],dtype='<i8').tobytes())
            for collection,prop in [(mesh.loops,'vertex_index'),(mesh.polygons,'loop_total'),(mesh.polygons,'material_index')]:
                ids=np.empty(len(collection),np.int32)
                collection.foreach_get(prop,ids)
                h.update(ids.astype('<i4',copy=False).tobytes())
        finally:
            item.to_mesh_clear()
    return h.hexdigest()

def run(args):
    need(bpy.app.background,'Background mode only')
    out=args.out.resolve()
    need(not out.exists(),'Choose a new output directory')
    need(0 < args.samples and min(args.size)>0,'Positive resolution and samples required')
    src=args.input.resolve()
    stem=studio.portable_id(args.name or studio.stem_for(src))
    refs={'model':digest(src)}
    mapping={}
    clay_points={};color_points={}
    if args.clay:
        clay=args.clay.resolve()
        refs['clay']=digest(clay)
        _,_,white=scene_of(clay,args)
        fingerprint=evaluate(white,clay_points)
        mapping={n:[s.material.name for s in o.material_slots] for n,o in white.items()}
        del white
    scene,asset,objects=scene_of(src,args)
    pick=one((o for o in scene.objects if o.type=='CAMERA'),args.camera) if args.camera else scene.camera
    need(pick,'Specify a camera with --camera')
    scene.camera=pick
    bpy.context.view_layer.update()
    base=evaluate(objects,color_points)
    refs['topology_and_slots']=base
    refs['evaluated_geometry']=hashlib.sha256(b''.join(v.tobytes() for v in color_points.values())).hexdigest()
    original={n:[s.material for s in o.material_slots] for n,o in objects.items()}
    if args.clay:
        need(fingerprint==base and clay_points.keys()==color_points.keys(),'Different topology or face assignment')
        h=max(float(v[:,2].max()) for v in color_points.values())-min(float(v[:,2].min()) for v in color_points.values())
        err=max(float(np.linalg.norm(v-clay_points[n],axis=1).max()) for n,v in color_points.items())
        need(err<=h*1.e-6,'Geometry changed: '+str(err))
        refs['max_vertex_error']=err
        del clay_points,color_points
        need({n:len(x) for n,x in mapping.items()}=={n:len(x) for n,x in original.items()},'Different material slots')
        names=sorted({m for group in mapping.values() for m in group})
        with bpy.data.libraries.load(str(clay),link=False) as (avail,temp):
            need(all(n in avail.materials for n in names),'A clay material could not be read')
            temp.materials=names.copy()
        mats=dict(zip(names,temp.materials))
        need(len(mats)==len(names) and all(mats.values()),'Incomplete imported materials')
    flat=bpy.data.materials.new('Neutral study')
    shader=studio.principled(flat)
    shader.inputs['Base Color'].default_value=(.523,.523,.523,1.)
    shader.inputs['Roughness'].default_value=.63
    shader.inputs['Specular IOR Level'].default_value=.25
    plain={n:[flat]*len(original[n]) for n in objects}
    neutral={n:[mats[t] for t in keys] for n,keys in mapping.items()} if mapping else plain
    passes=[]
    if not mapping or args.uniform:passes.append(('uniform',plain,[]))
    if mapping:passes.append(('clay',neutral,[]))
    active=set()
    used=[]
    for j,step in enumerate(args.add):
        before=len(active)
        for prefix in step:
            part=one(asset.children_recursive,prefix)
            used.append(part.name)
            active.update(ob.name for ob in part.all_objects if ob.name in objects)
        need(len(active)>before,'No new objects in '+str(step))
        passes.append(('stage-'+str(j+1),{n:(original if n in active else neutral)[n] for n in objects},list(used)))
    passes.append(('color',original,[asset.name]))
    studio.private_output(scene)
    r=scene.render
    r.engine='CYCLES'
    r.resolution_x,r.resolution_y=args.size
    r.resolution_percentage=100
    r.use_persistent_data=True
    r.use_border=False
    r.use_multiview=False
    r.use_compositing=bool(scene.get("portable_neutral"))
    r.use_sequencer=False
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.film_transparent=False
    r.image_settings.color_depth='8'
    r.use_file_extension=True
    c=scene.cycles
    studio.choose_device(scene,'cpu' if args.cpu else args.device)
    c.samples=args.samples
    c.use_adaptive_sampling=False
    c.use_animated_seed=False
    c.seed=0
    view=scene.view_settings
    report=dict(sources=refs,blender=bpy.app.version_string,frame=args.frame,objects=len(objects),camera=pick.name,
                camera_matrix=[list(row) for row in pick.matrix_world],size=args.size,asset=asset.name,
                view=[view.view_transform,view.look,view.exposure,view.gamma],samples=c.samples,device=c.device,
                lights={o.name:float(o.data.energy) for o in scene.objects if o.type=='LIGHT' and not o.hide_render},passes=[])
    out.mkdir(parents=True)
    for i,(label,assignment,parts) in enumerate(passes):
        for n,ob in objects.items():
            for slot,material in zip(ob.material_slots,assignment[n]):
                slot.link='OBJECT'
                slot.material=material
        bpy.context.view_layer.update()
        need(all([s.material for s in o.material_slots]==assignment[n] for n,o in objects.items()),'Slot override failed')
        row=dict(label=label,color_parts=parts)
        if not args.check_only:
            target=out/(stem+'-%02d-%s.png'%(i+1,label))
            r.filepath=str(target)
            need(bpy.ops.render.render(write_still=True)=={'FINISHED'},'Render did not finish')
            with target.open('rb') as f:
                f.seek(-8,2)
                need(f.read(4)==b'IEND','Incomplete image')
            row.update(file=target.name,sha256=digest(target))
        report['passes'].append(row)
        print('MATERIAL',label,row.get('file','OK'),flush=True)
    need(refs['model']==digest(src) and (not mapping or refs['clay']==digest(clay)),'Input changed')
    (out/(stem+'-materials.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--asset',default='AUTO')
    p.add_argument('--camera',help='Camera object name or unique prefix. Defaults to the active camera.')
    p.add_argument('--frame',type=int,default=1)
    p.add_argument('--clay',type=Path,help='Optional companion file with identical geometry and slot assignments')
    p.add_argument('--uniform',action='store_true',help='Include the uniform matte control when --clay is provided')
    p.add_argument('--add',action='append',nargs='+',default=[],help='Restore these asset subcollections together. Repeat for cumulative steps.')
    p.add_argument('--size',default=[1024,1024],nargs=2,type=int)
    p.add_argument('--samples',type=int,default=64)
    p.add_argument('--device',default='auto')
    p.add_argument('--name')
    p.add_argument('--cpu',action='store_true')
    p.add_argument('--check-only',action='store_true')
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
