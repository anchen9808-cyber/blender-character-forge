"""Optional, editable finishing tools. Work in the character's own grid and attached coordinates."""
import numpy as np
from math import sin, cos, radians

def guide_from_front(samples, matrix, axis, bottom, px_per_unit, elevation=0., target_z=0.):
    """Map (image x, image y, estimated local depth) to head-local xyz.
    matrix converts head-local to world including scale. The camera is orthographic, from -Y.
    A front view cannot determine depth. Use side/back references for that coordinate.
    """
    pts=np.asarray(samples,dtype=float)
    mat=np.asarray(matrix,dtype=float)
    if mat.shape!=(4,4) or pts.ndim!=2 or pts.shape[1]!=3 or len(pts)<2:
        raise ValueError('Provide a 4 by 4 object matrix and at least two x, y, depth samples')
    if not np.isfinite(mat).all() or not np.isfinite(pts).all() or px_per_unit<=0 or not np.isfinite([axis,bottom,px_per_unit,elevation,target_z]).all():
        raise ValueError('Non-finite data or invalid scale')
    q=radians(elevation)
    proj=np.array([[1.,0.,0.],[0.,sin(q),cos(q)]])@mat[:3,:]
    plane=proj[:,[0,2]]
    if np.linalg.cond(plane)>1.e6:
        raise ValueError('Head is edge-on. Choose another projection or author this guide in 3D.')
    screen=np.column_stack(((pts[:,0]-axis)/px_per_unit,(bottom-pts[:,1])/px_per_unit-target_z*(1.-cos(q))))
    xz=np.linalg.solve(plane,(screen-pts[:,2,None]*proj[:,1]-proj[:,3]).T).T
    return [tuple(row) for row in np.column_stack((xz[:,0],pts[:,2],xz[:,1])).tolist()]

def lock_group(c,rng,g,width,n,spread,phase=0.,twist=0.,*,fly=False,normal=(.12,-1.,.09)):
    """One smooth primary guide plus secondary locks and wisps. Call comb.flush() once per group collection."""
    if len(g)<3 or np.shape(g)!=(len(g),3) or not np.isfinite(g).all():
        raise ValueError('Expected three or more finite 3D samples')
    if n<1 or width<=0 or spread<0 or not np.isfinite([width,spread,phase,twist]).all():
        raise ValueError('Invalid guide dimensions')
    if min(np.linalg.norm(np.diff(g,axis=0),axis=1))<=1.e-7:
        raise ValueError('Remove coincident guide points')
    U=rng.uniform
    for j in range(n):
        t=(j+.41+U(-.39,.35))/n-.5
        e=U(-1.9,1.83)
        trail=[]
        for r,(x,y,z) in enumerate(g):
            u=r/(len(g)-1)
            drift=t*spread*(.8+.5*sin(u*4.+phase))+e*.46*sin(u*8.1+phase)
            drift2=spread*(.7*t+.346*sin(5.4*u+phase+t*.78))*.61
            if fly:
                side=1 if x>0 else -1
                wave=sin(u*13.47+j*.78+phase)
                dx=side*(6.74*t+.83*wave+1.42*e)*u**2
                dz=(9.84*t+2.37*e+1.68*wave)*u**2
                x+=dx;z+=dz
            trail.append((x+drift+.29*sin(2*u+j),y+e*.98+drift2,z+t*spread*.77+e*cos(3.1*u+phase)*.84))
        if j%4==2 or (fly and j%3!=1):
            c.wisp(trail,U(.122,.28),6,1.53)
        else:
            scale=U(.56,1.11) if j<n-1 else U(.35,.66)
            c.lock(trail,width*scale,width*U(.425,.778)*scale,normal,U(-.58,.61)+twist,16,2,1.31,'fall',1.13)

def crossed(mat,strength=.1,*,axes=None,bump_m=.000229):
    """Interlace a fine weft with the existing fabric, preserving the prior normal."""
    if not (0. <= strength <= .4 and 0. < bump_m < .01):
        raise ValueError("Check thread strength and physical thickness")
    if not strength:return mat
    # Low-contrast cross threads above the existing normal and mottled surface.
    if mat.get('Plain weave'):return mat
    from pigment import principled
    g=mat.node_tree;ln=g.links.new
    bs=principled(mat);x,y=bs.location[:]
    if not bs.inputs['Base Color'].links:
        raise ValueError('Connect the current base colour before adding the weave')
    if axes is not None and (np.shape(axes)!=(2,3) or not np.isfinite(axes).all()):
        raise ValueError('Use two finite 3D dot product directions')
    def node(kind,u,v,key):
        a=g.nodes.new('ShaderNode'+kind);a.location=x+u,y+v;a.label=key
        return a
    uv=node('TexCoord',-1510,-729,'布料 · 本地坐标')
    def yarn(vec,h,label):
        a=node('VectorMath',-1282,h,label);a.operation='DOT_PRODUCT'
        ln(uv.outputs['Object'],a.inputs[0]);a.inputs[1].default_value=vec
        b=node('Math',-1051,h,'纱线截面');b.operation='SINE'
        ln(a.outputs['Value'],b.inputs[0]);return b.outputs[0]
    vecs=((5.142,4.755,6.166),(-7.385,3.917,4.885)) if strength>.1 else ((6.1,4.277,-5.221),(-5.47,6.223,-4.697))
    if axes is not None:vecs=axes
    mul=node('Math',-831,-535,'上下压线');mul.operation='MULTIPLY'
    ln(yarn(vecs[0],-574,'顺纹'),mul.inputs[0]);ln(yarn(vecs[1],-856,'逆纹'),mul.inputs[1])
    w=node('Math',-606,-498,'织纹微差');w.operation='MULTIPLY_ADD'
    ln(mul.outputs[0],w.inputs[0]);w.inputs[1].default_value=strength*1.62;w.inputs[2].default_value=1.032
    mix=node('MixRGB',-226,489,'衣面织纹');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.
    ln(bs.inputs['Base Color'].links[0].from_socket,mix.inputs[1]);ln(w.outputs[0],mix.inputs[2]);ln(mix.outputs[0],bs.inputs['Base Color'])
    bn=node('Bump',-316,-417,'经纬浮起')
    bn.inputs['Strength'].default_value=strength;bn.inputs['Distance'].default_value=bump_m
    ln(mul.outputs[0],bn.inputs['Height'])
    if bs.inputs['Normal'].links:ln(bs.inputs['Normal'].links[0].from_socket,bn.inputs['Normal'])
    ln(bn.outputs[0],bs.inputs['Normal'])
    mat['Plain weave']=True
    return mat
