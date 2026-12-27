"""Cycles diffuse light and independent contact pass over a temporary copy.
The physical scene, original key poses, normals and camera registrations stay intact.
Output per-point arrays for the matching WebGL display buffers only."""
import os,sys,json,time,bpy,numpy as np,hashlib
from pathlib import Path
root=Path(os.environ['BF_WORK'])
ld=Path(os.environ['BF_LOOK'])
roster=json.loads((root/'sources.json').read_text(encoding='utf8'))
argv=['fine','studio',os.environ['FORGE_BAKE_COUNT'],1]
start=time.time()
def log(*a):print('LB',round(time.time()-start,2),*a,flush=True)
def gpu(scene):
    import studio_utils
    log('DEVICE',studio_utils.choose_device(scene,os.getenv('FORGE_BAKE_DEVICE','auto')))
def lit(tag,idx,samples,dest):
    src=roster[idx-1];file=Path(src['source'])
    assert hashlib.sha256(file.read_bytes()).hexdigest()==src['hash']
    data=np.load(root/'blocks'/tag/f'{idx}.npz')
    names=data['names'];n=0;parts={};points=[];tri=[]
    for i,name in enumerate(names):
        v=data[f'v{i}'];t=data[f't{i}']
        points.append(v[:,:3]);tri.append(t+n);parts[str(name)]=[n,n+len(v)];n+=len(v)
    p=np.ascontiguousarray(np.vstack(points),'f')
    faces=np.ascontiguousarray(np.vstack(tri),'i')
    del tri,points
    log('loading',tag,idx,src['name'],n,len(faces))
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    asset=next(c for c in s.collection.children_recursive if c.asset_data and c.name==src['collection'])
    asset.hide_render=True;asset.hide_viewport=True
    geo=bpy.data.meshes.new('Studio · transfer');o=bpy.data.objects.new('Light only',geo)
    s.collection.objects.link(o)
    geo.vertices.add(n);geo.vertices.foreach_set('co',p.ravel())
    geo.loops.add(faces.size);geo.loops.foreach_set('vertex_index',faces.ravel())
    geo.polygons.add(len(faces));geo.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype=np.int32))
    geo.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    geo.update(calc_edges=True)
    ma=bpy.data.materials.new('Transfer · Grey')
    ma.use_nodes=True;nodes=ma.node_tree.nodes;link=ma.node_tree.links.new
    dif=nodes.new('ShaderNodeBsdfDiffuse');dif.inputs['Color'].default_value=(.46,.46,.46,1.)
    output=next(q for q in nodes if q.type=='OUTPUT_MATERIAL').inputs['Surface']
    link(dif.outputs[0],output);geo.materials.append(ma)
    layer=geo.color_attributes.new('Irradiance','FLOAT_COLOR','POINT')
    geo.color_attributes.active_color=layer
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.context.view_layer.update()
    s.render.engine='CYCLES';gpu(s)
    s.cycles.samples=samples;s.cycles.use_adaptive_sampling=False;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=2
    s.cycles.use_denoising=False;s.render.use_persistent_data=True;s.render.bake.target='VERTEX_COLORS';s.render.bake.use_clear=True
    out=np.empty((n,4),'f')
    def capture():
        geo.color_attributes['Irradiance'].data.foreach_get('color',out.ravel())
        v=out[:,:3].mean(axis=1)
        log('bake',np.round(np.quantile(v,[0,.1,.5,.75,.9,.99,1]),3).tolist())
        assert np.isfinite(v).all() and (v>.15).sum()>n*.035
        return v
    log('diffuse',samples)
    assert bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},target='VERTEX_COLORS',use_clear=True)=={'FINISHED'}
    energy=capture()
    near=nodes.new('ShaderNodeAmbientOcclusion');near.inputs['Distance'].default_value=.011*src['height']
    near.samples=16;em=nodes.new('ShaderNodeEmission');link(near.outputs['AO'],em.inputs['Color']);link(em.outputs[0],output)
    s.cycles.samples=10 if samples>=112 else 6
    log('contact',near.samples,s.cycles.samples)
    assert bpy.ops.object.bake(type='EMIT',target='VERTEX_COLORS',use_clear=True)=={'FINISHED'}
    cavity=capture()
    attrs={};facts={}
    for i,name in enumerate(names):
        a,b=parts[name];attrs[f'l{i}']=np.column_stack((energy[a:b],cavity[a:b]))
        facts[name]=np.round(np.percentile(attrs[f'l{i}'],[10,50,90,97],axis=0),3).tolist()
    dest.mkdir(parents=True,exist_ok=True)
    np.savez(dest/f'{idx}.npz',names=names,**attrs)
    (dest/f'{idx}.json').write_text(json.dumps(facts,ensure_ascii=False,indent=1),encoding='utf8')
    log('DONE',tag,idx)
if __name__=='__main__':
    tag,save,count,*items=argv
    for num in map(int,items):lit(tag,num,int(count),ld/'bounce'/save)
