"""Object-space shaders and editable, head-local pigment. Blender 5.2 / Cycles.
The graphs work at arbitrary camera angles and contain no external image paths.
"""
import bpy,math,numpy as np
from studio_utils import pbr,principled,linear
import re
def rgb(c):return np.array(linear(c),dtype=float)
def tint(a,b,w):
    w=np.clip(w,0,1)[...,None]
    return a*(1.-w)+b*w
def coords(o):
    p=np.empty((len(o.data.vertices),3),'f')
    o.data.vertices.foreach_get('co',p.ravel())
    return p.astype(float)
def layer(o,a,name='Pigment',fmt='FLOAT_COLOR'):
    att=o.data.color_attributes.get(name)
    if not att:att=o.data.color_attributes.new(name,fmt,'POINT')
    rgba=np.ones((len(a),4),'f')
    rgba[:,:3]=np.clip(a,0.,1.)
    att.data.foreach_set('color',rgba.ravel())
    return att
def unit(a):
    a=np.clip(a,0,1);return a*a*(3-2*a)
def sample(num,offset=0):
    return np.random.default_rng((offset+2459+sum((j+1)*ord(c) for j,c in enumerate(num)))%12335235)
# medium, material preset, roughness, specular, sheen, frequency in local drawing space, bump, patch contrast
media={
'fluff':('knit',.839,.24,.22,2.36,.42,.41),
'mohair':('knit',.74,.201,.208,2.63,.34,.29),
'canvas':('denim',.752,.24,.123,1.67,.186,.224),
'cotton':('knit',.785,.237,.078,1.716,.137,.139),
'suede':('rubber',.721,.237,.128,1.181,.241,.202),
'wool':('knit',.793,.253,.133,1.375,.285,.224),
'jersey':('denim',.771,.246,.118,1.468,.258,.144),
'denim':('denim',.774,.245,.09,1.312,.237,.329),
'felt':('knit',.84,.209,.162,1.9,.309,.237),
'nylon':('rubber',.518,.339,.044,1.378,.196,.17),
'leather':('rubber',.493,.315,.04,1.288,.215,.22),
'gum':('rubber',.611,.257,.024,1.381,.182,.194),
'cord':('knit',.703,.208,.078,1.26,.207,.168),
'powder':('skin',.792,.31,.083,1.54,.238,.091),
'brass':('brass',.323,.41,0.,1.83,.061,.107),
'steel':('brass',.272,.46,0.,2.31,.049,.059),
}
class Paint:
    def __init__(self,b):
        self.b=b;self.cache={}
    def mat(self,title,hexcol,medium='vinyl',*,role=None,**opts):
        key=(title,hexcol,medium,role,tuple(sorted(opts.items())))
        if key in self.cache:return self.cache[key]
        wax=medium in media
        if wax:
            mat,r,sp,sh,freq,relief,powr=media[medium]
            for attr,val in [('rough',r),('spec',sp),('sheen',sh)]:opts.setdefault(attr,val)
            if medium=='powder':opts['sss']=.15
            if medium=='steel':opts.setdefault('metal',.87)
        else:mat=medium
        from dye import paint_chip
        original=hexcol
        hexcol=paint_chip(self.b,title,hexcol,medium)
        ma=pbr(title,mat,hexcol,scale=self.b.ctx.height,role=role,**opts)
        if hexcol!=original:
            ma["Pattern base"]=original
            ma["Measured swatch"]=hexcol
        self.cache[key]=ma
        if not wax:return ma
        shad=principled(ma)
        if medium=='powder':shad.inputs['Subsurface Scale'].default_value=.0015
        graph=ma.node_tree;ln=graph.links.new
        shad.location=(330,225)
        for q in graph.nodes:
            if q.type=='OUTPUT_MATERIAL':q.location=(680,225)
        def node(kind,x,y,label):
            z=graph.nodes.new('ShaderNode'+kind)
            z.location=(x,y);z.label=label
            return z
        tex=node('TexCoord',-1280,88,'跟随物体坐标')
        def noise(x,y,scale,count,w,lab):
            z=node('TexNoise',x,y,lab)
            ln(tex.outputs['Object'],z.inputs['Vector'])
            z.inputs['Scale'].default_value=scale
            z.inputs['Detail'].default_value=count
            z.inputs['Roughness'].default_value=w
            return z.outputs[0]
        s=noise(-971,452,.127 if medium not in ('fluff','mohair') else .391,3.914,.657,'色纤维分布')
        f=noise(-971,77,freq,2.646,.59,'表面细纹')
        h=f
        if medium in ('jersey','denim','canvas','cotton','wool','nylon','cord'):
            # warp and weft are close in period, with twill diagonal projected in object space
            val=node('VectorMath',-965,-362,'斜纹方向')
            val.operation='DOT_PRODUCT'
            ln(tex.outputs['Object'],val.inputs[0])
            val.inputs[1].default_value=(6.91,5.21,6.295) if medium=='denim' else (5.284,-3.446,9.34)
            if medium=='wool' or medium=='cord':val.inputs[1].default_value=(7.427,-5.214,1.05)
            sin=node('Math',-762,-362,'经纱');sin.operation='SINE';ln(val.outputs[1],sin.inputs[0])
            knit=node('Math',-547,-312,'经纬交织');knit.operation='MULTIPLY_ADD'
            ln(sin.outputs[0],knit.inputs[0]);knit.inputs[1].default_value=.066 if medium!='denim' else .127
            ln(f,knit.inputs[2])
            h=knit.outputs[0]
        fl=node('MixRGB',-688,281,'斑驳与绒面')
        fl.inputs[0].default_value=.525 if medium!='fluff' else .334
        ln(s,fl.inputs[1]);ln(f,fl.inputs[2])
        ramp=node('ValToRGB',-427,399,'固有色  /  纤维深浅')
        ramp.width=240;rp=ramp.color_ramp;rp.interpolation='EASE'
        for el,u,k in zip(rp.elements,(.235,.765),(1-powr,1+powr)):
            el.position=u;el.color=(*np.minimum(1.,rgb(hexcol)*k),1.)
        ln(fl.outputs[0],ramp.inputs[0])
        bc=node('MixRGB',-62,418,'织物上色量');bc.inputs[0].default_value=1.
        bc.inputs[1].default_value=(*rgb(hexcol),1.)
        ln(ramp.outputs[0],bc.inputs[2]);ln(bc.outputs[0],shad.inputs['Base Color'])
        bp=node('Bump',-64,-62,'微表面')
        bp.inputs['Strength'].default_value=relief
        bp.inputs['Distance'].default_value=.000285 if medium not in ('fluff','mohair','wool') else .00061
        ln(h,bp.inputs['Height']);ln(bp.outputs[0],shad.inputs['Normal'])
        return ma
    def wash(self,title,col,method,role,field='Pigment',**kw):
        ma=self.mat(title,col,method,role=role,attribute=field,**kw)
        if not ma.get('Surface tint'):
            gr=ma.node_tree;p=principled(ma)
            tint=gr.nodes.new('ShaderNodeMixRGB')
            tint.label='绘色强度  /  0 为底色';tint.location=(-353,249)
            tint.inputs[0].default_value=1.
            tint.inputs[1].default_value=(*rgb(col),1.)
            vc=next(q for q in gr.nodes if q.type=='VERTEX_COLOR')
            gr.links.new(vc.outputs[0],tint.inputs[2]);gr.links.new(tint.outputs[0],p.inputs['Base Color'])
            ma['Surface tint']=field
        return ma
    def use(self,o,slot,title,col,medium='vinyl',**ops):
        slot.material=self.mat(title,col,medium,role=slot.material.get('clay_role','body'),**ops)
