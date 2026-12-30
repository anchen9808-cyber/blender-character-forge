"""Re-light editable Blender materials. Do not alter any surface, pose or key.
All dimensional inputs for occlusion and subsurface are in metres."""
import bpy,numpy as np,math
from collections import defaultdict,Counter
import shadecast as art
def assign(v,c):
    v.default_value=[*np.asarray(c).tolist(),1.]
def attribute(me,name,kind,field,value):
    ar=me.attributes.new(name,kind,'POINT')
    ar.data.foreach_set(field,np.ascontiguousarray(value,'f').ravel())
    assert ar.name==name
def flow(me,co):
    # Every tube is swept through rings. Lengthwise edges share equal steps in
    # the vertex index. Choose the greater increment on both sides of each face.
    num=len(me.polygons);sz=np.empty(num,'i');ofs=np.empty(num,'i')
    me.polygons.foreach_get('loop_total',sz);me.polygons.foreach_get('loop_start',ofs)
    corners=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',corners)
    ids=corners[ofs[sz==4,None]+np.arange(4)]
    ia,ib,ic,id_=ids.T
    order=np.abs(ia-ib)+np.abs(ic-id_)>np.abs(ib-ic)+np.abs(ia-id_)
    u=np.hstack([np.where(order,ia,ib),np.where(order,ic,id_)])
    v=np.hstack([np.where(order,ib,ic),np.where(order,id_,ia)])
    a,b=np.minimum(u,v),np.maximum(u,v)
    vec=co[b]-co[a];vec/=np.maximum(np.linalg.norm(vec,axis=1)[:,None],1.e-8)
    out=np.zeros_like(co)
    np.add.at(out,a,vec);np.add.at(out,b,vec)
    norm=np.linalg.norm(out,axis=1);out[norm<1.e-7]=[0,0,1]
    out/=np.maximum(np.linalg.norm(out,axis=1)[:,None],1.e-8)
    attribute(me,'Groom · 发流','FLOAT_VECTOR','vector',out)
    return out
def retint(me,attr,material,i):
    old=me.color_attributes.get(attr)
    assert old is not None and old.domain=='POINT',(material,me.name,attr)
    # Adding a float/vector layer reallocates CustomData on older Blender releases.
    # Read the enum while the RNA handle still points to the original color layer.
    original_type=str(old.data_type)
    if original_type not in ('FLOAT_COLOR','BYTE_COLOR'):
        raise TypeError(f'{me.name} / {attr}: unexpected color storage {original_type}')
    n=len(me.vertices)
    p=np.empty((n,3),'f');c=np.empty((n,4),'f')
    me.vertices.foreach_get('co',p.ravel())
    old.data.foreach_get('color',c.ravel())
    c[:,:3]=art.paint(c[:,:3],material,i,p,blender=True)
    assert np.isfinite(c).all()
    if attr=='Warmth':
        x,y,z=p.T;nx,nz,wx,wz,_=art.landmarks[str(i)]['nose']
        half=art.bell(x-nx,z-nz,5.63*wx,4.74*wz)
        shine=(.898*half+.102*art.bell(x-nx,z-nz,9.65,7.58))*art.step((-y-21.)/14.)
        attribute(me,'Glaze · 鼻尖','FLOAT','value',shine)
    if attr=='Root to tip':
        flow(me,p)
    orig=me.color_attributes.active_color_index
    label='彩绘 · '+attr
    me.color_attributes.new(name=label,type=original_type,domain='POINT')
    a=me.color_attributes[label]
    a.data.foreach_set('color',np.ascontiguousarray(c,'f').ravel())
    me.color_attributes.active_color_index=orig
    me.update()
    return n
