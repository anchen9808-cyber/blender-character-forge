"""Derive web buffers from the original evaluated surfaces and artist pigment layers."""
import os,sys,time,json,math,collections
from pathlib import Path
import numpy as np
from edge_filter import lod
root=Path(os.environ['BF_WORK'])
t0=time.time()
def log(*a):print('%.2fs'%(time.time()-t0),*a,flush=True)
quality=float(os.getenv('F_QUALITY','1'))
tag=os.getenv('F_TAG','base')

def fs(v):return np.ascontiguousarray(v,'f')
def unit(v):return fs(v/np.maximum(1.e-20,np.linalg.norm(v,axis=1,keepdims=True)))
def fromraw(raw,entry):
    n=entry['n'];t=entry['t'];st=entry['offset'];multi=len(entry['mat'])>1
    def view(ct,d,off,kind='f'):return np.ndarray((ct,d),kind,raw,off)
    q=view(n,3,st);m=np.array(entry['matrix'],'f')
    p=fs(q@m[:3,:3].T+m[:3,3])
    norm=unit(view(n,3,st+12*n)@np.linalg.inv(m[:3,:3]))
    tri=view(t,3,st+24*n,'i')
    matid=view(t,1,st+24*n+12*t,'i')[:,0] if multi else None
    attrs={k:view(n,d,off) for k,(off,d) in entry['attributes'].items()}
    return p,norm,q,tri,matid,attrs
def strand_type(e):
    title=e['mat'][0];label=e['name'].lower()
    if '单丝' in title:
        return 'wisps' if any(k in label for k in ('flyaway','stray','rogue','wisps')) else 'strands'
    if e['src']=='CURVE' and e['count']>290 and any(k in label for k in ['fleece','fuzz','fleck','fibre','slub','loose end','pile','lint']):return 'fuzz'
    return ''
