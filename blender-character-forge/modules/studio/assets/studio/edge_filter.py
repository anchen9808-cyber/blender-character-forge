"""View-only mesh reduction with independent edge pairs and protected silhouettes."""
import numpy as np

def lod(p,t,features,weights,target,error):
    # Keep complete sub-mesh boundaries and colour attributes. No vertex moves are written back.
    if len(t)<=target:return t,0.
    f=np.ascontiguousarray(features,dtype='f')*np.asarray(weights,dtype='f')
    start=len(t);n=len(p)
    # Evaluate each connected edge once per round, selecting disjoint low-cost pairs.
    key=(t[:,[0,1,2]].astype(np.int64)*n + t[:,[1,2,0]]).reshape(-1)
    lo=key//n;hi=key%n
    pair,cnt=np.unique(np.minimum(lo,hi)*n+np.maximum(lo,hi),return_counts=True)
    a=(pair//n).astype('i');b=(pair%n).astype('i')
    protected=np.zeros(n,bool)
    protected[a[cnt!=2]]=True;protected[b[cnt!=2]]=True
    protected[p.argmin(0)]=True;protected[p.argmax(0)]=True
    # Continue with original indices to retain UVs and flow guides.
    maps=np.arange(n,dtype='i')
    last=0.
    for it in range(13):
        if len(t)<=target*1.022:break
        if it:
            # Directed cycles supply both orientations on interior edges.
            x=t[:,[0,1,2]].reshape(-1);y=t[:,[1,2,0]].reshape(-1)
            sel=x<y
            a=x[sel];b=y[sel]
        if not len(a):break
        v=p[a]-p[b]
        feat=f[a]-f[b]
        score=np.einsum('ij,ij->i',v,v)+np.einsum('ij,ij->i',feat,feat)
        if features.shape[1]>=3:
            d=np.einsum('ij,ij->i',features[a,:3],features[b,:3])
            score*=1.+8.*np.clip(1.-d,0.,2.)
        score[protected[a]&protected[b]]=np.inf
        # Resolve ties deterministically without floating-point comparisons between processes.
        ids=np.arange(len(a),dtype=np.uint64)
        order=(score.astype('f').view('u4').astype(np.uint64)<<32)+ids
        rank=np.full(n,np.iinfo(np.uint64).max,dtype=np.uint64)
        np.minimum.at(rank,a,order);np.minimum.at(rank,b,order)
        picks=np.flatnonzero((rank[a]==order)&(rank[b]==order)&np.isfinite(score))
        if not len(picks):break
        count=max(1,(len(t)-target)//2)
        if len(picks)>count:picks=picks[np.argpartition(score[picks],count-1)[:count]]
        l=a[picks];r=b[picks]
        flip=protected[l]|((~protected[r])&(((l+r+it)&1)==0))
        src=np.where(flip,r,l);dst=np.where(flip,l,r)
        # Reject folds and inverted faces. Interpolate no colours across a seam.
        maps[src]=dst
        changed=maps[t];u,v,w=changed.T
        keep=(u!=v)&(v!=w)&(u!=w)
        test=keep&np.any(changed!=t,axis=1)
        def normals(rings):
            A=p[rings[:,0]]
            return np.cross(p[rings[:,1]]-A,p[rings[:,2]]-A)
        old=normals(t[test]);new=normals(changed[test])
        bad=np.einsum('ij,ij->i',old,new)<.008*np.einsum('ij,ij->i',old,old)
        if bad.any():
            no=t[test][bad].ravel()
            maps[no]=no
            changed=maps[t];u,v,w=changed.T
            keep=(u!=v)&(v!=w)&(u!=w)
        maps[src]=src
        if keep.all():break
        last=max(last,float(np.sqrt(score[picks].max())))
        t=changed[keep]
    return t,last

