"""Six gores cut around an arch, arched double row bill, two overlapping adjustment bands."""
from detail import *
C=Vector((.41,3.24,66.62))
rot=turn((-20.73,1.07,9.54))
U,V,H=rot.col[0],rot.col[1],rot.col[2]
rx,ry,rz=65.26,70.14,59.27
def world(x,y,z):return C+U*x+V*y+H*z
def opening(a):
    return .481*(max(0.,1.-(abs(ang(a))/.399)**2.37)**.486)
def point(a,h=0,d=0):
    # Stiffened fabric with slightly flattened base, seams set in shallow valleys.
    s,c=sin(a),cos(a)
    f=cos(h);r=spow(f,.878)
    t=.87*ga((h-.18)/.181)*(sin(5*a-.457)-.36*sin(13*a+.76))+.41*cos(a*3.+5.2*h)
    t+=.74-.86*ga(sin(3.*a)*10.*f)
    t+=.341*sin(a*12.+h*2.)+.31*cos(18.*a)*sin(h*2.1)
    p=r*(t+d)
    z=(rz+d)*sin(h)+.896*cos(a*4.+.7)*f*f+.76*sin(7*a)*f*f-.74*c*s
    return world(s*(rx*r+p),-c*(ry*r+p),z)
def snapback(b):
    b.set('09   Cap • 反戴六片帽',b.head)
    def gores(u,v):
        a=u*tau
        edge=opening(a)
        return tuple(point(a,mix(edge,pi*.49951,v)))
    b.panel('Ballcap | cloth',gores,'cloth',426,84,wrap=True,thickness=2.491,offset=-1)
    b.ball('Covered button | pip',world(0,0,rz+.48),(5.51,5.47,2.73),'cloth',(-20.7,1.1,9.5),32)
    b.line('Covered button | roll',[world(5.31*cos(a),5.31*sin(a),rz-.07) for a in series(0,tau,56)],.286,'welt',1)
    n=rot@Vector((-.11,-.07,.968))
    top=point(-.983,1.42)
    b.disc('Vent | dark hollow',top,2.14,.51,'rim',n,.21,28)
    b.line('Vent | bound',circ(top+n*.27,2.57,normal=tuple(n),count=56),.58,'welt',1,2)
    b.stitch('Vent | tiny seam',[circ(top+n*.1,3.86,normal=tuple(n),count=49)],r=.138,pitch=1.14)
    lines=[]
    for j in range(6):
        a=j*pi/3
        h0=opening(a)
        b.line('Gore | joint',[point(a,h,.131) for h in series(h0,1.52,99)],.314,'welt',1,2)
        for s in LR:
            lines.append([point(a+s*.0221/max(.119,cos(h)),h,.14) for h in series(h0+.011,1.479,78)])
        t=a+pi/6;h=.855
        N=(point(t+.001,h)-point(t-.001,h)).cross(point(t,h+.001)-point(t,h-.001)).normalized()
        P=point(t,h)
        b.disc('Vent | dark hollow',P,.994,.421,'rim',N,.12,24)
        b.line('Vent | bound',circ(P+N*.264,1.214,normal=tuple(N),count=38),.418,'welt',1,2)
        b.stitch('Vent | tiny seam',[circ(P+N*.132,1.97,normal=tuple(N),count=43)],r=.148,pitch=.93)
    b.stitch('Gore | twin needles',lines,r=.133,pitch=1.51)
    # Follow the recessed arch and the circular baseline as a single fold.
    aL=2*pi*27/426
    aa=series(aL,tau-aL,273)[:-1]+series(tau-aL,tau+aL,54)
    b.line('Ballcap | bias binding',[point(a,opening(a),.184) for a in aa],.816,'welt',1,2)
    aa=series(.418,tau-.418,226)[:-1]+[tau+.423*spow(sin(t),.86) for t in series(-pi/2,pi/2,84)]
    b.stitch('Ballcap | bias stitches',[[point(a,.028+.487*max(0.,1.-(abs(ang(a))/.423)**2.37)**.486,.182) for a in aa]],r=.159,pitch=1.51)
    b.set('10   Bill • 帽檐与帽围扣',b.head)
    def bill(u,v,d=0):
        f=sin(1.568*(u*2.-1.));x=(53.4+2.42*v)*f
        y=(ry-.79)*sqrt(max(.02,1-(x/(rx+1.3))**2))
        y+=v*(44.3+9.87*f*f)*sqrt(max(.0001,1.-f*f))**.716-4.11*(1.-v)
        z=2.41*(1.-v)**4.1-6.86*v-7.71*f*f*v+1.96*sin(pi*v)-.47*sin(f*4.5)+d
        return world(x,y,z)
    b.panel('Bill | compressed fabric',bill,'cloth',136,52,thickness=3.38,offset=-1)
    b.line('Bill | edge welt',[bill(u,1.,-1.41) for u in series(0,1,184)],1.74,'welt',1,3)
    b.stitch('Bill | stitching',[[bill(u,v,.16) for u in series(.027,.973,183)] for v in (.887,.952)],r=.162,pitch=1.76)
    b.stitch('Bill | underside',[[bill(u,.944,-3.56) for u in series(.056,.944,157)]],r=.137,pitch=1.721)
    def band(x,z,d=0.):
        a=asin(x/rx)
        return world(x,-(ry+d)*cos(a),z+.94-.31*a)
    def under(u,v,d=0.):return band(.3+u*32.,v*4.42+4.61,d-3.26)
    disk(b,'Fastener | underlap',under,64.,8.84,2.71,'fold',1.08,.35,0.)
    # Six actual punched openings. Each sector spans one rectangular cell in the band.
    for ix in range(6):
        x0=-15.14+ix*6.47
        def punched(u,v):
            a=-tau*u;c,s=cos(a),sin(a)
            l=min(3.254/max(.0001,abs(c)),4.589/max(.0001,abs(s)))
            m=mix(1.48,l,v)
            return band(x0+c*m,4.9+m*s,-.941+.11*sin(pi*v))
        b.panel('Fastener | perforated strap',punched,'rib',60,9,wrap=True,thickness=1.42)
        b.line('Fastener | punched lip',[punched(t,0) for t in series(0,1,64)],.179,'metal',1,1)
        P=band(x0,4.9,-2.96);N=-V+U*(x0/66.)
        b.disc('Fastener | inset',P,1.52,.392,'rim',N,.13,24)
    for k in LR:
        x0=1.035+k*22.9
        def stop(u,v,d=0.):return band(x0+4.576*u,4.89+4.58*v,-.957+d)
        disk(b,'Fastener | end',stop,9.153,9.16,2.14,'rib',1.42,0.,0.)
        b.stitch('Fastener | stitch',[[band(x,4.91+k*3.68,-.654) for x in series(-22.44,24.33,68)]],r=.131,pitch=1.37)
        b.line('Fastener | bead',[band(x,4.91+k*4.41,-.688) for x in series(-23.1,24.89,66)],.227,'welt',1)
    for u in (-19.46,-17.92):
        b.line('Fastener | keeper',[band(u,z,-.22) for z in series(.21,9.44,17)],.637,'metal',1,2)
