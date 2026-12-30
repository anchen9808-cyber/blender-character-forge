"""Tailoring helpers. Distances are measured in the character's own sheet."""
from fibres import *
def along(p,u):
    j=min(len(p)-2,max(0,int(u)))
    return mix(p[j],p[j+1],sat(u-j))
def unitv(u):
    return Vector(u).normalized()
class Bend:
    """Bespoke swept sleeve. Local normal at a wrist need not match that at the shoulder."""
    def __init__(self,guide,ref=X,n=96,ex=.93,detail=None,around=None):
        self.n=n
        P=hermite(guide,n+1)
        self.g=P
        self.frames=list(frames(P[:,:3],ref))
        self.detail=detail;self.exp=ex
        self.around=around
    def at(self,t,a,push=0.,out=0.):
        i=sat(t)*self.n;j=min(self.n-1,int(i));u=i-j
        c,A,B=[mix(v,w,u) for v,w in zip(self.frames[j],self.frames[j+1])]
        f,g=along(self.g[:,3:],i)
        p,h=cos(a),sin(a)
        if self.detail is not None:
            d,move=self.detail(t,a)
            push+=d;out+=move
        if self.around is not None:
            c,A,B,f,g=self.around(c,A,B,f,g,t,a)
        return c+A*(max(.02,f+push)*spow(p,self.exp))+B*(max(.02,g+push)*spow(h,self.exp))+A.cross(B)*out
    def ring(self,t,push=0.,n=100):
        return [tuple(self.at(t,a,push)) for a in series(0,tau,n)]
    def sew(self,b,label,m,parts=84):
        return uvcloud(b,label,[[self.ring(t,0.,parts)[:-1] for t in series(0.,1.,self.n)]],m)
def eyelet(b,label,center,axis,r=3.1):
    u=unitv(axis);c=Vector(center)
    b.disc(label+' | flange',c,r,r*.51,'metal',u,.48,36)
    b.disc(label+' | core',c+u*r*.23,r*.69,r*.19,'rim',u,.16,26)
    b.line(label+' | lip',circ(c+u*r*.26,r*.766,normal=tuple(u),count=32),r*.122,'trim',1,2)
def ribbing(b,title,path,mat='rib',grooves=42,height=.328,shift=0,power=1.12,expo=.934):
    def knurl(a,x,y,z):
        f=cos(grooves*a+.23*sin(z*.689+shift))
        h=height*(spow(f,power)-.31*cos(grooves*a*2))
        return x+h*sin(a),y-h*cos(a),z+.367*sin(a*3)-.35*cos(a+shift)
    p=b.pr(title,path,mat,expo,grooves*6,26,warp=knurl)
    row=[]
    for k in range(grooves):
        for h in LR:
            row.append([p.at((k+h*.145+.038*sin(z*1.834+shift))*tau/grooves,z) for z in series(p.low+.42,p.high-.43,22)])
    b.lines(title+' | rib loops',row,.113,'trim',1,0)
    return p
def zipper(b,name,z0,top,end,edge,gap=5.3,space=1.45,sz=1.0,br=2.8):
    # edge(side,z) yields the middle of the tape at this height.
    def p(k,z,x=0,y=0):return Vector(edge(k,z))+Vector((k*x*sz,y*sz,0))
    parts=[]
    for side in LR:
        def tape(u,v):
            return p(side,mix(z0,end,v),(2*u-1)*gap*.52,.36)
        b.panel(name+' | tape'+grp(side),tape,'fold',7,96,flip=side<0,thickness=1.7,offset=-1)
        u0=gap*.49
        b.line(name+' | cord'+grp(side),[p(side,z,u0,.149) for z in series(z0,end,100)],.54*sz,'welt',1)
        b.stitch(name+' | seam'+grp(side),[[p(side,z,u0-.93,-.12) for z in series(z0,end,92)]],r=.132*sz,pitch=1.67*sz)
        for i in range(int((end-.63-z0)/space)):
            z=z0+(i+.62)*space+side*space*.237
            mid=p(side,z,-br+.03,-.34)
            d=(p(side,z+.24,-br)-p(side,z-.24,-br)).normalized()
            u=(Vector(X)-d*d.x).normalized()
            n=u.cross(d).normalized()
            rings=[]
            for w,r in [(-.69,.181),(-.48,.342),(-.11,.32),(.34,.306),(.68,.438),(1.594,.557),(1.918,.37)]:
                rings.append([tuple(mid+(side*u*w+n*(.266+r*cos(a))+d*side*r*sin(a))*sz) for a in series(0,tau,9)[:-1]])
            parts.append(rings)
    uvcloud(b,name+' | teeth',parts,'metal')
    pos=(p(-1,top)+p(1,top))*.5
    def pt(x,y,z):return pos+Vector((x,y,z))*sz
    b.box(name+' | box',pt(0,-1.52,-.5),(5.82*sz,3.61*sz,7.12*sz),.936*sz,'metal',(-6,0,0))
    b.box(name+' | bridge',pt(0,-3.43,-.6),(2.94*sz,1.82*sz,5.14*sz),.71*sz,'trim')
    b.line(name+' | ring',[tuple(pt(x,-4.07+.201*z,z)) for x,z in rect(0,-5.48,4.18,9.65,.89,8)],.726*sz,'metal',1,2)
    b.box(name+' | grip',pt(0,-4.91,-5.13),(4.82*sz,1.53*sz,3.29*sz),.38*sz,'metal',(-9,0,0))
    foot=.5*(p(-1,z0)+p(1,z0))
    b.box(name+' | stop',foot+Vector((0,-.8,2.))*sz,(4.1*sz,1.51*sz,4.38*sz),.42*sz,'metal')
    return pos

def relax(s,spread=.135,factor=.95):
    """Turn each cross-section gradually over a padded joint."""
    n=s.n
    arr=np.array([[tuple(c),tuple(a),tuple(b)]for c,a,b in s.frames])
    dd=(np.arange(n+1)[:,None]-np.arange(n+1)[None,:])/(spread*n)
    w=np.exp(-.5*dd*dd);w/=w.sum(axis=1,keepdims=True)
    pts=np.einsum('ij,jkl->ikl',w,arr)
    res=[]
    for idx,((c,a,b),(d,e,f)) in enumerate(zip(arr,pts)):
        t=idx/n
        e=unitv(mix(a,e,factor));f=unitv(mix(b,f,factor))
        f=(f-e*e.dot(f)).normalized()
        res.append((Vector(mix(c,d,.33*min(1.,sin(t*pi)*4.))),e,f))
    s.frames=res
    return s
