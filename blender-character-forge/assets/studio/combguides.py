"""Recover the longitudinal axis for each swept Blender hair lock at both display levels.
Matching uses unrounded source vertex coordinates. No point or face is changed."""
from pathlib import Path
import json,numpy as np,os,sys,time
from proxy import fromraw,root,unit
dest=Path(os.environ['BF_LOOK'])/'flow'
def key(q):
    x,y,z=np.ascontiguousarray(q,'f').view('u4').astype('u8').T
    return x*56045301^y*232131^z*19039653
def tubes(p,tri):
    # Blender loop triangles of paired quad faces use two adjacent rings,
    # including at the roll-over seam. Thin polygon caps are excluded.
    t=tri[:2*(len(tri)//2)]
    aa=np.sort(np.hstack([t[::2],t[1::2]]),axis=1)
    ia=aa[:,0];ib=np.where(aa[:,1]!=ia,aa[:,1],aa[:,2])
    id_=aa[:,-1];ic=np.where(aa[:,-2]!=id_,aa[:,-2],aa[:,-3])
    fit=(ic-ia==id_-ib)&(ic-ia>3)&(ib>ia)&(ic>ib)&((ib-ia==1)|(ic-ib==1))
    a=np.r_[ia[fit],ib[fit]];b=np.r_[ic[fit],id_[fit]]
    ds=unit(p[b]-p[a]);res=np.zeros_like(p)
    np.add.at(res,a,ds);np.add.at(res,b,ds)
    valid=np.linalg.norm(res,axis=1)>1.e-7
    if not valid.all():
        ids=np.where(valid)[0];res[~valid]=res[ids[np.clip(np.searchsorted(ids,np.where(~valid)[0]),0,len(ids)-1)]]
    return unit(res),np.count_nonzero(~valid)
def gather(i):
    start=time.time();meta=json.loads((root/f'meta/{i}.json').read_text(encoding='utf8'))
    raw=np.memmap(root/f'raw/{i}.bin',mode='r',dtype='u1');pt=[];dirs=[];bad=0
    for e in meta['work']:
        if '发束  ·  根梢渐色' not in e['mat'][0]:continue
        p,n,q,t,mi,a=fromraw(raw,e);d,missing=tubes(p,t);bad+=missing
        pt.append(q);dirs.append(d)
    if not pt:return
    allq=np.vstack(pt);keys=key(allq);order=np.argsort(keys);lookup=keys[order];d=np.vstack(dirs)
    assert bad/len(keys)<.023,(bad,len(keys))
    dest.mkdir(parents=True,exist_ok=True)
    for tag in ('fine',):
        g=np.load(root/f'blocks/{tag}/{i}.npz')
        idx=next(j for j,n in enumerate(g['names']) if '发束  ·  根梢渐色' in n)
        v=g[f'v{idx}'];q=v[:,6:9]
        m=order[np.searchsorted(lookup,key(q))]
        assert np.array_equal(allq[m],q)
        axis=d[m]
        axis=unit(axis-.78*(axis*v[:,3:6]).sum(1)[:,None]*v[:,3:6])
        # World space Z up to glTF Y up.
        vec=axis[:,[0,2,1]]*np.array([1.,1.,-1.],'f')
        np.save(dest/f'{i}-{tag}.npy',np.ascontiguousarray(vec,'f'))
        print(i,tag,len(m),'of',len(allq),'missing',bad,'error',np.round(np.percentile(abs((axis*v[:,3:6]).sum(1)),[50,98]),3).tolist(),round(time.time()-start,2),flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):gather(i)
