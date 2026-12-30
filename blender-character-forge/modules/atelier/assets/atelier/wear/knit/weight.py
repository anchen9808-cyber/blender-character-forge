"""Compression of the wool beneath the satchel strap.
A low-resolution smooth field displaces base cloth, braids and raised fibres together.
"""
import numpy as np
def soft(x):
    x=np.clip(x,0,1)
    return x*x*(3.-2.*x)
def cushion(b):
    if not hasattr(b,'sling'):return
    l=b.sling
    org=np.array([-59.,-64.,184.])
    stride=1.14
    ds=np.zeros((143,115,151,3),'f')
    wt=np.zeros(ds.shape[:-1],'f')
    for j in range(0,len(l.p),3):
        pos=l.p[j];s=l.ts[j]
        if pos[0]>55. or s<12.:continue
        g=np.rint((pos-org)/stride).astype(int)
        lo=np.maximum(g-14,0);hi=np.minimum(g+15,wt.shape)
        slices=tuple(slice(i,h) for i,h in zip(lo,hi))
        xyz=np.stack(np.meshgrid(*(np.arange(i,h)*stride for i,h in zip(lo,hi)),indexing='ij'),axis=-1)+org-pos
        N=l.N[j];U=l.U[j];T=np.cross(N,U)
        x,y,z=xyz@U,xyz@T,xyz@N
        r=np.exp(-.5*(y/1.63)**2)
        mid=soft((12.11-np.abs(x))/5.41)*soft((10.21-z)/4.31)*soft((z+9.41)/3.41)
        mid*=soft((56.11-pos[0])/10.21)*soft((s-11.17)/4.73)
        delta=mid*np.logaddexp(.0,1.7*(z+2.54+.317*(x/5.71)**2))/1.7
        ds[slices]-=(delta*r)[...,None]*N
        wt[slices]+=r
    ds/=np.maximum(.056,wt)[...,None]
    def press(pts):
        loc=(pts-org)/stride
        i=np.floor(loc).astype(int)
        ok=((i>=0)&(i<np.asarray(wt.shape)-1)).all(axis=-1)
        if not ok.any():return pts
        p=i[ok];f=loc[ok]-p
        out=np.zeros_like(f)
        for xx in range(2):
            for yy in range(2):
                for zz in range(2):
                    x,y,z=(p+[xx,yy,zz]).T
                    a=np.where([xx,yy,zz],f,1.-f)
                    out+=ds[x,y,z]*np.prod(a,axis=1,keepdims=True)
        pts[ok]+=out
        return pts

    import bpy
    bpy.context.view_layer.update()
    for ob in b.s.asset.all_objects:
        if ob.users_collection[0].name[:2] not in ('10','11','12','13','25'):continue
        if ob.type not in ('MESH','CURVE'):continue
        raw=ob.data
        # Cloth is generated in root space. Local button and rivet pivots are rigid.
        if ob.location.length>.001:continue
        if ob.type=='MESH':
            v=np.empty((len(raw.vertices),3),'f')
            raw.vertices.foreach_get('co',v.ravel())
            raw.vertices.foreach_set('co',press(v).ravel())
            raw.update()
        elif ob.type=='CURVE':
            spans=[len(q.points) for q in raw.splines]
            flat=np.zeros((sum(spans),4),'f');i=0
            for s,n in zip(raw.splines,spans):
                if not n:continue
                s.points.foreach_get('co',flat[i:i+n].ravel());i+=n
            flat[:,:3]=press(flat[:,:3].copy());i=0
            for s,n in zip(raw.splines,spans):
                if not n:continue
                s.points.foreach_set('co',flat[i:i+n].ravel());i+=n
