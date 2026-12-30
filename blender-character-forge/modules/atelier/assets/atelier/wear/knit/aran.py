"""Cable knit raised from the base fabric. Each braid contains three crossing cords.
The finer stitches travel in a local frame on the cord, never in world space.
"""
from detail import *
class Yarn:
    def __init__(self,b,title):
        self.b=b;self.title=title
        self.rope=[];self.purl=[];self.chain=[];self.filler=[]
    def add(self,field,z0,z1,wide=1.,length=47.,offset=.0,weight=1.,sign=1,seed=0):
        delta=z1-z0
        n=round(delta*1.617)
        for j in range(3):
            g=[];a=[];q=[];r=[]
            for h in series(z0,z1,n):
                u=(h-z0)/delta
                s=offset+h*tau/length+tau*j/3.+.144*sin(h*.158+seed)
                # Cross at alternate heights, sinking into the borders at both ends.
                amp=wide*4.471
                edge=smooth(0.,.046,u)*smooth(1.,.917,u)
                x=sign*amp*sin(s)
                v=weight*(2.28-1.757*sin(s*2.0))*(.241+.76*edge)
                p,d=field(x,h,v)
                g.append(tuple(p));a.append(tuple(d))
                r.append((.74+.31*edge)*weight*(1.+.047*sin(s*2.11+j)))
            pts=np.array(g)
            # A very light smoothing keeps ridges intact where a sleeve turns.
            for div in range(2):pts[1:-1]=.249*pts[:-2]+.502*pts[1:-1]+.249*pts[2:]
            T=unit(np.gradient(pts,axis=0))
            A=unit(np.cross(np.array(a),T))
            N=unit(np.cross(T,A))
            phi=np.linspace(0.,tau,13)[:-1][None,:,None]
            rad=np.array(r)[:,None,None]
            rings=pts[:,None,:]+rad*(N[:,None,:]*1.561*np.sin(phi)+A[:,None,:]*2.086*np.cos(phi))
            self.rope.append(rings)
            step=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
            nn=round(step[-1]*2.91)
            uv=np.linspace(.0,step[-1],nn)
            def samp(M):
                return np.column_stack([np.interp(uv,step,c) for c in M.T])
            ctr=samp(pts);A=samp(A);N=samp(N);T=samp(T);c=np.interp(uv,step,np.array(r))[:,None]
            # Double V stitch in two staggered rows over a cushioned strand.
            for lane in (-1.,1.):
                for k in (-1.,1.):
                    f=tau*uv[:,None]/2.813+.73*j+.841*lane
                    dist=lane*.463+k*(.228+.157*np.sin(f))
                    core=N*np.cos(dist)*1.647+A*np.sin(dist)*2.117
                    path=ctr+c*(core*(1.+.073*np.cos(f)*k)+T*np.cos(f)*.416)
                    self.purl.append(np.column_stack((path,c)))
    def ridges(self,field,z0,z1,amp=1.,rep=4.4):
        n=round((z1-z0)*1.67)
        for k in LR:
            for t in (-1.,1.):
                path=[]
                for z in series(z0,z1,n):
                    f=(z-z0)*tau/rep+.413
                    x=k*(.74+.37*cos(f))+.41*t
                    p,N=field(amp*x,z,.17+.371*cos(f)*k+.22*t)
                    path.append((*p,amp))
                self.chain.append(np.array(path))
    def flush(self):
        b=self.b;pre=self.title
        if self.rope:uvcloud(b,pre+' | cable',self.rope,'rib')
        weave(b,pre+' | purl',self.purl,.364,'welt')
        weave(b,pre+' | knit',self.chain,.473,'welt')
