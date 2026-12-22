"""Back-project the visible diagnostic pixels onto marked evaluated meshes and curves in Blender.
Pass a completed inspect_asset.py audit; the model and its digest must still match.
"""
from pathlib import Path
import argparse
import sys
import json
import bpy
import math
import numpy as np
import hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def main():
    if not bpy.app.background:raise RuntimeError('Background mode only')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',required=True,type=Path)
    parser.add_argument('--audit',required=True,type=Path,help='Path to the JSON report')
    parser.add_argument('--view',default='worst',help='worst, all or an ID such as h180')
    parser.add_argument('--limit',type=int,default=160,help='Maximum sampled points per image')
    parser.add_argument('--out',required=True,type=Path,help='New .json output file')
    p=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if p.limit<1 or p.out.exists() or p.out.suffix!='.json':raise ValueError('Use a fresh .json file and a positive sample count')
    report=json.loads(p.audit.read_text('utf-8-sig'))
    if hashlib.sha256(p.input.read_bytes()).hexdigest()!=report['source_sha256']:
        raise ValueError('This is not the model which was inspected')
    if 'visibility' not in report:raise ValueError('Audit must include --watch')
    bpy.ops.wm.open_mainfile(filepath=str(p.input.resolve()),use_scripts=False,load_ui=False)
    bpy.context.scene.frame_set(report['frame'])
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    vis=report['visibility']
    if vis['projection']!='ORTHO':raise ValueError('Expected orthographic masks')
    center=Vector(vis['center']);span=vis['span'];size=vis['resolution']
    keys=vis['views'] if p.view=='all' else [vis['worst'] if p.view=='worst' else p.view]
    objects=[]
    for name in vis['watch']:
        ob=bpy.data.objects[name].evaluated_get(graph)
        tree=None
        if ob.type!='MESH':
            mesh=ob.to_mesh()
            try:
                if not mesh or not mesh.polygons:
                    raise ValueError('No evaluated surface on '+ob.name)
                tree=BVHTree.FromPolygons([v.co.copy() for v in mesh.vertices],
                                          [tuple(f.vertices) for f in mesh.polygons])
            finally:
                ob.to_mesh_clear()
        objects.append((ob,ob.matrix_world.inverted(),tree))
    result={}
    for key in keys:
        row=vis['views'][key]
        if row['watch_pixels']==0:continue
        a=math.radians(row['azimuth']);e=math.radians(row['elevation'])
        vec=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
        rot=(-vec).to_track_quat('-Z','Y')
        file=(p.audit.parent/vis['views'][key].get('filename',key+'.png')).resolve()
        if file.parent!=p.audit.parent.resolve() or file.suffix.lower()!='.png':
            raise ValueError('Mask outside the report')
        expected=vis['views'][key].get('mask_sha256')
        if expected and hashlib.sha256(file.read_bytes()).hexdigest()!=expected:
            raise ValueError('Mask differs from the audit')
        im=bpy.data.images.load(str(file),check_existing=False)
        try:
            if tuple(im.size)!=(size,size):raise ValueError('Wrong image size')
            data=np.empty(size*size*4,'f')
            im.pixels.foreach_get(data)
            pixels=np.argwhere(data.reshape(size,size,4)[:,:,0]>.45)
        finally:bpy.data.images.remove(im)
        if len(pixels)!=row['watch_pixels']:raise ValueError('Mask or colour management has changed')
        chosen=pixels[np.linspace(0,len(pixels)-1,min(len(pixels),p.limit),dtype=int)]
        hits={}
        for y,x in chosen:
            ray=center+vec*span*4.5+rot@Vector((((x+.5)/size-.5)*span,((y+.5)/size-.5)*span,0))
            nearest=None
            for ob,inv,tree in objects:
                point=inv@ray
                direction=(inv.to_3x3()@(-vec)).normalized()
                if tree is None:
                    hit,pt,n,idx=ob.ray_cast(point,direction,depsgraph=graph)
                    if not hit:continue
                else:
                    pt,n,idx,_=tree.ray_cast(point,direction)
                    if pt is None:continue
                world=ob.matrix_world@pt
                distance=(world-ray).length
                if nearest is None or distance<nearest[0]:nearest=(distance,ob.name,pt,world,idx)
            if nearest is None:continue
            _,name,pt,world,face=nearest
            hits.setdefault(name,[]).append(dict(xy=[int(x),int(size-1-y)],local=list(pt),world=list(world),face=int(face)))
        for name,samples in hits.items():
            w=np.array([s['world'] for s in samples])
            print(key,name,len(samples),'world centre',np.round(np.median(w,axis=0),6))
        result[key]=dict(attempted=len(chosen),hits=hits,missed=len(chosen)-sum(map(len,hits.values())))
    p.out.parent.mkdir(exist_ok=True,parents=True)
    p.out.write_text(json.dumps(dict(source_sha256=report['source_sha256'],frame=report['frame'],views=result),ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':main()
