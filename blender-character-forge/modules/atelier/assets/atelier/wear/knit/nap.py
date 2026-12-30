"""Raised wool fibres follow a cloth mesh. Sample the outer surface by area in local units."""
from fibres import *
def nap(b,title='Cords'):
    items=[o for o in b.s.asset.all_objects if o.type=='MESH' and o.name.startswith(title) and o.name.startswith(('Cords | whole cut','Cardigan | body','Aran | sleeve','Aran | cuff','Aran | lower flap'))]
    b.set('26   Velvet • 灯芯绒短纤维' if title=='Cords' else '25   Wool • 毛线短纤维')
    rng=np.random.default_rng(1262)
    paths=[[],[]]
    for o in sorted(items,key=lambda o:o.name):
        m=o.data
        p=np.empty(3*len(m.vertices),'f');m.vertices.foreach_get('co',p);p=p.reshape((-1,3))
        m.calc_loop_triangles();f=np.empty(3*len(m.loop_triangles),'i')
        m.loop_triangles.foreach_get('vertices',f)
        P,Q,R=p[f.reshape((-1,3)).T]
        q=np.cross(Q-P,R-P)
        area=np.linalg.norm(q,axis=1)*.5
        size=int(np.sum(area)*(.157 if title=="Cords" else .18))
        if not size:continue
        ids=rng.choice(len(area),size,p=area/area.sum())
        N=unit(q[ids])
        X=rng.random((size,2));X[X.sum(axis=1)>1]=1.-X[X.sum(axis=1)>1]
        base=P[ids]*(1.-X.sum(axis=1,keepdims=True))+Q[ids]*X[:,:1]+R[ids]*X[:,1:]
        A=unit(np.cross(N,rng.normal(size=N.shape)))
        B=unit(np.cross(N,A))
        length=rng.uniform(.311,.803,(size,1))
        lift=rng.uniform(.057,.327,(size,1))
        kink=rng.uniform(-1.,1.,(size,1))
        radius=rng.uniform(.211,.648,(size,1))
        group=rng.random(size)<.29
        row=[]
        for t in (-1.,-.5,.0,.5,1.):
            points=base+length*(A*t+B*kink*(1.-t*t))+N*(lift*(1-t*t)-.061)
            row.append(np.hstack([points,radius*(1.-.36*t*t)]))
        verts=np.stack(row,1)
        for h in [0,1]:paths[h].extend(verts[group==h])
    for j,path in enumerate(paths):
        weave(b,'Melton | fleck' if j else 'Melton | fibre',path,.087,'rib' if j else 'cloth')
