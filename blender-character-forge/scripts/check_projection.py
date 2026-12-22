"""Compare paired hand-labelled landmarks and Blender geometry in a locked view.
This compares the declared points only. It is not a character similarity estimator.
"""
import argparse
import bpy
import json
import sys
import hashlib
import numpy as np
from pathlib import Path

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def match(rows,name):
    a=[row for row in rows if row['id']==name]
    if not a:a=[row for row in rows if row['label']==name]
    if len(a)!=1:raise ValueError(f'Expected exactly one item for {name!r}, found {len(a)}')
    return a[0]

def main():
    if not bpy.app.background:raise RuntimeError('Use Blender background mode')
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('input','anchors','map','out'):parser.add_argument('--'+arg,type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if args.out.suffix.lower()!='.json' or args.out.exists():raise ValueError('Choose a new output JSON file')
    tags=read(args.anchors);rules=read(args.map)
    if tags['version']!=1:raise ValueError('Expected anchors schema v1')
    if rules.get('image_sha256') and rules['image_sha256']!=tags['source']['sha256']:
        raise ValueError('Wrong drawing for this point map')
    box=match(tags['boxes'],rules['view'])
    left,top,w,h=box['xywh']
    if min(w,h)<=0:raise ValueError('Invalid crop')
    points=[p for p in tags['points'] if p['box']==box['id']]
    bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(int(rules.get('frame',scene.frame_current)))
    cam=scene.objects[rules['camera']]
    if cam.type!='CAMERA' or cam.data.type not in ('ORTHO','PERSP'):raise ValueError('Expected a conventional camera')
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    c=cam.evaluated_get(dg)
    mat=np.array(c.calc_matrix_camera(dg,x=round(w*100),y=round(h*100),scale_x=1,scale_y=1)@c.matrix_world.normalized().inverted())
    rows=[]
    for feature,spec in rules['features'].items():
        p=match(points,feature)
        obj=scene.objects[spec['object']].evaluated_get(dg)
        mode=spec.get('mode','pivot')
        if mode in ('pivot','local'):
            local=np.asarray([spec['xyz'] if mode=='local' else (0.,0.,0.)],dtype=float)
        else:
            mesh=obj.to_mesh()
            try:
                local=np.empty((len(mesh.vertices),3),'f')
                mesh.vertices.foreach_get('co',local.ravel())
                if not len(local):raise ValueError('No evaluated vertices for '+obj.name)
            finally:obj.to_mesh_clear()
        clip=np.c_[local,np.ones(len(local))]@np.array(obj.matrix_world).T@mat.T
        if not np.all(np.isfinite(clip)) or np.any(clip[:,3]<=0) or np.any(np.abs(clip[:,2])>clip[:,3]):
            raise ValueError(f'{obj.name} outside the camera clipping planes')
        xy=clip[:,:2]/clip[:,3,None]*np.array([w/2,-h/2])+np.array([left+w/2,top+h/2])
        if mode=='box':position=(xy.min(0)+xy.max(0))/2
        elif mode in ('pivot','local'):position=xy[0]
        elif mode in ('left','right','top','bottom'):
            k=0 if mode in ('left','right') else 1
            pos=xy[:,k].min() if mode in ('left','top') else xy[:,k].max()
            position=xy[np.abs(xy[:,k]-pos)<=float(spec.get('epsilon_px',.1))].mean(0)
        else:raise ValueError('Unknown anchor mode '+mode)
        diff=position-np.asarray(p['xy'])
        if not np.isfinite(diff).all():raise ValueError('Invalid point '+feature)
        rows.append(dict(label=p['label'],object=obj.name,mode=mode,reference=p['xy'],projected=np.round(position,3).tolist(),
                         delta_xy_px=np.round(diff,3).tolist(),distance_px=round(float(np.linalg.norm(diff)),3)))
    if not rows:raise ValueError('No feature pairs')
    result=dict(source_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),
                drawing_sha256=tags['source'].get('sha256'),box=box,camera=cam.name,frame=scene.frame_current,
                projection=c.data.type,points=rows,median_distance_px=float(np.median([r['distance_px'] for r in rows])))
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf-8')
    for r in rows:print('POINT',r['label'],r['delta_xy_px'],r['distance_px'])
if __name__=='__main__':main()