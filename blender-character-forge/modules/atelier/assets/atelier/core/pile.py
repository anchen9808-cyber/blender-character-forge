"""Procedural relief for sherpa and boucle. All displacement is actual geometry."""
from studioart import *
from tresses import unit,weave
def wav(no,seed,k=8):
    rng=np.random.default_rng(seed)
    basis=rng.normal(0,1,(k,3))
    Q=unit(basis)*rng.uniform(3.84,7.46,(k,1))
    u=np.zeros(len(no))
    for (a,c,d),v in zip(Q,rng.uniform(0,tau,k)):
        u+=np.sin(a*no[:,0]+c*no[:,1]+d*no[:,2]+v)
    return u/sqrt(k)
def fleck(no,seed):
    # Rounded clumps, based on the two closest irregularly distributed fibre centres.
    rng=np.random.default_rng(seed)
    a=rng.uniform(.08,.92,(43,47,51,3))
    key=np.floor(no).astype(int);frac=no-key
    best=np.full(len(no),100.)
    other=np.full(len(no),100.)
    for i in (-1,0,1):
        for j in (-1,0,1):
            for k in (-1,0,1):
                delta=a[(key[:,0]+i)%43,(key[:,1]+j)%47,(key[:,2]+k)%51]+np.array([i,j,k])-frac
                d=(delta*delta).sum(axis=1)
                other=np.minimum(other,np.maximum(best,d));best=np.minimum(best,d)
    return np.tanh(np.sqrt(np.maximum(0.,other-best)*4.61))-.627-.287*(np.sqrt(best)-.45)
def terry(q,seed,scale):
    p=(q-np.mean(q,axis=0))/scale+np.array([.796,.18,1.82])
    w=np.array([wav(p/.72,seed+13),wav(p/.684,seed+29),wav(p/.698,seed+24)]).T
    u=.52*wav(p/2.736,seed+7,11)+1.94*fleck(p+w*.094,seed+1)+.337*wav(p/.806,seed+41,11)+.214*wav(p/.411,seed+63,9)
    return u
def nap(b,name,p,n,size,piece,power,density=0,mat='cloth',mode=False):
    # Add short, folded loops among the clumps without a spray of straight spikes.
    p=np.array(p);n=unit(np.array(n))
    if mode:off=terry(p,piece,size)
    else:
        q=p/size
        off=.49*wav(q/2.85,piece+5,13)+.66*wav(q,piece+7,17)+.527*wav(q/.52,piece+15,13)
    # Quilted areas are compressed behind the applied pocket. This also seats the small free loops.
    if name.startswith('Sherpa'):
        x,y,z=p.T
        def clip(u):
            a=np.clip(u,0.,1.)
            return a*a*(3.-2.*a)
        high=clip((16.-abs(x-26.6))/3.1)*clip((20.97-abs(z+.167*(x-26.8)-270.2))/3.95)
        diag=clip((5.-abs(abs(x-1.85)-(43.86-.417*(z-213.6))))/2.91)*clip((17.32-abs(z-227.5))/3.)
        seat=np.maximum(high,diag)*clip((-y-7)/9)
        off=off*(1.-.79*seat)-.88*seat
    q=p+n*(off*power)[:,None]
    if density:
        gen=np.random.default_rng(piece)
        ids=gen.choice(len(n),size=density)
        t=np.linspace(0,1,7)[None,:,None]
        A=n[ids,None,:];base=q[ids,None,:]
        W=unit(np.cross(A,gen.normal(0,1,A.shape)));H=np.cross(W,A)
        M=gen.uniform(.43,1.54,(density,1,1))*power
        k=gen.uniform(.41,1.48,(density,1,1));r=gen.uniform(-.6,.6,(density,1,1))
        strands=base+M*((.63*np.sin(t*pi*1.36)-.133)*A+(.52*np.sin(t*5.79-.45)+.66*t)*W+(.35*(1.-np.cos(3.31*t))+.29*r)*H)*k
        rad=np.broadcast_to(.76+.29*np.sin(t*pi*1.615),strands[:,:,:1].shape)
        weave(b,name+' | fleece',np.concatenate((strands,rad),axis=2),.112*power,mat)
    return q
def cushion(b,k,c):
    # Isotropic sampling over an icosphere eliminates pole pinching at the top of the earmuff.
    import bmesh
    temp=bmesh.new()
    bmesh.ops.create_icosphere(temp,subdivisions=7,radius=1.)
    temp.verts.index_update()
    verts=np.array([tuple(v.co) for v in temp.verts])
    faces=[tuple(j.index for j in f.verts) for f in temp.faces]
    temp.free()
    R=np.array(turn((3.4,-9.37*k,-13.81*k)))
    sizes=np.array([19.91,29.73,32.91])
    p=(np.sign(verts)*abs(verts)**.972*sizes)
    p[:,2]+=.5*np.sin(p[:,1]*.1)
    n=unit(np.sign(verts)*np.abs(verts)**1.028/sizes)
    fleece=nap(b,'Powder'+grp(k),p@R.T+c,n@R.T,3.59,1367+k,.762,3120,'trim',True)
    b.s.mesh('Shearling earmuff'+grp(k),fleece.tolist(),faces,b.mat('trim'))
