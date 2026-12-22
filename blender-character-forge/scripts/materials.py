"""Portable look development using local coordinates, linear RGB and procedural fibers."""
import math
import studio_utils as st
from geometry import smooth,saturate,bump


def mix(a,b,t):
    a,b=st.linear(a),st.linear(b)
    t=saturate(t)
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def tint(base,zones,*,mask=None):
    """Return paint(x,y,z) for a mesh with attribute='Albedo'.
    zones: (x,z,width,height,color,weight) in local units. mask(x,y,z) in [0,1].
    """
    root=st.linear(base)
    data=[(x,z,w,h,st.linear(col),amount) for x,z,w,h,col,amount in zones]
    st.need(all(min(w,h)>0 and 0<=amount<=1 for _,_,w,h,_,amount in data),"Check tint radii and weights")
    def paint(x,y,z):
        value=root
        k=saturate(mask(x,y,z)) if mask else 1.
        if k:
            for u,v,w,h,col,amp in data:
                if abs(x-u)>5*w or abs(z-v)>5*h: continue
                a=amp*k*bump(x,z,u,v,w,h)
                value=tuple(f+(g-f)*a for f,g in zip(value,col))
        return value
    return paint


def painted(s,key,*,kind="skin",**kwargs):
    """Use only on meshes with the corresponding vertex color layer."""
    return s.material(key,kind,attribute="Albedo",**kwargs)


def grade(mat,*,saturation=1.,gain=1.):
    """Preserve an upstream vertex color or texture. Change the selected material only."""
    st.need(0<=saturation<=2 and 0<=gain<=5,"Invalid color grade")
    tree=mat.node_tree
    dst=st.principled(mat).inputs["Base Color"]
    node=tree.nodes.new("ShaderNodeHueSaturation")
    node.location=(-235,140)
    node.inputs["Saturation"].default_value=saturation
    node.inputs["Value"].default_value=gain
    if dst.is_linked:
        tree.links.new(dst.links[0].from_socket,node.inputs["Color"])
    else:
        node.inputs["Color"].default_value=dst.default_value
    tree.links.new(node.outputs[0],dst)
    return mat


def weave(mat,*,pitch,amplitude=.07,depth=None,contrast=.055,anisotropy=(1.,1.,1.)):
    """Procedural thread-scale undulation. Pitch/depth in object units before ROOT scaling.
    Use different materials if two objects have different coordinate scales.
    Chain any previous color and bump inputs, keeping preexisting artwork.
    """
    st.need(pitch>0 and 0<=amplitude<=1 and 0<=contrast<=.75 and min(anisotropy)>0,"Weave settings")
    tree=mat.node_tree
    p=st.principled(mat)
    def add(kind,x,y):
        n=tree.nodes.new("ShaderNode"+kind)
        n.location=(x,y)
        return n
    def link(out,port):
        tree.links.new(out,port)
    tc=add("TexCoord",-1450,-320)
    axis=add("VectorMath",-1230,-320)
    axis.operation="MULTIPLY"
    link(tc.outputs["Object"],axis.inputs[0])
    axis.inputs[1].default_value=anisotropy
    noise=add("TexNoise",-1000,-480)
    noise.inputs["Scale"].default_value=1./pitch
    noise.inputs["Detail"].default_value=2.
    link(axis.outputs[0],noise.inputs["Vector"])
    waves=[]
    for i,direction in enumerate(("X","Z")):
        n=add("TexWave",-1010,-850-350*i)
        n.wave_type="BANDS"
        n.bands_direction=direction
        n.wave_profile="SIN"
        n.inputs["Scale"].default_value=math.tau/(20.*pitch)
        n.inputs["Distortion"].default_value=.51
        link(axis.outputs[0],n.inputs["Vector"])
        waves.append(n.outputs["Fac"])
    cross=add("Math",-700,-830)
    cross.operation="MULTIPLY"
    link(waves[0],cross.inputs[0])
    link(waves[1],cross.inputs[1])
    tex=add("MixRGB",-510,-640)
    tex.inputs[0].default_value=.63
    link(cross.outputs[0],tex.inputs[1])
    link(noise.outputs["Fac"],tex.inputs[2])
    bump_node=add("Bump",-220,-430)
    bump_node.inputs["Strength"].default_value=amplitude
    bump_node.inputs["Distance"].default_value=depth if depth is not None else .17*pitch
    link(tex.outputs[0],bump_node.inputs["Height"])
    if p.inputs["Normal"].is_linked:
        link(p.inputs["Normal"].links[0].from_socket,bump_node.inputs["Normal"])
    link(bump_node.outputs[0],p.inputs["Normal"])
    if contrast:
        mult=add("MixRGB",-260,-190)
        mult.blend_type="MULTIPLY"
        mult.inputs[0].default_value=contrast
        col=p.inputs["Base Color"]
        if col.is_linked:link(col.links[0].from_socket,mult.inputs[1])
        else:mult.inputs[1].default_value=col.default_value
        link(tex.outputs[0],mult.inputs[2])
        link(mult.outputs[0],col)
    return mat


def fibers(s,key,*,base=None,ratios=(.72,1.,1.18),roughness=.5,gleam=.08):
    """Related PBR materials. Select paths per lock, avoiding one material per strand."""
    color=st.linear(base if base is not None else s.ctx.palette[key])
    result=[]
    for i,r in enumerate(ratios):
        st.need(r>0,"Color ratio")
        mat=s.material(key+"."+str(i),"hair",color=tuple(min(1.,c*r) for c in color),
                       rough=roughness,sheen=gleam)
        result.append(mat)
    return result
