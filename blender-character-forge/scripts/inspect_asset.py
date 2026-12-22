"""Run in Blender background mode. Audit a saved static character without writing to the .blend.
CLI: blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P inspect_asset.py -- --help
"""
import argparse
import fnmatch
import hashlib
import json
import sys
from pathlib import Path
import math
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio_utils as studio
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

def cmdline():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,type=Path,help='A .blend containing a directly linked character collection')
    p.add_argument('--out',required=True,type=Path,help='New or empty report directory')
    p.add_argument('--asset',default='AUTO',help='Collection name / unique prefix. AUTO selects one marked collection')
    p.add_argument('--frame',type=int)
    p.add_argument('--long-edge',type=float,default=.075,help='Inspect edges longer than this fraction of evaluated Z height')
    p.add_argument('--pair',nargs=2,action='append',default=[],metavar=('A','B'),help='Surface overlap, e.g. "obj:*Leg*" "col:Shoes". Case-sensitive globs, repeatable.')
    p.add_argument('--focus',help='Subcollection for visibility, e.g. Hair')
    p.add_argument('--watch',help='Object name glob within --focus, e.g. "*Lining*"')
    p.add_argument('--watch-box',nargs=6,type=float,metavar=('MINX','MINY','MINZ','MAXX','MAXY','MAXZ'),help='Only watch base face centres inside this box in each target mesh local space')
    p.add_argument('--size',type=int,default=448,help='Square ID map size')
    p.add_argument('--views',default='orbit',help='orbit (86 views), quick, or comma-separated IDs like h0,h90,back,up')
    p.add_argument('--center',type=float,nargs=3,metavar=('X','Y','Z'),help='Freeze the orbit centre, in Blender world coordinates')
    p.add_argument('--span',type=float,help='Freeze orthographic width in world units')
    p.add_argument('--azimuth',type=float,default=0,help='Rotation from Blender -Y to the front, in degrees')
    p.add_argument('--no-fine',action='store_true',help='Hide legacy CURVE objects within focus for a second diagnostic')
    p.add_argument('--name',help='Short portable report stem, defaults to the input stem')
    p.add_argument('--device',default='auto')
    p.add_argument('--cpu',action='store_true',help='Render Cycles ID masks on CPU')
    return p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])

def check(b,msg):
    if not b:raise ValueError(msg)

def find_collection(candidates,name):
    rows=list(candidates)
    exact=[c for c in rows if c.name==name]
    matches=exact or [c for c in rows if c.name.startswith(name)]
    if name=='AUTO':matches=[c for c in rows if c.asset_data]
    check(len(matches)==1,f'Need one collection for {name!r}, found {[c.name for c in matches]}. Available: {[c.name for c in rows]}')
    return matches[0]

def select(objects,selector,asset):
    kind,_,pattern=selector.partition(':')
    check(kind in ('obj','col') and pattern,'Selectors must be obj:GLOB or col:GLOB')
    if kind=='obj':
        out=[o for o in objects if fnmatch.fnmatchcase(o.name,pattern)]
    else:
        cols=[c for c in [asset,*asset.children_recursive] if fnmatch.fnmatchcase(c.name,pattern)]
        if not cols:cols=[find_collection([asset,*asset.children_recursive],pattern)]
        names={o.name for c in cols for o in c.all_objects}
        out=[o for o in objects if o.name in names]
    check(out,'No geometry matched '+selector)
    return out

def geometry(objects,dg):
    out={}
    for o in objects:
        ev=o.evaluated_get(dg)
        me=ev.to_mesh()
        try:
            check(me and len(me.vertices),f'No evaluated mesh for {o.name}')
            m=np.array(ev.matrix_world)
            v=np.empty((len(me.vertices),3),dtype=np.float32)
            me.vertices.foreach_get('co',v.ravel())
            v=v@m[:3,:3].T+m[:3,3]
            check(np.isfinite(v).all(),f'Nonfinite vertices in {o.name}')
            e=np.empty((len(me.edges),2),dtype=np.int32)
            me.edges.foreach_get('vertices',e.ravel())
            lengths=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)
            out[o.name]=dict(vertices=len(v),triangles=len(me.loop_triangles),type=o.type,
                 lo=v.min(0).tolist(),hi=v.max(0).tolist(),longest=float(lengths.max(initial=0)),
                 ends=v[e[np.argmax(lengths)]].tolist() if len(e) else None,
                 groups=[c.name for c in o.users_collection],curve_paths=len(o.data.splines) if o.type=='CURVE' else 0)
        finally:ev.to_mesh_clear()
    return out

