"""Woven patterns in garment-local coordinates. Stripes and checks survive hard turns."""
from pigment import *
def pattern(p,o,title,cols,uv,medium='cotton',role='fabric',offset=.0,tw=.5,**opts):
    # Material coordinate in pattern repeats, carried by the mesh like a UV.
    attr=o.data.attributes.new(name='Repeat',type='FLOAT_VECTOR',domain='POINT')
    tmp=np.zeros((len(o.data.vertices),3),'f')
    tmp[:,0]=uv[0]
    if len(uv)>1:tmp[:,1]=uv[1]
    attr.data.foreach_set('vector',tmp.ravel())
    mat=p.mat(title,cols[0],medium,role=role,**opts)
    if mat.get('Pattern'):return mat
    mat['Pattern']='Repeat'
    g=mat.node_tree;ln=g.links.new
    pin=principled(mat)
    before=pin.inputs['Base Color'].links[0].from_socket
    def node(k,x,y,s):
        n=g.nodes.new('ShaderNode'+k);n.location=x,y;n.label=s
        return n
    at=node('Attribute',-815,954,'跟随面料');at.attribute_name='Repeat'
    parts=node('SeparateXYZ',-611,954,'分经纬线')
    ln(at.outputs[0],parts.inputs[0])
    def mathnode(op,x,y,in1,in2=None,key=''):
        w=node('Math',x,y,key);w.operation=op
        ln(in1,w.inputs[0])
        if in2 is not None:
            if isinstance(in2,(float,int)):w.inputs[1].default_value=in2
            else:ln(in2,w.inputs[1])
        return w.outputs[0]
    def band(a,h):
        w=mathnode('ADD',-424,h,a,offset,'相位')
        q=mathnode('FRACT',-219,h,w,None,'循环')
        return mathnode('LESS_THAN',-18,h,q,tw,'线宽')
    s=band(parts.outputs[0],1154)
    if len(uv)>1:
        r=band(parts.outputs[1],902)
        s=mathnode('ADD',193,1054,s,r,'交叠')
        s=mathnode('MULTIPLY',382,1054,s,.5,'格子')
    ramp=node('ValToRGB',568,914,'纱线颜色')
    pal=ramp.color_ramp
    if len(cols)==3:pal.elements.new(.5)
    for e,code in zip(pal.elements,cols):
        e.color=(*rgb(code),1.)
    ln(s,ramp.inputs[0])
    m=node('MixRGB',327,427,'保留布纹');m.inputs[0].default_value=1.;m.blend_type='DIVIDE'
    ln(before,m.inputs[1]);m.inputs[2].default_value=(*rgb(cols[0]),1.)
    pr=node('MixRGB',894,544,'印染');pr.inputs[0].default_value=1.;pr.blend_type='MULTIPLY'
    ln(m.outputs[0],pr.inputs[1]);ln(ramp.outputs[0],pr.inputs[2])
    pin.location=(1146,469);ln(pr.outputs[0],pin.inputs['Base Color'])
    for q in g.nodes:
        if q.type=='OUTPUT_MATERIAL':q.location=(1504,391)
    return mat

def twill(mat,indigo='37516b',slope=(3.76,3.19,-4.08),strength=.52):
    """Expose a contrasting weft through the diagonal rib. Retain coarse washing AND fine fibre variation."""
    if mat.get('Weft'):return mat
    mat['Weft']=indigo
    g=mat.node_tree;ln=g.links.new
    bs=principled(mat);x,y=bs.location[:]
    old=bs.inputs['Base Color'].links[0].from_socket
    def node(k,u,v,s):
        n=g.nodes.new('ShaderNode'+k);n.location=x+u,y+v;n.label=s
        return n
    pos=node('TexCoord',-848,1023,'布片本地坐标')
    d=node('VectorMath',-625,1037,'斜纹走向');d.operation='DOT_PRODUCT'
    ln(pos.outputs['Object'],d.inputs[0]);d.inputs[1].default_value=slope
    s=node('Math',-396,1037,'纬线间隔');s.operation='SINE'
    if indigo=='3b4656':
        phase=node('Attribute',-676,1449,'缝合斜纹');phase.attribute_name='Weft'
        ln(phase.outputs['Fac'],s.inputs[0])
    else:ln(d.outputs['Value'],s.inputs[0])
    r=node('MapRange',-161,1030,'纱线渐隐');r.clamp=True
    for k,a in [('From Min',-.138),('From Max',.92),('To Min',0.),('To Max',strength)]:r.inputs[k].default_value=a
    ln(s.outputs[0],r.inputs['Value'])
    v=node('MixRGB',18,454,'露出纬线')
    ln(r.outputs[0],v.inputs[0]);ln(old,v.inputs[1]);v.inputs[2].default_value=(*rgb(indigo),1.)
    bs.location.x+=377
    for q in g.nodes:
        if q.type=='OUTPUT_MATERIAL':q.location.x+=377
    ln(v.outputs[0],bs.inputs['Base Color'])
    return mat
def scuff(mat,strength=.3,fleck='e79973',size=1.46):
    """A very few irregular pin-sized marks on the paint. Leave the ground colour in most places."""
    if mat.get('Abrasion'):return mat
    mat['Abrasion']=strength
    g=mat.node_tree;ln=g.links.new
    bs=principled(mat);u,v=bs.location[:]
    def node(k,x,y,s):
        n=g.nodes.new('ShaderNode'+k);n.location=x+u,y+v;n.label=s
        return n
    tex=node('TexCoord',-790,776,'未缩放的表面')
    n=node('TexNoise',-573,776,'轻微使用痕迹')
    ln(tex.outputs['Object'],n.inputs['Vector'])
    n.inputs['Scale'].default_value=size;n.inputs['Detail'].default_value=1.31
    r=node('MapRange',-332,769,'细小磨损');r.clamp=True
    for k,a in [('From Min',.706),('From Max',.833),('To Min',0.),('To Max',strength)]:r.inputs[k].default_value=a
    ln(n.outputs[0],r.inputs[0])
    tint=node('MixRGB',-74,607,'底层与痕迹')
    ln(r.outputs[0],tint.inputs[0]);tint.inputs[2].default_value=(*rgb(fleck),1.)
    if bs.inputs['Base Color'].is_linked:
        ln(bs.inputs['Base Color'].links[0].from_socket,tint.inputs[1])
    else:tint.inputs[1].default_value=bs.inputs['Base Color'].default_value[:]
    bs.location.x+=340
    for q in g.nodes:
        if q.type=='OUTPUT_MATERIAL':q.location.x+=340
    ln(tint.outputs[0],bs.inputs['Base Color'])
    return mat
