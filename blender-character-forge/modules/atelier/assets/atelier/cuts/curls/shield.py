"""A shield with returning edge, raised padded rim, cloth strap and three slides."""
from fibres import *
def lentil(x,z):
    return -76.81+.00997*x*x+.401*(z-100)+.00079*(z-100)**2
def bounds(t):
    q=max(.00000001,1.-abs(t)**4.31)
    x=49.06*t-1.76
    h=106.84-7.77*t*t+.61*t
    d=17.02*q**.374
    low=h-d-2.73*t*t+15.46*ga((x+.71)/11.38)+1.2*cos(5.41*t)*q
    return x,h+d-2.73*t*t,low
def front(u,v):
    t=-.99999999999*cos(pi*u)
    x,hi,lo=bounds(t);z=mix(lo,hi,v)
    return x,lentil(x,z),z
def normal(x,z):
    return Vector((.01994*x,-1.,.401+.00158*(z-100))).normalized()
def strap_at(a,v,off=0):
    g=ang(a)
    r=abs(g)
    z=62.14+32.17*cos(g)+7.11*ga((r-.89)/.42)-2.34*ga((r-2.68)/.41)
    z+=v*8.76
    w=72.4+3.05*ga((r-1.31)/.44)+2.97*ga((r-2.42)/.78)
    d=75.39+2.15*cos(g*2.)
    t=.535*(1-v*v)+off
    x=(w+t)*sin(a)
    y=1.1-(d+t)*cos(a)
    return Vector((x,y,z))
def ski(b):
    b.set('09   Snow goggles • 防风雪镜',b.head)
    b.panel('Shield | face',front,'metal',186,49,thickness=2.38,offset=-1)
    # Traverse the exposed face counter-clockwise. Each section uses its own local normal.
    ring=[front(u,0) for u in series(0,1,184)[:-1]]+[front(u,1) for u in series(1,0,184)[:-1]]
    aff=[]
    for j,p in enumerate(ring):
        x,y,z=p
        C=Vector(p);A=normal(x,z)
        tangent=(Vector(ring[(j+1)%len(ring)])-Vector(ring[j-1])).normalized()
        side=tangent.cross(A).normalized()
        aff.append((C,side,A))
    def rail(name,section,m):
        v=[];f=[];w=len(section)
        for i,(C,N,A) in enumerate(aff):
            for j,(r,d) in enumerate(section):
                v.append(tuple(C+N*r+A*d))
                k=(j+1)%w;n=i*w;h=(i+1)%len(aff)*w
                f.append((n+j,n+k,h+k,h+j))
        b.s.mesh(name,v,f,b.mat(m))
    rail('Frame | moulded rail',[(-1.15,-1.72),(-1.14,.29),(-.87,1.01),(-.47,1.71),(.21,2.06),(1.22,2.18),
                       (2.36,2.01),(3.23,1.55),(3.96,.88),(4.33,-.27),(4.45,-1.73),(4.42,-4.76),
                       (4.12,-5.57),(3.63,-6.22),(3,-6.46),(1.15,-6.46),(-.13,-5.18)],'trim')
    rail('Frame | foam',[(-.41,-4.36),(2.46,-5.),(3.58,-6.49),(3.66,-8.96),(3.01,-10.67),
                               (2.82,-13.13),(1.31,-14.64),(-1.53,-14.46),(-3.31,-11.76),(-3.14,-5.36)],'welt')
    def bead(s,h):
        return [tuple(C+N*s+A*h) for C,N,A in aff+[aff[0]]]
    b.line('Shield | lip',bead(-1.04,.43),.364,'fold',1)
    b.line('Frame | gasket',bead(3.91,-5.84),.333,'metal',1)
    b.set('10   Elastic • 镜带与滑扣',b.head)
    a0=.742
    run=series(a0,tau-a0,204)
    b.panel('Strap | webbing',lambda u,v:strap_at(mix(a0,tau-a0,u),v*2-1),'welt',202,23,thickness=3.17,offset=-1,bevel=.377)
    for k in LR:
        b.line('Strap | reinforced edge'+grp(k),[strap_at(a,.936*k,-.12) for a in run],.691,'fold',1)
        b.panel('Strap | stripe'+grp(k),lambda u,v:strap_at(mix(a0,tau-a0,u),k*(.127+v*.264),.209),'rib',181,4,thickness=.53,flip=k<0)
        b.stitch('Strap | lockstitch'+grp(k),[[strap_at(a,.762*k,.11) for a in run]],r=.137,pitch=1.363)
        P=strap_at(k*.769,0,-1.2)
        b.box('Hinge | wing'+grp(k),P,(10.74,9.62,17.3),2.87,'trim',(-13,k*19,k*46),6)
    for pos in [-.908,.921,-2.559]:
        tag=grp(pos) if abs(pos)<2 else ' back'
        def at(x,z,h=2.16):
            a=pos+x/76
            return strap_at(a,z/8.76,h+.0129*z*z)
        b.line('Slide | turned frame'+tag,[at(x,z) for x,z in rect(0,0,12.24,19.52,1.33)],1.33,'metal',1,3)
        b.line('Slide | cross bar'+tag,[at(0,z,.34) for z in series(-10,10,20)],1.62,'metal',1,2)
        b.panel('Slide | loop'+tag,lambda u,v:at((u-.5)*12.56,16.51*(v-.5),.37+1.36*sin(u*pi)),'fold',23,19,thickness=1.)
    return aff