def polish(mat,i,height,attr):
    name=mat.name;g=art.classify(name)
    nt=mat.node_tree;nn=nt.nodes;join=nt.links.new
    bs=next((n for n in nn if n.type=='BSDF_PRINCIPLED'),None)
    if bs is None:return False
    if g=='glint':return True
    base=bs.inputs['Base Color']
    old=base.links[0].from_socket if base.links else None
    orig=np.array(mat.diffuse_color[:3],'f')
    tint=art.paint(orig[None],name,i,metal=bs.inputs['Metallic'].default_value,blender=True)[0]
    assert np.isfinite(tint).all()
    ox,oy=bs.location
    # Make space for the named colour and response controls in the node editor.
    bs.location.x+=1020
    for n in nn:
        if n.type=='OUTPUT_MATERIAL':n.location.x+=1020
    def node(t,label,x=0,y=0,w=178):
        n=nn.new('ShaderNode'+t);n.name=label;n.label=label;n.location=(ox+x,oy+y);n.width=w
        return n
    def put(k,v):
        if bs.inputs.get(k) is not None and not bs.inputs[k].is_linked:bs.inputs[k].default_value=v
    def remap(inp,socket,a,b,label,x,y):
        n=node('MapRange',label,x,y);n.clamp=True
        n.inputs[3].default_value=a;n.inputs[4].default_value=b
        join(inp,n.inputs[0]);join(n.outputs[0],bs.inputs[socket])
    def mix(label,x,y,a=1.,mode='MIX'):
        m=node('MixRGB',label,x,y,196);m.inputs[0].default_value=a;m.blend_type=mode
        return m
    colored=mix('精修着色  ·  0 还原底色',296,45)
    if old: join(old,colored.inputs[1])
    else:assign(colored.inputs[1],np.array(base.default_value[:3]))
    if attr:
        painted=node('VertexColor','彩绘  ·  '+attr,29,-70,215)
        painted.layer_name='彩绘 · '+attr
        join(painted.outputs[0],colored.inputs[2])
    elif old:
        colored.blend_type='MULTIPLY'
        gain=np.clip((tint+.00045)/(orig+.00045),.57,1.86)
        assign(colored.inputs[2],gain)
    else:assign(colored.inputs[2],tint)
    wire=colored.outputs[0]
    mat.diffuse_color=(*tint,mat.diffuse_color[3])
    mat['调色层']='彩绘 · '+attr if attr else '保留原织物与花纹' if old else '精修着色'
    # Short-range occlusion increases separation in fabric folds and the deep
    # underside of the fringe. The mask is kept weak on smooth facial skin.
    occ={'skin':(.034,.376),'ear':(.022,.262),'eyes':(.0085,.334),'hair':(.017,.384),
         'knit':(.013,.456),'felt':(.008,.461),'fabric':(.019,.399),'leather':(.015,.316),
         'rubber':(.019,.31),'brow':(.006,.211)}.get(g)
    if g=='hair' and not attr:occ=None
    if occ:
        radius,am=occ
        ao=node('AmbientOcclusion','邻近阴影  ·  距离',497,284,198)
        ao.inputs['Distance'].default_value=radius*height;ao.samples=8 if g in ('skin','eyes') else 5
        mul=mix('局部层次',764,44,am,'MULTIPLY')
        join(wire,mul.inputs[1]);join(ao.outputs['Color'],mul.inputs[2])
        wire=mul.outputs[0]
    join(wire,base)
    if g=='skin':
        put('Subsurface Weight',.118);put('Subsurface Scale',.00366*height);put('Subsurface Radius',(1.,.44,.22))
        peak=node('Attribute','鼻尖光泽  ·  蒙版',273,-356)
        peak.attribute_name='Glaze · 鼻尖'
        remap(peak.outputs['Fac'],'Roughness',.556,.360,'面颊至鼻尖  ·  粗糙度',702,-293)
        remap(peak.outputs['Fac'],'Specular IOR Level',.216,.318,'局部高光',702,-621)
        coord=node('TexCoord','肌理坐标',28,-743);noise=node('TexNoise','极细肌理',268,-746)
        join(coord.outputs['Object'],noise.inputs['Vector'])
        noise.inputs['Scale'].default_value=3.42;noise.inputs['Detail'].default_value=2.12
        bump=node('Bump','皮肤微表面',506,-979)
        bump.inputs['Strength'].default_value=.105;bump.inputs['Distance'].default_value=.000033
        join(noise.outputs['Fac'],bump.inputs['Height']);join(bump.outputs['Normal'],bs.inputs['Normal'])
    elif g=='ear':
        put('Specular IOR Level',.191);put('Roughness',.586)
    elif g=='eyes':
        put('Roughness',.383);put('Coat Weight',.087);put('Coat Roughness',.221);put('Specular IOR Level',.221)
    elif g=='iris':
        put('Specular IOR Level',.168);put('Roughness',.284);put('Coat Weight',.067)
    elif g=='lip':
        put('Specular IOR Level',.13);put('Roughness',.627)
    elif g=='hair':
        put('Specular IOR Level',.202 if attr else .182)
        put('Roughness',.543 if '胎发' not in name else .641)
        put('Sheen Weight',.023 if attr else .016)
        if attr:
            assert 'Tangent' in bs.inputs
            vector=node('Attribute','束线走向',38,-371)
            vector.attribute_name='Groom · 发流'
            trans=node('VectorTransform','局部至世界',551,-364)
            trans.vector_type='VECTOR';trans.convert_from='OBJECT';trans.convert_to='WORLD'
            join(vector.outputs['Vector'],trans.inputs[0]);join(trans.outputs[0],bs.inputs['Tangent'])
            put('Anisotropic',.646)
            uv=node('TexCoord','发束坐标',40,-780)
            grain=node('TexNoise','发丝反光',304,-780)
            join(uv.outputs['Object'],grain.inputs['Vector'])
            grain.inputs['Scale'].default_value=.241;grain.inputs['Detail'].default_value=2.98
            remap(grain.outputs['Fac'],'Roughness',.421,.64,'哑光与柔光',708,-780)
        if i in (1,4,6,7):
            put('Emission Color',(.0119,.00901,.0101,1.));put('Emission Strength',.245 if attr else .127)
        else:
            put('Emission Color',(.0153,.00938,.00696,1.));put('Emission Strength',.236 if attr else .113)
    elif g in ('knit','felt','fabric') and bs.inputs['Metallic'].default_value<.15:
        if old and bs.inputs.get('Sheen Weight'):
            put('Sheen Weight',min(.332,bs.inputs['Sheen Weight'].default_value*1.065+(.032 if g!='fabric' else .009)))
        if g=='felt':put('Sheen Roughness',.683)
    elif g=='rubber':
        put('Specular IOR Level',.269)
    return True

def dress(asset,i,height):
    use=defaultdict(set);info=Counter()
    for ob in asset.all_objects:
        for slot in ob.material_slots:
            if slot.material:use[slot.material].add(ob)
    for ma,objs in use.items():
        if not ma.node_tree:continue
        nodes=[n for n in ma.node_tree.nodes if n.type=='VERTEX_COLOR']
        attr=next((n.layer_name for n in nodes if n.layer_name in ('Warmth','Sclera','Amber','Root to tip')),None)
        if attr:
            for me in {ob.data for ob in objs}:
                info[attr]+=retint(me,attr,ma.name,i)
        info['materials']+=int(polish(ma,i,height,attr))
    if i<=8:assert all(info[key]>0 for key in ('Root to tip','Warmth','Amber','Sclera')),info
    return dict(info)