def bounds(items):
    return np.min([r['lo'] for r in items],axis=0),np.max([r['hi'] for r in items],axis=0)

def contacts(pair,objects,asset,stats,dg):
    left,right=[select(objects,k,asset) for k in pair]
    check(not(set(left)&set(right)),f'Overlap of two test sets {pair} is ambiguous')
    def overlaps(a,b):
        u,v=stats[a.name],stats[b.name]
        return all(u['hi'][i]>=v['lo'][i] and v['hi'][i]>=u['lo'][i] for i in (0,1,2))
    def bvh(o):
        e=o.evaluated_get(dg)
        m=e.to_mesh()
        try:
            m.transform(e.matrix_world)
            m.calc_loop_triangles()
            return BVHTree.FromPolygons([v.co[:] for v in m.vertices],[t.vertices[:] for t in m.loop_triangles],all_triangles=True)
        finally:e.to_mesh_clear()
    cache={}
    def tree(o):
        if o not in cache:cache[o]=bvh(o)
        return cache[o]
    hits=[]
    for a in left:
        for b in right:
            if not overlaps(a,b):continue
            found=tree(a).overlap(tree(b))
            if found:hits.append(dict(a=a.name,b=b.name,triangle_pairs=len(found),examples=found[:5]))
    return dict(pair=pair,matches=[len(left),len(right)],intersecting_object_pairs=len(hits),details=hits)

def angles(spec):
    views={}
    for prefix,el,step in [('h',0,15),('d',-25,15),('t',28,15),('c',55,30)]:
        for a in range(0,360,step):views[prefix+str(a)]=(a,el)
    views['back']=(181,3)
    views['up']=(180,89)
    if spec=='orbit':return views
    if spec=='quick':spec='h0,h90,h135,h180,h225,h270,back,t180,c180,up'
    out={k:views[k] for k in spec.split(',')}
    check(out,'Select at least one view')
    return out

def mask_stats(file):
    im=bpy.data.images.load(str(file),check_existing=False)
    try:
        v=np.empty(len(im.pixels),dtype='f');im.pixels.foreach_get(v)
        pix=v.reshape(im.size[1],im.size[0],4)[::-1]
        # Raw diagnostic channels only. Keep the locator threshold identical.
        cap=pix[:,:,0]>.45
        region=cap | (pix[:,:,2]>.45)
        total=int(region.sum());px=int(cap.sum())
        check(total>0,'Empty region: check focus, inclusion in view layer, camera and clipping.')
        border=int(region[0].sum()+region[-1].sum()+region[1:-1,0].sum()+region[1:-1,-1].sum())
        # Group connected red pixels without any extra Python packages.
        points=set(map(tuple,np.argwhere(cap).tolist()))
        largest=0;box=None
        while points:
            start=points.pop()
            stack=[start];size=0
            a=c=start[1];b=d=start[0]
            while stack:
                y,x=stack.pop();size+=1
                a=min(a,x);b=min(b,y);c=max(c,x);d=max(d,y)
                for i in range(y-1,y+2):
                    for j in range(x-1,x+2):
                        if (i,j) in points:
                            points.remove((i,j))
                            stack.append((i,j))
            if size>largest:largest=size;box=[a,b,c,d]
        return dict(region_pixels=total,watch_pixels=px,exposed_pct=round(100*px/total,5),
                    largest_area_px=largest,largest_box_xyxy=box,clipped_border_px=border)
    finally:bpy.data.images.remove(im)