def visit(b,func):
    p=Paint(b)
    for o in list(b.s.asset.all_objects):
        if o.type not in ('CURVE','MESH'):continue
        group=o.users_collection[0].name
        ix=int(group[:2]) if group[:2].isnumeric() else -1
        for j,slot in enumerate(list(o.material_slots)):
            if slot.material.get("forge_painted"):continue
            orig=slot.material.name.split(' | ')[-1]
            label=re.sub(r'(?:[.]L|[.]R|[.]\d{3})+$','',o.name)
            spec=func(p,o,slot,ix,label,orig,j)
            if spec is None:continue
            if spec is False:raise ValueError('Missing assignment: '+o.name)
            if isinstance(spec,bpy.types.Material):slot.material=spec
            else:
                title,code,medium,*opts=spec
                p.use(o,slot,title,code,medium,**(opts[0] if opts else {}))
    return p

def washout(p,o,title,col,faded,factor,medium='denim',role='fabric',field='Wear',**opts):
    """Paint a second, worn colour into an existing woven shader. Preserve the weave at every value."""
    fac=np.clip(factor,0.,1.)
    layer(o,np.repeat(fac[:,None],3,axis=1),field,'BYTE_COLOR')
    ma=p.mat(title,col,medium,role=role,**opts)
    if not ma.get('Worn edges'):
        gr=ma.node_tree;pr=principled(ma)
        old=pr.inputs['Base Color'].links[0].from_socket
        def node(kind,x,y,label):
            q=gr.nodes.new('ShaderNode'+kind);q.label=label;q.location=(x,y);return q
        pr.location.x+=530
        for g in gr.nodes:
            if g.type=='OUTPUT_MATERIAL':g.location.x+=530
        color=node('VertexColor',115,730,'手绘磨色量');color.layer_name=field
        multiply=node('MixRGB',263,408,'织物泛白');multiply.blend_type='MULTIPLY'
        multiply.inputs[0].default_value=1.
        wear=rgb(faded)/np.maximum(.00001,rgb(col))
        if ma.get("Measured swatch"):
            # Keep abrasion lighter, without transferring an unrelated dye into the new cloth.
            wear=np.repeat(np.clip(wear.mean(),.75,1.75),3)
        multiply.inputs[2].default_value=(*wear,1.)
        gr.links.new(old,multiply.inputs[1])
        mix=node('MixRGB',564,625,'保留斜纹')
        gr.links.new(color.outputs[0],mix.inputs[0])
        gr.links.new(old,mix.inputs[1]);gr.links.new(multiply.outputs[0],mix.inputs[2])
        gr.links.new(mix.outputs[0],pr.inputs['Base Color'])
        ma['Worn edges']=field
    return ma
