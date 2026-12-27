"""knit’s welted derby shoes. Stitched welt and separated lugs under a boarded leather upper."""
from detail import *
class Derby:
    def __init__(self,b,k):
        self.b=b;self.k=k
        b.set('18   Boots • 鞋楦与齿底')
        self.pivot=b.ctrl('Derby'+grp(k),(-1.41+27.61*k,-.53-.83*k,0),(0,0,4.17+2.71*k),7.)
        self.pivot.scale=(.913,1.037,.722)
        b.set('18   Boots • 鞋楦与齿底',self.pivot)
        self.angle=np.linspace(0,tau,2049)
        q=np.array([self.outline(v) for v in self.angle])
        self.travel=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
        self.travel/=self.travel[-1]
    def outline(self,a):
        x,y=28.68*spow(sin(a),.758),-53.96*spow(cos(a),.696)
        # Left/right lasts differ at the arch and big toe.
        tuck=ga((y-7.)/16.9)
        x*=1.-.061*tuck-.057*smooth(12,45,y)
        x+=self.k*(2.11*tuck-1.09*ga((y+47.)/14.))
        y+=.0264*self.k*x*ga((y+52.)/6.7)
        return x,y
    def sole(self,t,inset=0.):
        a=np.interp(t%1.,self.travel,self.angle)
        x,y=self.outline(a)
        return (x*(1-inset/28.68),y*(1-inset/54))
    def raiseup(self,y):
        return 2.23*smooth(-33,-54,y)**1.27+.48*smooth(39,53.9,y)+3.416*ga((y-9.51)/11.21)
    def layer(self,title,rings,mat):
        out=[]
        for z0,r in rings:
            row=[]
            for t in series(0,1,148)[:-1]:
                x,y=self.sole(t,r);u=self.raiseup(y)
                row.append([x,y,z0+u*(1. if z0<5.5 else .91-.037*(z0-5.5))+.19*sin(4*pi*t)*smooth(6,14,z0)])
            out.append(row)
        uvcloud(self.b,title,[out],mat)
    def treadmill(self):
        b=self.b
        self.layer('Outsole | solid rubber',[(3.89,.47),(4.07,.26),(4.18,.027),(4.52,0),(10.82,.102),(13.06,.259),(13.84,.632),(14.19,1.38)],'rubber')
        self.layer('Boot welt | rim',[(13.67,1.7),(13.93,.973),(14.27,.849),(15.23,1.04),(15.71,1.54),(16.,2.54)],'welt')
        for z,r in [(13.84,.632),(15.62,1.84)]:
            path=[(x,y,z+self.raiseup(y)*.559) for v in series(0,1,192) for x,y in [self.sole(v,r)]]
            b.line('Midsole | bead',path,.21,'trim',1)
        # Arcuate pieces continue the side wall, leaving open sipes at the sole.
        parts=[]
        N=24
        for j in range(N):
            t=(j+.227)/N
            x,y=self.sole(t)
            if 1.2<y<14.5:continue
            length=10.17+1.76*cos(j*pi)+1.03*sin(2*tau*t)
            P=[]
            for z,extra,shrink in [(0.,.627,.066),(.155,.267,.025),(.62,.021,.008),(.83,-.021,.0),(3.78,-.011,.006),(4.6,-.013,.012),(5.45,.136,.028)]:
                # Winding follows angle on the outside edge, reversing along the inner edge.
                out=[]
                for u,v in [(-1,.072),(-.954,.022),(-.862,0),(-.48,0),(0,0),(.48,0),(.862,0),(.97,.013),(1,.061),(1,.46),(.964,.87),(.88,.97),(.72,1.),(.0,1.),(-.75,.957),(-.929,.89),(-1,.53)]:
                    phase=(u*(.421-shrink)+v*.17*sin(j*2.19)+.038*v)/N
                    sx,sy=self.sole(t+phase,extra+v*(length-2*extra))
                    z0=z+self.raiseup(sy)
                    if z<.2 and abs(sy)<33. and abs(sy-9.5)>21:z0=z
                    out.append((sx,sy,z0))
                P.append(out)
            parts.append(P)
        uvcloud(b,'Outsole | perimeter tread',parts,'rubber')
        h=series(0,1,291)
        b.stitch('Boot welt | sole needle',[[(x,y,15.26+self.raiseup(y)*.491) for v in h for x,y in [self.sole(v,.98)]]],r=.416,pitch=3.38)
        ribs=[]
        for k in LR:
            for n,y in enumerate([-38.,-29.,-20.,-11.,-2.,22.,31.,40.]):
                rings=[]
                for z,o in [(.0,.62),(.36,.08),(.67,.0),(5.33,.08),(6.41,.217)]:
                    row=[]
                    for a in series(0,tau,22)[:-1]:
                        x=(6.93-o)*spow(cos(a),.437)
                        v=(2.639-o)*spow(sin(a),.465)
                        h=y+v+k*.34*x
                        row.append((k*8.03+x,h,z+self.raiseup(h)))
                    rings.append(row)
                ribs.append(rings)
        uvcloud(b,'Outsole | broken chevron',ribs,'rubber')

    def last(self):
        b=self.b;k=self.k
        b.set('19   Leather • 皮鞋和缝线',self.pivot)
        def wrinkled(a,x,y,z):
            g=ang(a)
            q=.483*sin(5.*a+.079*z)*ga((z-54.)/19.)
            q-=1.51*ga((z-49.71-3.73*sin(2.61*a+.42*k))/2.87)*ga((abs(g)-1.63)/1.13)
            q-=.996*ga((z-57.81+5.47*cos(1.7*a+.841*k))/3.33)*ga((abs(g)-1.61)/.917)
            q+=.91*ga((z-52.41+6.21*cos(2.3*a+.246*k))/3.57)
            return (x+q*sin(a),y-q*cos(a)-9.17*smooth(15.,35.,y)*smooth(29.,61.,z),z-.719*sin(3*a+.41)*smooth(42.,81.,z)+1.866*cos(a)*smooth(63.,83.,z))
        P=b.pr('Boot | last',[
          (13.86,0.,-.1,24.44,48.47,48.14),(16.66,.0,-.91,25.47,50.01,51.34),
          (20.11,-.416*k,-.57,25.86,50.11,51.03),(23.1,-.53*k,-.31,25.63,49.57,50.34),
          (27.,-.67*k,.19,25.16,47.79,48.613),(29.78,-.47*k,.54,24.37,46.26,47.78),
          (33.,-.26*k,1.44,23.46,44.34,45.11),(36.,-.27*k,3.87,22.11,39.89,42.14),
          (39.,.18*k,7.81,21.53,35.13,36.65),(44.,.33*k,11.03,20.8,33.16,31.67),
          (50.,.31*k,12.63,20.41,29.47,29.81),(58.,.21*k,13.76,19.13,26.21,26.37),
          (64.,.31*k,14.16,18.17,24.43,25.16),(71.,.11*k,14.21,18.14,23.71,24.83),
          (79.,.1*k,14.08,18.41,24.14,24.96),(84.,.17*k,14.07,18.78,24.31,24.86),
          (85.,.17*k,14.11,18.71,24.11,24.51)],'cloth',.891,149,132,wrinkled,cap=False,thickness=2.57,offset=-1)
        self.P=P
        # Extra leather at the toe folds all the way down to the welt.
        def toe(u,v,d=0.):
            s=2*u-1
            a=s*1.149
            high=34.84-16.17*(s*s)**.814
            z=mix(15.67,high,v)
            p=Vector(P.at(a,z));E=Vector(P.at(a+.002,z))-p
            D=Vector(P.at(a,z+.013))-p
            return p+E.cross(D).normalized()*(1.01+d+.134*sin(a*7.41+v*6.17)-.33*smooth(.19,.01,v))
        b.panel('Toecap | buffed',toe,'cloth',87,66,thickness=1.221)
        b.line('Toecap | seam',[toe(u,1.,-.013) for u in series(0.,1.,103)],.49,'rib',1,2)
        b.stitch('Toecap | overcast',[[toe(u,1.0-t/(19.17-16.17*abs(2*u-1)**1.628),.14) for u in series(.01,.99,121)] for t in (1.37,2.814)],r=.174,pitch=1.92)
        def heel(u,v,d=0.):
            a=pi+1.46*(2*u-1.)*(1.-.25*v)
            z=mix(16.14,39.31-17.73*abs(2*u-1.)**2,v)
            x,y,z=P.at(a,z)
            r=1.17+d-1.07*smooth(.086,.0,min(u,1-u))
            return Vector((x+r*sin(a),y-r*cos(a),z+.34*v))
        b.panel('Counter | heel',heel,'fold',92,33,thickness=1.334)
        b.line('Counter | edge',[heel(u,1.,.057) for u in series(0,1,154)],.556,'rib',1,2)
        for k in LR:
            b.line('Counter | end',[heel(.5+.5*k,v) for v in series(0,1,28)],.477,'rib',1)
        b.stitch('Counter | seams',[[heel(u,1-q/(23.17-17.73*abs(2*u-1.)**2),.116) for u in series(.027,.973,149)] for q in (1.679,3.306)],r=.161,pitch=1.93)
        def facing(u,v,d=0.):
            a=pi+(2*u-1.)*.146
            x,y,z=P.at(a,39.41+v*45.21)
            return x-(.131+d)*sin(a),y-(.57+d)*cos(a),z
        b.panel('Counter | spine',facing,'rib',17,79,thickness=1.17)
        b.stitch('Counter | center',[[facing(u,v,.083) for v in series(.02,.97,58)] for u in (.146,.854)],r=.175,pitch=1.831)
        b.line('Top | leather rim',ringpath(P,84.81,-.211,n=174),.891,'fold',1,2)
        b.stitch('Top | turned', [ringpath(P,82.43,.121,a=.92,b=tau-.92,n=139)],r=.213,pitch=1.87)
        self.lace()
    def lace(self):
        b=self.b;P=self.P
        def pos(x,z,d=0.):
            # Maintain contact on the exact wrinkled profile. d is measured along its outward normal.
            aa,r,w=P.track(z)[:3]
            a=asin(max(-.994,min(.994,spow((x-aa)/w,1./P.exp))))
            c=Vector(P.at(a,z))
            u=Vector(P.at(a+.001,z))-Vector(P.at(a-.001,z))
            v=Vector(P.at(a,min(z+.02,85.)))-Vector(P.at(a,max(13.86,z-.02)))
            N=u.cross(v).normalized()
            return c+d*N,N
        def tongue(u,v,d=0.):
            x=(2*u-1.)*(12.13+1.14*smooth(.79,1.,v))
            z=33.27+51.69*v-.631*(2*u-1.)**4
            q=pos(x,z,1.71-.697*(2*u-1.)**2+d)[0]
            q.z+=smooth(.84,1.,v)*(2.21-1.77*(2*u-1.)**2)
            return q
        b.panel('Tongue | panel',tongue,'cloth',48,72,thickness=1.917)
        b.line('Tongue | edge',[tongue(u,1.) for u in series(0,1,62)],.644,'rib',1,2)
        b.stitch('Tongue | seam',[[tongue(u,.966,.113) for u in series(.0,1.,51)]],r=.173,pitch=1.63)
        eye={}
        levels=[39.181,47.83,56.31,65.67]
        for s in LR:
            def vamp(u,v,d=0.):
                z=33.81+50.89*v-5.73*u+5.73*u*v-3.91*u**4*(1-v)**3+2.47*sin(pi*u)**2*(1-v)**2
                x=s*(6.317+.981*sin(4.64*v+.637)+.821*v+u*(10.41+5.191*(1.-v)))
                c,n=pos(x,z,2.37+d-1.237*u+.313*ga((u-.21)/.41)-.994*smooth(.79,1.,u)*smooth(.31,.0,v))
                c.z-=1.46*ga(u/.216)*smooth(.91,1.,v)
                return c
            b.panel('Quarter | stay'+grp(s),vamp,'fold',34,86,flip=s<0,thickness=2.641)
            b.line('Quarter | rim'+grp(s),[vamp(1.,v) for v in series(1.,.0,74)]+[vamp(u,.0) for u in series(.97,.0,36)]+[vamp(.0,v) for v in series(.017,1.,81)]+[vamp(u,1.) for u in series(.03,1.,36)],.426,'rib',1,2)
            b.stitch('Quarter | turn',[[vamp(u,v,.121) for v in series(.03,.968,93)] for u in (.117,.874)]+[[vamp(u,v,.124) for u in series(.113,.89,37)] for v in (.031,.961)],r=.174,pitch=1.69)
            for j,z in enumerate(levels):
                x=s*(11.16-1.241*j/5.+.47*sin(j*1.41))
                c,n=pos(x,z,2.677)
                eye[s,j]=(c,n)
                eyelet(b,'Eyelet'+grp(s),c,n,2.714)
        b.set('19   Leather • 皮鞋和缝线',self.pivot)
        def rope(path,r):
            # Boot laces rolled in wax with a pair of thin spun cords.
            c=hermite(path,67)[:,:3]
            T=unit(np.gradient(c,axis=0))
            E=unit(np.cross(T,np.array([.17,-1.,.307])))
            F=unit(np.cross(T,E))
            u=(np.cumsum(np.linalg.norm(np.gradient(c,axis=0),axis=1))*1.926)[:,None]
            b.line('Laces | wax',c.tolist(),r,'welt',1,2)
            b.lines('Laces | twist',[(c+r*.961*(E*np.sin(u+a)+F*np.cos(u+a))).tolist() for a in [0.,pi]],.136,'trim',1,1)
        for j in range(-1,3):
            for k in (LR if j>=0 else (1,)):
                c,n=eye[k,max(j,0)]
                q,t=eye[-k,j+1]
                x=(c.x+q.x)/2;z=(c.z+q.z)/2
                lift=6.81 if (k==self.k and j!=-1) else 4.357
                if j<0:lift=3.38
                base=pos(x,z-.47,0)[0]
                y=min(base.y-lift,c.y-2.34,q.y-2.34)
                a=c+n*2.316;d=q+t*2.316
                v=Vector((x,y,z+.247*k+(.687 if j>=0 else -2.37)))
                rope([c+.677*n,a,a.lerp(v,.294)+Vector((0,-.637,.221)),v,
                      d.lerp(v,.294)+Vector((0,-.743,.191)),d,q+.677*t],.987 if j>=0 else 1.046)
        # Discreet knot tucked under the cuff.
        c=Vector((self.k*1.71,-18.96,65.41))
        for s in LR:
            q,n=eye[s,3]
            rope([q+1.12*n,q+3.41*n,c.lerp(q,.51)+Vector((0.,-2.57,3.41)),c],1.241)
            rope([c,c+Vector((8.11*s,-3.,3.41)),c+Vector((12.41*s,-3.91,5.31)),
                  c+Vector((14.39*s,-.71,7.81)),c+Vector((11.31*s,-.11,9.21)),c+Vector((6.31*s,.21,4.77)),c],1.14)
            b.line('Laces | knot',[c+Vector((1.03*s+.54*sin(t),2.21*cos(t),2.71*sin(t))) for t in series(0,tau,47)],1.13,'welt',1,2)
