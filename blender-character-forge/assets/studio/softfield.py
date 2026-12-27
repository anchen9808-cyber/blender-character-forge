"""Two independent Blender light passes in the vertex order of each display LOD.
A filter in the character's physical coordinates removes the skin discontinuities where
the separate eyelid and cheek meshes meet. Pigment, freckles and geometry are never blurred."""
import os,time,sys,json,numpy as np
from pathlib import Path
from itertools import product
root=Path(os.environ['BF_WORK']);ld=Path(os.environ['BF_LOOK'])
def soften(arr,tri,ratio):
    n=len(arr);a=tri.ravel();b=tri[:,[1,2,0]].ravel();c=tri[:,[2,0,1]].ravel()
    w=ratio*.5/np.maximum(1,np.bincount(a,minlength=n))
    v=[]
    for x in arr.T:
        v.append(x*(1.-ratio)+w*np.bincount(a,weights=x[b]+x[c],minlength=n))
    return np.array(v,'f').T.copy()
def smooth_volume(p,payload,step=.00296):
    q=(p-p.min(axis=0))/step+6
    sub=np.floor(q).astype(int);frac=q-sub
    shape=tuple((sub.max(axis=0)+8).tolist())
    channels=np.column_stack((payload,np.ones(len(q))))
    def ix(a):return np.ravel_multi_index(a.T,shape)
    neighbours=[]
    for offs in product([0,1],repeat=3):
        w=np.prod(np.where(np.array(offs),frac,1.-frac),axis=1)
        neighbours.append((ix(sub+offs),w))
    samples=[]
    for ch in (0,1):
        wt=(.021+np.clip((payload[:,0] if ch==0 else payload[:,1])/.37,0.,1.))
        count=int(np.prod(shape));a=np.zeros((2,count),'f')
        for k,w in neighbours:
            weights=wt*w
            np.add.at(a[0],k,weights*payload[:,ch])
            np.add.at(a[1],k,weights)
        a=a.reshape((2,)+shape)
        steps=np.arange(-4,5)
        kernel=np.exp(-steps**2/(2.6 if ch==0 else 1.73)).astype('f');kernel/=kernel.sum()
        for axis in [1,2,3]:
            b=np.zeros_like(a)
            for ofs,k in zip(steps,kernel):b+=k*np.roll(a,int(ofs),axis)
            a=b
        a=a.reshape(2,count)
        interp=sum(a[:,k]*w for k,w in neighbours)
        soft=interp[0]/np.maximum(interp[1],1.e-8)
        factor=.946 if ch==0 else .862
        samples.append(payload[:,ch]*(1.-factor)+factor*soft)
    return np.stack(samples,1)
def process(i,tag,light):
    start=time.perf_counter()
    d=np.load(root/'blocks'/tag/f'{i}.npz')
    raw=np.load(ld/'bounce'/light/f'{i}.npz');assert np.array_equal(d['names'],raw['names'])
    arr={'names':d['names']}
    stats={}
    for j,name in enumerate(d['names']):
        tr=d['t%d'%j];v=d['v%d'%j];f=raw['l%d'%j]
        assert len(v)==len(f)
        face='面部' in name
        thin=any(k in name for k in ('单丝','细眉','针目','纤维','眉形','绒线'))
        eye=any(k in name for k in ('眼白','虹膜','瞳孔','瞳光','眼缘'))
        r=[.39,.32] if not thin else [.224,.194]
        if eye:r=[.49,.43,.4]
        if face:r=[.4,.33,.30]
        if '发束' in name:r=[.31,.21]
        for ratio in r:f=soften(f,tr,ratio)
        if face:f=smooth_volume(v[:,:3],f)
        if '眼白' in name:f=soften(f,tr,.27)
        q=np.clip(f,[0.,0.],[3.28,1.])
        assert np.isfinite(q).all()
        arr[f'l{j}']=q.astype('f')
        stats[name]=np.round(np.percentile(q,[10,25,50,70,90,99],axis=0),3).tolist()
    dst=ld/'bounce'/('smooth'+light);dst.mkdir(parents=True,exist_ok=True)
    np.savez(dst/f'{i}.npz',**arr)
    (dst/f'{i}.json').write_text(json.dumps(stats,ensure_ascii=False),encoding='utf8')
    print('Filter',i,tag,round(time.perf_counter()-start,3),'seconds',flush=True)
if __name__=='__main__':
    tag,light,*items=sys.argv[1:]
    for num in map(int,items):process(num,tag,light)