def id_material(name,rgb):
    m=bpy.data.materials.new(name)
    tree=studio.nodes_on(m)
    tree.nodes.clear()
    n=tree.nodes.new('ShaderNodeEmission')
    n.inputs['Color'].default_value=(*rgb,1.)
    tree.links.new(n.outputs[0],tree.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    return m

def visibility(args,asset,objects,stats,scene):
    focus=find_collection([asset,*asset.children_recursive],args.focus)
    group={o for o in focus.all_objects if o in objects}
    target={o for o in group if fnmatch.fnmatchcase(o.name,args.watch)}
    check(target and (target!=group or args.watch_box),'Watch must match a proper, nonempty subset of focus')
    lo,hi=bounds([stats[o.name] for o in group])
    origin=Vector(args.center if args.center is not None else (lo+hi)/2)
    span=args.span if args.span is not None else float(np.linalg.norm(hi-lo))*1.055
    check(span>0 and args.size>=64,'Need a positive span and a square image >= 64')
    scene.render.use_compositing=False
    scene.render.use_sequencer=False
    studio.private_output(scene)
    scene.render.engine='CYCLES'
    scene.render.film_transparent=False
    scene.render.use_border=False
    scene.render.use_multiview=False
    scene.render.use_persistent_data=True
    scene.render.resolution_percentage=100
    scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
    scene.render.resolution_x=scene.render.resolution_y=args.size
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='8'
    scene.render.use_file_extension=True
    scene.render.dither_intensity=0
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0
    scene.view_settings.gamma=1
    scene.view_settings.use_curve_mapping=False
    scene.cycles.samples=1
    scene.cycles.use_denoising=False
    scene.cycles.use_adaptive_sampling=False
    studio.choose_device(scene,'cpu' if args.cpu else args.device)
    scene.world=bpy.data.worlds.new('ID world');scene.world.color=(0,0,0)
    for layer in scene.view_layers:layer.material_override=None
    red=id_material('watch',(1,0,0));blue=id_material('cover',(0,0,1))
    cyan=id_material('detail',(0,1,1));green=id_material('occluder',(0,.22,0))
    allowed=set(objects)
    for o in scene.objects:
        if o not in allowed:
            if o.type not in ('EMPTY','CAMERA','ARMATURE'):o.hide_render=True
            continue
        if args.no_fine and o in group-target and o.type=='CURVE':
            o.hide_render=True
            continue
        if o in target and args.watch_box:
            check(o.type=='MESH' and not o.modifiers,'--watch-box needs editable base meshes without modifiers')
            # Work on a private copy in the unsaved diagnostic scene.
            data=o.data.copy()
            o.data=data
            data.materials.clear()
            data.materials.append(blue);data.materials.append(red)
            xyz=np.empty((len(data.polygons),3),'f')
            data.polygons.foreach_get('center',xyz.ravel())
            flag=((xyz>=args.watch_box[:3]) & (xyz<=args.watch_box[3:])).all(axis=1)
            check(flag.any(),'Empty watch box in '+o.name)
            data.polygons.foreach_set('material_index',flag.astype('i'))
            for index,slot in enumerate(o.material_slots):
                slot.link='OBJECT';slot.material=red if index==1 else blue
            data.update()
            continue
        ma=red if o in target else green if o not in group else cyan if o.type=='CURVE' else blue
        if not o.material_slots:o.data.materials.append(ma)
        for slot in o.material_slots:
            slot.link='OBJECT';slot.material=ma
    cam=bpy.data.cameras.new('Visibility')
    cam.type='ORTHO'
    cam.ortho_scale=span
    cam.clip_start=max(1.e-6,span*.001);cam.clip_end=span*100
    camera=bpy.data.objects.new('Visibility',cam)
    scene.collection.objects.link(camera)
    scene.camera=camera
    rows={}
    for key,(az,el) in angles(args.views).items():
        a=math.radians(az+args.azimuth);e=math.radians(el)
        vec=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
        camera.location=origin+vec*span*4.5
        camera.rotation_euler=(-vec).to_track_quat('-Z','Y').to_euler()
        output=args.out/(args.name+'-'+key+'.png')
        scene.render.filepath=str(output)
        check(bpy.ops.render.render(write_still=True)=={'FINISHED'},key)
        rows[key]=dict(azimuth=az+args.azimuth,elevation=el,filename=output.name)
    # Loading and deleting image datablocks inside the loop can invalidate Cycles' scene cache.
    for key in rows:
        rows[key].update(mask_stats(args.out/(args.name+'-'+key+'.png')))
        rows[key]['mask_sha256']=hashlib.sha256((args.out/(args.name+'-'+key+'.png')).read_bytes()).hexdigest()
    result=dict(focus=focus.name,watch=sorted(o.name for o in target),no_fine=args.no_fine,projection='ORTHO',watch_box_local=args.watch_box,
                center=list(origin),span=span,resolution=args.size,views=rows,
                clipped=[k for k,v in rows.items() if v['clipped_border_px']],
                worst=max(rows,key=lambda key:rows[key]['exposed_pct']))
    print('VISIBILITY',len(rows),'worst',result['worst'],rows[result['worst']],'clipped',result['clipped'])
    return result

def main():
    args=cmdline()
    check(bpy.app.background,'Use background mode. This diagnostic changes the unsaved in-memory scene.')
    check(args.input.is_file() and args.input.suffix.lower()=='.blend','Expected an existing .blend')
    check(bool(args.focus)==bool(args.watch),'Pass both --focus and --watch')
    if args.watch_box:
        check(args.watch and all(args.watch_box[k]<args.watch_box[k+3] for k in range(3)),'Use --watch and an ordered --watch-box')
    args.input=args.input.resolve();args.out=args.out.resolve()
    args.name=studio.portable_id(args.name or studio.stem_for(args.input))
    check(not args.out.exists() or (args.out.is_dir() and not any(args.out.iterdir())),'Use a new or empty output directory')
    args.out.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256(args.input.read_bytes()).hexdigest()
    check(bpy.ops.wm.open_mainfile(filepath=str(args.input),load_ui=False,use_scripts=False)=={'FINISHED'},args.input)
    scene=bpy.context.scene
    if args.frame is not None:scene.frame_set(args.frame)
    bpy.context.view_layer.update()
    asset=find_collection(list(scene.collection.children_recursive),args.asset)
    objects=[o for o in asset.all_objects if o.type in {'MESH','CURVE','FONT','SURFACE'} and not o.hide_render and o.name in bpy.context.view_layer.objects]
    check(objects,f'No character meshes in {asset.name}')
    dg=bpy.context.evaluated_depsgraph_get()
    stats=geometry(objects,dg)
    lo,hi=bounds(list(stats.values()))
    height=hi[2]-lo[2]
    check(height>0,'Degenerate height')
    pairs=[contacts(pair,objects,asset,stats,dg) for pair in args.pair]
    summary=dict(file=args.input.name,source_sha256=digest,blender=bpy.app.version_string,asset=asset.name,frame=scene.frame_current,
                 bounds=[lo.tolist(),hi.tolist()],height_scene_units=float(height),height_m_if_metric=float(height*scene.unit_settings.scale_length) if scene.unit_settings.system=='METRIC' else None,
                 objects=len(objects),vertices=sum(v['vertices'] for v in stats.values()),triangles=sum(v['triangles'] for v in stats.values()),
                 curve_paths=sum(v['curve_paths'] for v in stats.values()),edge_threshold_ratio=args.long_edge,
                 long_edges=[o for o,v in stats.items() if v['longest']>height*args.long_edge],pairs=pairs)
    print('GEOMETRY',summary,flush=True)
    def write(name,doc):
        (args.out/name).write_text(json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    write(args.name+'-objects.json',stats)
    if args.focus:summary['visibility']=visibility(args,asset,objects,stats,scene)
    check(hashlib.sha256(args.input.read_bytes()).hexdigest()==digest,'Input changed while inspecting')
    write(args.name+'-audit.json',summary)
    print('INSPECTED',args.input.name,flush=True)
if __name__=='__main__':main()
