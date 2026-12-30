"""Small garments. Local curved patches, domed studs and braided drawstrings."""
from sew import *
def disk(b,name,field,width,height,radius,mat='cloth',h=1.3,bead=.31,pitch=1.64,r=.132,hem=1.25,flip=False,sub=16,edgemat='welt',thread='trim'):
    # domain: [-1,1] for u and v. field includes camber.
    def path(inset):
        w=max(.23,width-2*inset);d=max(.23,height-2*inset)
        a=min(.495*w,.495*d,max(.183,radius-inset))
        return [(x*2/width,y*2/height) for x,y in rect(0,0,w,d,a)]
    edge=path(0)[:-1]
    coords=[tuple(field(.0,.0))];polys=[]
    n=len(edge)
    for j in range(sub):
        t=(j+1)/sub
        coords.extend(tuple(field(t*u,t*v)) for u,v in edge)
        for k in range(n):
            a=1+n*j+k;d=1+n*j+(k+1)%n
            f=(0,a,d) if j==0 else (a-n,a,d,d-n)
            polys.append(f[::-1] if flip else f)
    o=b.s.mesh(name,coords,polys,b.mat(mat))
    finish(o,thickness=h,offset=-1)
    if bead:b.line(name+' | edge',[field(*v) for v in path(0)],bead,edgemat,1,1)
    if pitch:
        tracks=hem if isinstance(hem,(tuple,list)) else [hem]
        b.stitch(name+' | stitching',[[field(u,v,.131) for u,v in path(shift)] for shift in tracks],thread,r,pitch)
    return o
def axis_of(f,u=0.,v=0.,reverse=False):
    a=Vector(f(u+.002,v))-Vector(f(u-.002,v))
    b=Vector(f(u,v+.002))-Vector(f(u,v-.002))
    return a.cross(b).normalized()*(-1. if reverse else 1.)
def popper(b,name,center,normal,r,mat='metal',stud='trim'):
    d=Vector(normal).normalized();p=Vector(center)
    b.disc(name+' | foot',p+d*.48,r*1.089,1.36,mat,d,.57,46)
    b.disc(name+' | rolled edge',p+d*1.16,r,.894,mat,d,.363,46)
    obj=b.ball(name+' | face',p+d*1.394,(r*.96,r*.96,r*.257),stud,n=32)
    orient(obj,d.to_track_quat('Z','Y').to_matrix())
def cable(b,name,path,r,mat='rib',rel=.195,fil=3,turns=8.,angle=.0):
    p=hermite(path,int(16*turns+1))
    body=[tuple(v[:3]) for v in p]
    b.line(name,body,(1-rel*.696)*r,mat,1,2)
    twist=[];f=list(frames(p[:,:3],X))
    for j in range(fil):
        strand=[]
        for i,(q,v,w) in enumerate(f):
            a=angle+tau*(turns*i/(len(f)-1)+j/fil)
            strand.append(tuple(q+(v*cos(a)+w*sin(a))*(1-rel*1.68)*r))
        twist.append(strand)
    b.lines(name+' | braid',twist,r*rel*1.89,mat,1,1)
def lip(b,title,ar,mat='welt',r=.48,pitch=1.86,r2=.132):
    b.line(title+' | folded',ar,r,mat,1,2)
    b.stitch(title+' | seam',[ar],r=r2,pitch=pitch)
def hem(b,name,f,mat='cloth',width=16,n=124,height=1.5,trim=.37,first=.125,second=.857,flip=False):
    o=b.panel(name,lambda u,v:f(u,v,0.),mat,n,width,wrap=True,thickness=height,offset=-1,flip=flip)
    for k in (0,1):b.line(name+' | cord',[f(t,k,0) for t in series(0,1,n)],trim,'welt',1,2)
    b.stitch(name+' | seam',[[f(t,k,.104) for t in series(0,1,n)] for k in (first,second) if k is not None],r=.134,pitch=1.642)
    return o
