"""Temporary evaluated copies for the offline exhibition; no changes or saves to a .blend."""
from pathlib import Path
import os,sys,hashlib,json,time,collections
import bpy,numpy as np
root=Path(os.environ['BF_WORK'])
roster=json.loads((root/'sources.json').read_text(encoding='utf8'))
sys.dont_write_bytecode=True
argv=[1]
start=time.time()
def log(*a):print('%.2f'%(time.time()-start),*a,flush=True)
def arr(data,name,d,typ=np.float32):
    a=np.empty((len(data),d),dtype=typ);data.foreach_get(name,a.ravel())
    return a
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf8')
def describe(m):
    n=m.node_tree
    bs=next((p for p in n.nodes if p.type=='BSDF_PRINCIPLED'),None)
    def val(x,default):
        if bs is None or x not in bs.inputs:return default
        v=bs.inputs[x].default_value
        return list(v) if hasattr(v,'__len__') else float(v)
    ma=dict(name=m.name,diffuse=list(m.diffuse_color),base=val('Base Color',None),metal=val('Metallic',0),rough=val('Roughness',.6),spec=val('Specular IOR Level',.35),coat=val('Coat Weight',0),sheen=val('Sheen Weight',0),emission=val('Emission Color',None),strength=val('Emission Strength',0),prop={k:m[k] for k in m.keys() if type(m[k]) in (float,int,str)},nodes={})
    for q in n.nodes:
        if q.type in ('OUTPUT_MATERIAL','BSDF_PRINCIPLED','TEX_COORD'):continue
        a=dict(type=q.type,label=q.label)
        for k in ('operation','blend_type','attribute_name','layer_name'):
            if hasattr(q,k):a[k]=getattr(q,k)
        if q.type=='VALTORGB':a['ramp']=[[e.position,*e.color[:3]] for e in q.color_ramp.elements]
        ins=[]
        for inp in q.inputs:
            if not inp.enabled:continue
            if inp.is_linked:ins.append([inp.name,inp.links[0].from_node.name])
            elif hasattr(inp,'default_value'):
                v=inp.default_value;ins.append([inp.name,list(v) if hasattr(v,'__len__') else v])
        if ins:a['inputs']=ins
        ma['nodes'][q.name]=a
    return ma
def extract(r):
    seq=r['id'];src=Path(r['source'])
    assert hashlib.sha256(src.read_bytes()).hexdigest()==r['hash']
    assert bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)=={'FINISHED'}
    scene=bpy.context.scene
    c,=[c for c in scene.collection.children_recursive if c.asset_data and c.name==r['collection']]
    log("Frame",scene.frame_current)
    objs=[o for o in c.all_objects if o.type in ('MESH','CURVE') and not o.hide_render]
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    materials={}; work=[]; nt=0; total=0
    log(r['name'],len(objs),'objects')
    with open(root/'raw'/('%s.bin'%seq),'wb') as f:
        for j,obj in enumerate(objs):
            ob=obj.evaluated_get(dg);m=ob.to_mesh(preserve_all_data_layers=True,depsgraph=dg)
            if not m or not len(m.polygons):ob.to_mesh_clear();continue
            slots=[s.material for s in ob.material_slots]
            assert slots and all(slots)
            for mat in slots:
                if mat.name not in materials:materials[mat.name]=describe(mat)
            matnames=[x.name for x in slots]
            matid=arr(m.loop_triangles,'material_index',1,np.int32)[:,0] if len(matnames)>1 else None
            xyz=arr(m.vertices,'co',3);norm=arr(m.vertices,'normal',3);tri=arr(m.loop_triangles,'vertices',3,np.int32)
            M=np.array(ob.matrix_world,dtype='f')
            if np.linalg.det(M[:3,:3])<0:tri[:,[1,2]]=tri[:,[2,1]]
            n=len(xyz);t=len(tri);nt+=t;total+=n
            if t==0:ob.to_mesh_clear();continue
            entry=dict(index=j,name=obj.name,group=obj.users_collection[0].name,src=obj.type,n=n,t=t,mat=matnames,matrix=M.tolist(),attributes={},offset=f.tell(),count=len(obj.data.splines) if obj.type=='CURVE' else 0)
            entry['center']=(M[:3,:3]@xyz.mean(axis=0)+M[:3,3]).tolist()
            xyz.tofile(f);norm.tofile(f);tri.tofile(f)
            if matid is not None:matid.tofile(f)
            for a in m.attributes:
                if a.name.startswith('.') or a.name=='position' or a.domain!='POINT':continue
                if a.data_type in ('BYTE_COLOR','FLOAT_COLOR'):
                    v=arr(a.data,'color',4)[:,:3]
                elif a.data_type=='FLOAT_VECTOR':
                    v=arr(a.data,'vector',3)
                elif a.name in ('Tilt','VertexWeight','Wear','Patina','Tint','Swash') and a.data_type=='FLOAT':
                    v=arr(a.data,'value',1)
                else:continue
                entry['attributes'][a.name]=[f.tell(),v.shape[1]]
                np.ascontiguousarray(v).tofile(f)
            work.append(entry);ob.to_mesh_clear()
    dump(root/'meta'/('%s.json'%seq),dict(name=r['name'],v=total,t=nt,work=work,materials=materials))
    assert nt==r['faces'],[nt,r['faces']]
    assert hashlib.sha256(src.read_bytes()).hexdigest()==r['hash']
    log(r['name'],nt,'tris',len(materials),'materials',total,'points')
for x in argv:extract(roster[int(x)-1])
