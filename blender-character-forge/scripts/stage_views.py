"""Place and render calibrated orthographic cameras from reference boxes and a declared world scale.
Background only. Changes the in-memory scene, never saves a .blend. Requires an existing lit scene.
"""
from pathlib import Path
from math import cos,sin,radians
import argparse
import hashlib
import json
import shutil
import sys
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio_utils as studio
import numpy as np
from mathutils import Vector

def need(test,error):
    if not test:
        raise ValueError(str(error))

def read(file):
    return json.loads(file.read_text(encoding='utf-8-sig'))

def digest(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()

def only(rows,name):
    hits=[r for r in rows if r['id']==name] or [r for r in rows if r['label']==name]
    need(len(hits)==1,'Unknown or ambiguous box '+str(name))
    return hits[0]

def render(stage,src,drawing,marks,plan,folder,args):
    need(marks['version']==1,'Unsupported landmarks version')
    h=digest(drawing)
    if marks['source'].get('sha256'):
        need(h==marks['source']['sha256'],'The picture differs from the labelled drawing')
    if plan.get('image_sha256'):
        need(h==plan['image_sha256'],'The framing plan expects a different image')
    ext=drawing.suffix.lower()
    need(ext in ('.png','.jpeg','.jpg','.webp'),'Choose a PNG, JPEG or WebP')
    stem=studio.portable_id(args.name or studio.stem_for(src))
    original=stem+'-reference'+ext
    test=bpy.data.images.load(str(drawing),check_existing=False)
    try:
        w0,h0=test.size[:]
    finally:
        bpy.data.images.remove(test)
    need((w0,h0)==(marks['source']['width'],marks['source']['height']),'Picture size mismatch')
    plan_views=plan['views']
    need(0<len(plan_views)<=64,'Expected 1 to 64 camera descriptions')
    H=float(plan['height'])
    base=Vector(plan['origin'])
    need(H>0 and len(base)==3,'Supply a positive height and world XYZ of the central floor point')
    candidates=list(stage.collection.children_recursive)
    selector=str(plan.get('asset','AUTO'))
    matches=[c for c in candidates if c.name==selector] or [c for c in candidates if c.name.startswith(selector)]
    if selector=='AUTO':matches=[c for c in candidates if c.asset_data]
    need(len(matches)==1,'Select one asset collection in plan.asset')
    members=[o for o in matches[0].all_objects if o.type in {'MESH','CURVE','SURFACE','FONT'} and not o.hide_render and o.name in bpy.context.view_layer.objects]
    need(members,'No geometry in selected collection')
    stage.frame_set(int(plan.get('frame',stage.frame_current)))
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    views=[]
    for n,rule in enumerate(plan_views):
        box=only(marks['boxes'],rule['box'])
        x,y,w,hb=[int(round(q)) for q in box['xywh']]
        need(w>0 and hb>0 and min(x,y)>=0 and x+w<=w0 and y+hb<=h0,'Invalid selection')
        top,bottom,cx=(float(rule[k]) for k in ('top','bottom','axis_x'))
        need(y<=top<bottom<=y+hb and x<=cx<=x+w,'Head, floor or axis outside selection')
        padx,pady=(int(u) for u in rule.get('padding',plan.get('padding',[12,12])))
        need(min(padx,pady)>=0,'Use nonnegative padding')
        width=w+padx*2
        height=hb+pady*2
        need(max(height,width)*args.scale<=16384,'Requested frame is too large. Reduce --scale')
        ratio=(bottom-top)/H
        angle=float(rule['azimuth'])
        theta=radians(angle)
        right=Vector((cos(theta),sin(theta),0))
        rise=Vector((0,0,1))
        look=Vector((sin(theta),-cos(theta),0))
        target=base+right*((x+w/2-cx)/ratio)+rise*((bottom-y-hb/2)/ratio)
        cam=bpy.data.cameras.new('Check.%02d'%(n+1));cam.type='ORTHO'
        cam.sensor_fit='HORIZONTAL';cam.ortho_scale=width/ratio
        cam.clip_start=max(.00001,H*.001);cam.clip_end=100.*H
        o=bpy.data.objects.new(cam.name,cam);stage.collection.objects.link(o)
        o.location=target+look*(H*4.5)
        o.rotation_euler=(-look).to_track_quat('-Z','Y').to_euler()
        views.append(dict(box=box['label'],id=box['id'],azimuth=angle,axis_x=cx,top=top,bottom=bottom,camera=o.name,filename=stem+'-view-%02d.png'%(n+1),
            location=list(o.location),euler_xyz=list(o.rotation_euler),ortho_scale=cam.ortho_scale,
            frame=[width,height],xywh=[x,y,w,hb],padding=[padx,pady],px_per_unit=ratio,
            lo=[float('inf')]*2,hi=[-float('inf')]*2))
    # Check evaluated vertices against the actual camera matrix, including sensor fit.
    bpy.context.view_layer.update()
    matrices=[]
    for v in views:
        w,hb=v['frame']
        c=stage.objects[v['camera']].evaluated_get(dg)
        matrix=np.array(c.calc_matrix_camera(dg,x=w*args.scale,y=hb*args.scale,scale_x=1,scale_y=1)@c.matrix_world.normalized().inverted())
        matrices.append(matrix)
    for obj in members:
        ev=obj.evaluated_get(dg)
        me=ev.to_mesh()
        try:
            if not me or not me.vertices:continue
            vertex=np.empty((len(me.vertices),3),'f')
            me.vertices.foreach_get('co',vertex.ravel())
            for v,m in zip(views,matrices):
                a=m@np.array(ev.matrix_world)
                xy=vertex@a[:2,:3].T+a[:2,3]
                w,hb=v['frame']
                xy=xy*[w/2,-hb/2]+[w/2,hb/2]
                v['lo']=np.minimum(v['lo'],xy.min(axis=0)).tolist()
                v['hi']=np.maximum(v['hi'],xy.max(axis=0)).tolist()
        finally:ev.to_mesh_clear()
    for v in views:
        w,hb=v['frame'];u,z=v.pop('lo');p,q=v.pop('hi')
        pad=v['margin_px']=[round(j,4) for j in (u,z,w-p,hb-q)]
        need(np.isfinite(pad).all(),'No finite vertices for '+v['box'])
        print('CAMERA',v['box'],v['camera'],'margins L T R B',pad,flush=True)
        need(min(pad)>=0,'Geometry clipped. Increase fixed padding for all versions and try again.')
    studio.private_output(stage)
    r=stage.render
    r.engine='CYCLES';r.film_transparent=False
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8'
    r.resolution_percentage=100;r.pixel_aspect_x=r.pixel_aspect_y=1
    r.use_border=False;r.use_multiview=False;r.use_compositing=bool(stage.get("portable_neutral"));r.use_sequencer=False
    r.use_persistent_data=True;r.use_file_extension=True
    studio.choose_device(stage,'cpu' if args.cpu else args.device)
    stage.cycles.samples=args.samples;stage.cycles.use_adaptive_sampling=False
    stage.cycles.use_denoising=True
    params=dict(metadata=stem+'-cameras.json',input=src.name,source_sha256=digest(src),reference=original,reference_sha256=h,
        width=w0,height=h0,frame=stage.frame_current,asset=matches[0].name,scale=args.scale,views=views)
    (folder/params['metadata']).write_text(json.dumps(params,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
    if args.check_only:
        return
    for v in views:
        stage.camera=stage.objects[v['camera']]
        w,hb=v['frame'];r.resolution_x=w*args.scale;r.resolution_y=hb*args.scale
        dst=folder/v['filename'];r.filepath=str(dst)
        need(bpy.ops.render.render(write_still=True)=={'FINISHED'},v['camera'])
        need(dst.read_bytes()[-8:-4]==b'IEND','Missing PNG trailer')
    template=(Path(__file__).resolve().parents[1]/'assets'/'compare-template.html').read_text('utf8')
    safe=json.dumps(params,ensure_ascii=False,allow_nan=False).replace('<',r'\u003c')
    shutil.copyfile(drawing,folder/original)
    (folder/(stem+'-overlay.html')).write_text(template.replace('@@DATA@@',safe),encoding='utf8')
    need(digest(src)==params['source_sha256'],'Source changed during render')

def main():
    need(bpy.app.background,'Run Blender in background mode')
    parser=argparse.ArgumentParser(description=__doc__)
    for flag in ('input','image','anchors','plan','out'):
        parser.add_argument('--'+flag,type=Path,required=True)
    parser.add_argument('--scale',type=int,default=2,help='Output pixels per screenshot pixel')
    parser.add_argument('--samples',type=int,default=24)
    parser.add_argument('--check-only',action='store_true',help='Write only camera metadata and verify the frame margins')
    parser.add_argument('--name')
    parser.add_argument('--device',default='auto')
    parser.add_argument('--cpu',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    folder=args.out.resolve();src=args.input.resolve()
    need(src.is_file() and src.suffix.lower()=='.blend','Supply a .blend file')
    need(args.samples>0 and args.scale>0,'Use positive resolution and sample count')
    need(not folder.exists() or (folder.is_dir() and not any(folder.iterdir())),'Use an empty destination directory')
    folder.mkdir(parents=True,exist_ok=True)
    need(bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)=={'FINISHED'},'Cannot open scene')
    render(bpy.context.scene,src,args.image.resolve(),read(args.anchors),read(args.plan),folder,args)

if __name__=='__main__':
    main()