def sparse_curves(e,mode,pos,norm,q,tr,mid,rng,idx):
    # Keep connected four-sided taper rings. Eliminate complete, repeated fibres instead of broken segments.
    n=e['n'];c=e['count'];skip=2*c*4;fc=2*c*2
    if not c or n%4 or len(tr)<=fc or (n-skip-4*c)*2+fc!=len(tr):return
    body=tr[fc:]
    if body.min()!=skip:return
    a=np.bincount(body.min(1),minlength=n)-np.bincount(body.max(1),minlength=n)
    end=np.flatnonzero(a[skip:].cumsum()==0)+skip+1
    if len(end)!=c or (end%4).any():return
    sizes=np.diff(np.r_[skip,end])//4
    if min(sizes)<2:return
    ids=np.r_[skip,end[:-1]]
    if mode=='wisps':
        chance=.645;stride=2.22
    elif mode=='strands':
        chance=min(.48,265000./max(300000,idx)*2.92)
        stride=2.76
        if any(k in e['name'].lower() for k in ('front','fringe','bangs','curl','locks','bang','braid')):chance*=1.19
    else:
        chance=min(.23,86500./max(100000,idx)*1.21)
        stride=1.62
    chance=min(1.,chance*quality**.74);stride=max(1,stride/(quality**.25))
    keep=rng.random(c)<chance
    keep[0]=True
    if mode=='wisps' or mode=='strands':
        extrema=np.r_[pos.argmin(axis=0),pos.argmax(axis=0)]
        for vert in extrema:
            if vert<skip:keep[vert//8]=True
            else:keep[min(c-1,np.searchsorted(end,vert,side='right'))]=True
    # The caps of minute strands cover sub-pixel areas. Their original rings remain.
    sel=np.flatnonzero(keep);lens=sizes[sel];starts=ids[sel]
    edges=np.maximum(2,np.rint((lens-1)/stride).astype('i'))
    edges=np.minimum(edges,lens-1)
    rcount=edges+1
    after=np.cumsum(rcount);offsets=after-rcount
    kinds=np.repeat(np.arange(len(sel)),rcount)
    ring=np.arange(after[-1])-offsets[kinds]
    original=starts[kinds]+np.rint(ring*(lens[kinds]-1)/edges[kinds]).astype('i')*4
    take=(original[:,None]+np.arange(4)).ravel()
    valid=ring<edges[kinds]
    rows=np.arange(after[-1])[valid]
    a=(4*rows[:,None]+np.arange(4)).ravel();b=(4*rows[:,None]+np.array([3,0,1,2])).ravel()
    t=np.stack([a,a+4,b+4,a,b+4,b],1).reshape(-1,3).astype('i')
    mat=None
    if mid is not None:
        mi=mid[fc+((starts-skip)//4-sel)*8]
        mat=np.repeat(mi,edges*8)
    return pos[take],norm[take],q[take],t,mat,{}
def compact(a,t):
    mask=np.zeros(len(a),'?');mask[t.ravel()]=True
    chosen=np.flatnonzero(mask)
    if len(chosen)==len(a):return chosen,t
    return chosen,(mask.cumsum(dtype='i')-1)[t]
def texture(m,att):
    if m['prop'].get('Pattern') and 'Repeat' in att:return 'Repeat'
    if 'Sett' in att and any(q.get('attribute_name')=='Sett' for q in m['nodes'].values()):return 'Sett'
    return ''
def colors(m,n,attributes):
    c=np.array(m['diffuse'][:3],dtype='f')
    role=m['prop'];a=role.get('Surface tint');w=role.get('Worn edges')
    if a in attributes:return np.array(attributes[a],dtype='f')
    if texture(m,attributes):return np.ones((n,3),dtype='f')
    val=np.broadcast_to(c,(n,3)).copy()
    nodes={q['label']:q for q in m['nodes'].values()}
    if w in attributes and '织物泛白' in nodes:
        fade=np.array(nodes['织物泛白']['inputs'][-1][1][:3],'f')
        val*=1.+np.clip(attributes[w],0.,1.)*(fade-1.)
    if 'Patina' in attributes and m['prop'].get('Used'):
        q=next((v for v in m['nodes'].values() if v.get('label') in ('磨边','包浆','边缘褪色','皮革磨色','包边磨损')),None)
        if q and type(q['inputs'][-1][-1])==list:
            k=np.clip(attributes['Patina'],0.,1.)*.44
            val=val*(1.-k)+np.array(q['inputs'][-1][-1][:3],'f')*k
    return fs(val)
def reduce(e,m,t,p,n,attr,mode):
    N=len(t);mat=m['name'];role=m['prop'].get('clay_role');key=e['name'].lower()
    if mode in ('fuzz','wisps','strands'):return t,0.
    if N<150:return t,0.
    # Narrow bands sit directly on another garment. Independent LODs of either
    # layer can make holes in the braid or cause flicker while orbiting.
    if N<65000 and key.startswith(('neck binding','collar |','cuff','braid |','fastener','zip |','tilted brow','applique |')):
        return t,0.
    if key.startswith('sleeve | shell'):return lod(p,t,n,[.0012]*3,int(N*min(.82,.285*quality)),.00031)
    fraction=.23;floor=125;w=.00048;ct=.0011;err=.00145
    if 'Warmth' in attr:
        fraction=.138 if N>16000 else .40;w=.0037;ct=.0066;err=.00019;floor=3400
    elif '雀斑' in mat:
        return t,0.
    elif 'Root to tip' in attr:
        fraction=.095 if N>30000 else .136;floor=460;w=.00068;ct=.00017;err=.00089
        if 'flyaway' in key or 'stray' in key:fraction=.155
    elif any(k in mat for k in ('唇线','眼缘','瞳光','睫毛','鼻翼')) or key.startswith(('smile','lip','nostril')):
        fraction=.54;w=.00083;ct=.002;floor=480;err=.000047
    elif 'Amber' in attr or 'Sclera' in attr or 'Polar' in attr or 'Optics' in attr or 'Rosy' in attr:
        fraction=.425 if N<50000 else .128;floor=750;w=.0017;ct=.004;err=.00028
    elif mat.startswith(('01 ','02 ','03 ')) and 'Deck' not in e['name']:
        fraction=.215;floor=210;w=.0008;err=.00042
    elif 'Sett' in attr:
        fraction=.191;floor=2000;w=.00067;err=.00072
    elif 'Repeat' in attr:
        fraction=.287;floor=910;w=.0009;err=.00059
    elif 'Weft' in attr:
        fraction=.183;w=.00044;ct=.0007;err=.00086
    elif '羊羔绒' in mat or '羊圈绒' in mat:
        fraction=.304;w=.00044;err=.0012
    elif N>=40000:
        fraction=.137 if 'Wear' in attr else .119;floor=325;w=.00062;ct=.00115
    elif e['src']=='CURVE':
        fraction=.232 if N<8000 else .165;floor=94;w=.000185;err=.00065
    elif N>=4000:
        fraction=.178;floor=245;w=.0004
    elif N<1150:
        fraction=.391;floor=112;w=.00029;err=.00037
    if any(k in key for k in ('purl','stitches','tuck','yarn','knit loops','needle','welt|','stitch','twill')):
        fraction=min(fraction,.141);w=.000138
    if m['metal']>.4:floor=max(floor,145);w=max(w,.00038)
    tar=max(floor,int(N*fraction*quality))
    weights=[w]*3;features=[n]
    a=m['prop'].get('Surface tint',m['prop'].get('Worn edges'))
    if a in attr:
        features.append(attr[a]);weights.extend([ct]*3)
    if texture(m,attr):
        features.append(attr[texture(m,attr)][:,:2]);weights.extend([.0012]*2)
    faces,cost=lod(p,t,np.column_stack(features),weights,tar,err)
    if not len(faces):return t,0.
    return faces,cost
def element(e,m,p,n,q,t,att,mode):
    tri,err=reduce(e,m,t,p,n,att,mode)
    used,tri=compact(p,tri)
    att={k:v[used] for k,v in att.items()}
    color=colors(m,len(used),att)
    key=texture(m,att)
    uv=fs(att[key][:,:2]) if key else np.zeros((len(used),2),'f')
    return [p[used],n[used],q[used],color,uv,tri,err]
def pool(chunks):
    points=[];normal=[];q=[];rgb=[];uv=[];triangles=[];off=0
    for xyz,nm,local,col,tx,tr,err in chunks:
        points.append(xyz);normal.append(nm);q.append(local);rgb.append(col);uv.append(tx);triangles.append(tr+off);off+=len(xyz)
    return [np.concatenate(a,axis=0) for a in (points,normal,q,rgb,uv,triangles)]
def process(num):
    data=json.loads((root/'meta'/f'{num}.json').read_text(encoding='utf8'))
    log(data['name'],data['t'],'source')
    raw=np.memmap(root/'raw'/f'{num}.bin',np.uint8,'r')
    mats=data['materials'];buckets=collections.defaultdict(list)
    ttot=collections.Counter();rpt=[]
    for e in data['work']:ttot[strand_type(e)]+=e['t']
    rng=np.random.default_rng(7619+num);kept=collections.Counter()
    for e in data['work']:
        el=fromraw(raw,e);mode=strand_type(e)
        if mode:
            sparse=sparse_curves(e,mode,*el[:5],rng,ttot[mode])
            if sparse is not None:el=sparse
            else:mode=''
        p,n,q,t,mid,att=el
        ntri=0
        for j,name in enumerate(e['mat']):
            m=mats[name];faces=t[mid==j] if mid is not None else t
            if not len(faces):continue
            if mid is not None:
                inds,faces=compact(p,faces)
                item=element(e,m,p[inds],n[inds],q[inds],faces,{k:v[inds] for k,v in att.items()},mode)
            else:item=element(e,m,p,n,q,faces,att,mode)
            buckets[name].append(item);ntri+=len(item[5])
            kept[mode or ('locks' if 'Root to tip' in att else 'skin' if 'Warmth' in att else 'other')]+=len(item[5])
        rpt.append([e['name'],e['mat'][0],e['t'],ntri,mode])
    batches={name:pool(chunks) for name,chunks in buckets.items()}
    log(data['name'],'web',sum(kept.values()),dict(kept))
    del buckets,raw
    (root/'reports'/f'{tag}-{num}.json').write_text(json.dumps(rpt,ensure_ascii=False,indent=1),encoding='utf8')
    dst=root/'blocks'/tag;dst.mkdir(exist_ok=True)
    arrays={}
    for index,(name,(p,n,q,c,uv,tr)) in enumerate(batches.items()):
        arrays[f'v{index}']=fs(np.hstack([p,n,q,c,uv,np.zeros((len(p),3),'f')]))
        arrays[f't{index}']=tr
    arrays['names']=np.array(list(batches.keys()))
    np.savez(dst/f'{num}.npz',**arrays)
    log('COMPLETE',num)
if __name__=='__main__':
    for num in map(int,sys.argv[1:]):process(num)
