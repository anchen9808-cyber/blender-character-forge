"""Snow boots and overtrousers. One unit is one front-view pixel before Forge scales the asset."""
from studioart import *
from tresses import unit
class Snowshoe:
    def __init__(self,b,k):
        self.b=b;self.k=k
        b.set('18   Boots • 鞋楦与齿底')
        self.pivot=b.ctrl('Boot'+grp(k),(36.95*k,1.67,0),(0,0,2.53*k),7.)
        b.set('18   Boots • 鞋楦与齿底',self.pivot)
        self.angle=np.linspace(0,tau,2049)
        q=np.array([self.outline(v) for v in self.angle])
        self.travel=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
        self.travel/=self.travel[-1]
    def outline(self,a):
        x,y=28.68*spow(sin(a),.68),-53.96*spow(cos(a),.696)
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
        return 1.63*smooth(-33,-54,y)**1.27+.48*smooth(39,53.9,y)+1.648*ga((y-9.51)/11.21)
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
        self.layer('Outsole | solid rubber',[(3.89,.47),(4.07,.26),(4.18,.027),(4.52,0),(10.82,.102),(13.06,.346),(13.84,.632),(14.19,1.38)],'rubber')
        self.layer('Snow welt | rim',[(13.67,1.7),(13.93,.973),(14.27,.849),(15.23,1.04),(15.71,1.54),(16.,2.54)],'welt')
        for z,r in [(13.84,.632),(15.62,1.84)]:
            path=[(x,y,z+self.raiseup(y)*.559) for v in series(0,1,192) for x,y in [self.sole(v,r)]]
            b.line('Midsole | bead',path,.21,'trim',1)
        # Arcuate pieces continue the side wall, leaving open sipes at the sole.
        parts=[]
        N=26
        for j in range(N):
            t=(j+.413)/N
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
        self.stars()
    def stars(self):
        b=self.b
        # Six-point ice-flower tread and rear pads.
        def pad(y,r,depth,count=6):
            rings=[]
            for z,offset in [(.0,-.7),(.24,-.246),(.75,0),(4.3,.26),(5.23,.419)]:
                row=[]
                for a in series(0,tau,count*8)[:-1]:
                    t=(.5+.5*cos(a*count))**1.37
                    rr=r-depth+depth*t+offset
                    row.append((rr*cos(a),y+rr*sin(a),z))
                rings.append(row)
            return rings
        plates=[pad(-19,15.83,6.66),pad(30.74,13.28,5.36)]
        uvcloud(b,'Outsole | pressed snowflakes',plates,'rubber')
        ribs=[]
        for k in LR:
            for n,y in enumerate([-33.,-8.,17.,39.]):
                rings=[]
                for z,o in [(.24,.72),(.62,0.),(4.77,-.23),(5.33,.42)]:
                    row=[]
                    for a in series(0,tau,18)[:-1]:
                        xx=(5.73-o)*spow(cos(a),.433)
                        yy=(2.59-o)*spow(sin(a),.493)
                        row.append((k*9.6+xx,y+yy+k*.33*xx,z))
                    rings.append(row)
                ribs.append(rings)
        uvcloud(b,'Outsole | inset tread',ribs,'rubber')
    def last(self):
        b=self.b
        b.set('19   Boot uppers • 鞋面与鞋带',self.pivot)
        # The toe recedes first, leaving a broad round vamp in front of the ankle.
        P=b.pr('Boot | upper',[
            (12.,1.,0,24.,49.,48.),(15.4,.02,-.4,25.92,50.59,51.04),
            (18.,0.,-.21,26.37,50.75,50.81),(21.,0.,-.1,26.42,50.48,50.63),
            (26.,0.,.33,26.13,49.03,49.76),(30.,0.,1.54,25.27,47.3,48.05),
            (34.,.22,3.14,24.17,43.98,46.13),(37.,.35,5.7,23.19,42.03,42.6),
            (41.,.31,7.96,22.29,40.68,39.72),(47.,.4,11.27,21.91,39.04,36.8),
            (54.,.27,13.,21.48,36.78,35.07),(64.,.07,13.7,21.33,34.27,34.21),
            (74.,0.,13.8,22.67,34.64,35.09)],'cloth',.756,132,90)
        self.P=P
        def cap_height(a):
            return 36.15-18.27*abs(sin(a))**2.34+.72*cos(4*a)*ga(a/.76)
        def capPt(t,v,extra=0.):
            a=mix(-1.386,1.386,t)
            z=mix(15.37,cap_height(a),v)
            x,y,u=P.at(a,z)
            d=.861+.817*v*(1-v)
            return x+(d+extra)*sin(a),y-(d+extra)*cos(a),u+.11+extra*v
        b.panel('Vamp | reinforced toe',capPt,'cloth',72,28,thickness=.96)
        s=[capPt(t,1,.01-1.06*smooth(.063,0,min(t,1-t))) for t in series(0,1,112)]
        b.line('Vamp | raised seam',s,.593,'welt',1)
        b.stitch('Vamp | twin needle',[[capPt(t,1.-1.2/max(3.75,cap_height(mix(-1.386,1.386,t))-15.4),.094) for t in series(.02,.98,116)],
                                    [capPt(t,1.-2.62/max(3.86,cap_height(mix(-1.386,1.386,t))-15.4),.103) for t in series(.08,.92,104)]],r=.174,pitch=1.879)
        for k in LR:
            def flank(u,v,extra=0):
                a=k*(mix(.85,2.78,u)-.19*v)
                z=mix(16.12,31.7+5.56*sin(u*1.68*pi)-12.68*ga((u-.217)/.26),v)
                x,y,z=P.at(a,z)
                h=.734+extra-1.19*smooth(.117,.0,u)
                return x+h*sin(a),y-h*cos(a),z
            b.panel('Quarter | outer reinforcement'+grp(k),flank,'rib',46,12,flip=k<0,thickness=1.22)
            b.line('Quarter | edge',[flank(t,1) for t in series(0,1,82)],.427,'welt',1)
            b.stitch('Quarter | stitch',[[flank(t,.88,.11) for t in series(0,1,88)]],r=.156,pitch=1.91)
        heel=[]
        for j in LR:
            heel.append([P.at(pi+j*.173,z) for z in series(15,60,38)])
        b.lines('Heel counter | rails',heel,.723,'rib',1)
        b.stitch('Heel counter | stitching',[[P.at(pi+j*.131,z) for z in series(15,60,38)] for j in LR],r=.214,pitch=1.85)
        self.lace()
        self.frost()
    def lace(self):
        b=self.b;P=self.P
        def top(x,z,off=0):
            y=P.front(x,z,strict=False)
            dx=(P.front(x+.12,z,strict=False)-P.front(x-.12,z,strict=False))/.24
            dz=(P.front(x,z+.12,strict=False)-P.front(x,z-.12,strict=False))/.24
            n=Vector((dx,-1,dz)).normalized()
            return Vector((x,y,z))+n*off,n
        def T(u,v):
            x=(u-.5)*(23.81+v*1.23)
            z=35.15+27.64*v+.39*cos(u*tau)
            return top(x,z,.739+.67*sin(pi*u))[0]
        b.panel('Tongue | padded',T,'rib',35,48,thickness=1.4)
        for k in LR:
            def guard(u,v):
                x=k*(6.89+10.46*u+1.34*v)
                z=35.63-5.37*u+v*31.68+1.54*ga(u/.19)+2.3*ga((u-1.)/.173)*ga(v/.15)
                return top(x,z,1.92+.163*sin(pi*u))[0]
            b.panel('Eyestay'+grp(k),guard,'welt',22,34,flip=k<0,thickness=2.22,bevel=.196)
            b.line('Eyestay | border'+grp(k),[guard(0,u) for u in series(1,0,41)]+[guard(t,0) for t in series(.05,1,19)]+[guard(1,u) for u in series(.04,1,23)],.396,'rib',1)
            b.stitch('Eyestay | needle'+grp(k),[[guard(.12,v) for v in series(.036,.91,51)],[guard(.887,v) for v in series(.036,.91,51)]],r=.169,pitch=1.65)
            for j,z in enumerate([37.8,45.27,52.94,60.33]):
                c,n=top(k*(12.16+j*.44),z,2.29)
                b.disc('Grommet'+grp(k),c,2.5,.73,'metal',n,.3,28)
                b.line('Grommet | rolled edge',circ(c+n*.34,2.24,normal=tuple(n),count=32),.416,'trim',1)
                b.disc('Grommet | well',c+n*.365,1.69,.191,'welt',n,.061,24)
        def cross(a,h1,h2,idx):
            out=[]
            for t in series(0,1,26):
                x=a*mix(-12.12-idx*.42,12.16+idx*.42,t)
                z=mix(h1,h2,t)+(1.483 if not idx else .85)*sin(pi*t)
                lift=1.82+1.5*sin(pi*t)**.75+.27*cos(tau*t)
                if idx and a>0:lift+=sin(pi*t)*2.07
                p,n=top(x,z,lift)
                out.append((*p,1.18,1.051))
            b.tube('Lace | crossing',out,'trim',Z,16,1)
            b.stitch('Lace | grain',[[tuple(Vector(p[:3])+Vector((0,-.616,.687))) for p in out]],r=.132,pitch=1.12)
        cross(1,37.8,37.8,0)
        for i in [1,2,3]:
            for k in LR:cross(k,37.8+(i-1)*7.53,37.8+i*7.53,i)
    def frost(self):
        b=self.b;rg=random.Random(52289+self.k);R=rg.uniform
        lumps=[]
        def crystal(x,y,z,r):
            out=[]
            for j in range(1,6):
                a=(j-3)*pi/5.
                out.append([(x+cos(a)*sin(t)*r,y-cos(a)*cos(t)*r,z+sin(a)*r*R(.76,1.13)) for t in series(0,tau,6)[:-1]])
            lumps.append(out)
        for j in range(25):
            t=R(-.18,.18)
            for _ in range(rg.randint(5,17)):
                u=t+rg.gauss(0,.0088)
                x,y=self.sole(u,R(1.75,3.05));h=R(.21,1.07)
                crystal(x,y,15.78+.568*self.raiseup(y)+h*.47,h)
        for j in range(54):
            a=R(-.81,.81);z=R(17.8,32)
            if z>36.-17*sin(a)**2:continue
            x,y,z=self.P.at(a,z)
            crystal(x+sin(a)*1.09,y-cos(a)*1.09,z+.18,R(.094,.31))
        uvcloud(b,'Snow | a dusting along the welt',lumps,'trim')
def boots(b):
    for k in LR:
        shoe=Snowshoe(b,k)
        shoe.treadmill();shoe.last()
def gear(b,stage='all'):
    legs(b);boots(b)

class Overpants:
    # Developed vertical length. Raising the front edge over the laces shortens it on the body.
    low=30
    high=211
    join=168.
    def __init__(self,b):
        self.b=b
        self.cut=Track([(30,38.41,12.71,36.63,51.34),(32.,38.31,12.76,37.47,52.05),(36,38.04,13.12,38.25,52.48),
            (42,38.11,13.74,38.35,52.9),(49,38.7,13.02,37.35,50.81),
            (54,38.64,12.78,36.61,49.74),(61,39.29,12.93,38.36,51.76),
            (67,38.72,13.11,38.58,51.79),(75,37.58,11.82,36.64,50.34),
            (85,35.43,11.28,34.4,47.31),(93,35.06,11.04,34.53,47.35),
            (108,35.21,10.48,35.69,49.28),(119,34.21,8.34,35.01,48.15),
            (134,32.39,6.29,33.04,46.74),(148,30.67,3.56,31.53,44.32),
            (165,28.89,.77,28.97,41.08),(181,26.14,-.18,26.53,38.31),
            (194,23.71,-.31,23.62,36.42),(202,22.56,-.51,22.13,35.27),(211,20.21,-.35,20.13,33.29)])
    def pos(self,k,a,z):
        c,y,w,d=self.cut(z)
        S=sin(a);C=cos(a);front=max(0.,C);back=max(0.,-C)
        q=ang(a);sgn=1 if k>0 else -1
        # Lower ankle: an upturned hem resting against the vamp, not a horizontal cut.
        lift=-7.01+23.43*front**2.119+1.48*sin(2*a+.47*k)+1.19*k*S
        dz=lift*smooth(96,30,z)+.476*k*smooth(122,43,z)
        # Offset troughs beneath the knee cap and immediately over the shoe.
        # They travel around the leg with slightly different phase on each side.
        depth=0.
        crease=51.78+2.36*S-4.07*sin(2*a+.828*k)-1.09*k*C
        centre=(z-crease)
        weight=(.84+.16*cos(2*a+1.26*k))
        depth+=weight*(-4.25*ga(centre/5.09)+1.86*ga((centre-10.04)/8.18)+1.31*ga((centre+7.62)/6.4))
        dz-=2.62*weight*ga((centre-6.83)/8.16)
        mid=81.27-10.81*sin(a+.466*k)+6.81*sin(2*a-1.12*k)
        weight=.61+.39*cos(a*.0+1.43*k+2*a)**2
        depth-=4.89*ga((z-mid)/6.6)*weight
        depth+=2.63*ga((z-mid+9.87)/8.45)*weight
        dz-=2.43*ga((z-mid+4.1)/6.6)*weight
        # Pull across the knee, and the vertical tension line ending at the cargo pocket.
        phase=108+14.4*sin(a-.787*k)+4.54*sin(3*a-.65)
        depth+=3.4*ga((z-phase)/9.66)-2.7*ga((z-phase-12.1)/6.93)
        depth+=.91*sin(a*5+.055*z+k)*ga((z-96)/56.)+.612*cos(a*7+.88*sin(z/18))*ga((z-105)/61.)
        depth-=1.73*ga((q-1.24-.0082*(z-145))/.195)*ga((z-137)/30.42)
        depth+=1.24*sin(6*a+.72*k+.039*z)*smooth(90,145,z)
        depth-=1.1*ga((q-.19+.075*sin(z*.038))/.157)*ga((z-162)/39)
        depth+=1.164*ga((q-.65-.77*sin((z-75)*.042))/.43)*ga((z-65)/16)
        depth-=1.93*ga((q+.426+.016*(z-81))/.33)*ga((z-77)/14.5)
        depth*=1.-.518*smooth(.26,.994,S)*ga((z-66.75)/16.6)
        depth-=.86*smooth(.33,.93,S)*ga((z-66.9)/8.64)
        depth*=smooth(29,40,z)*smooth(196,157,z)
        # Measure inner-leg pressure at the tangent rather than clipping the mesh to a plane.
        x=c+(w+depth)*spow(S,.91)-smooth(.76,1,-S)*(2.61+1.86*smooth(35,63,z))
        if x<8:x=.016+log1p(exp((x-.043)*.896))/.896
        dy=-(d+depth)*spow(C,.912)
        v=smooth(132,self.join,z)
        if v>0:
            t=ang(a-pi/2)
            phi=min(pi/2,max(-pi/2,t*2/3))
            X=spow(cos(phi),.932)*(c+w+depth)
            Y=spow(sin(phi),.923)*(d+depth)
            Y-=copysign((2.55*ga(X/3.68)+.72*ga(X/8.21))*smooth(210,182,z),Y)
            if abs(t)>=pi*.75-1e-6:
                X=0.
                # Make a shared crotch curve with the same y on each side.
                Y=copysign((d-3.27*smooth(210,182,z))*(pi-abs(t))/(pi*.25),t)
                Y*=1.-.043*sin((pi-abs(t))*4)
            x=mix(x,X,v);dy=mix(dy,Y,v)
        return (k*x,y+dy,z+dz)
    def surface(self,k,a,z,off=.0):
        p=Vector(self.pos(k,a,z))
        if off:
            D=Vector(self.pos(k,a+.003,z))-p;U=Vector(self.pos(k,a,z+.021))-p
            p+=D.cross(U).normalized()*k*off
        return tuple(p)
    def build(self):
        b=self.b;b.set('20   Overtrousers • 雪裤主体')
        # A single trouser shell with common yoke and saddle, returned over both boots.
        rows=profileheights([(30,42,17),(42,80,59),(80,138,58),(138,self.join,36),(self.join,211,37)])
        sides=176;hn=3*sides//4
        vs=[];fs=[];lookup={}
        for k in LR:
            for j,z in enumerate(rows):
                for i in range(sides):
                    if i>hn and z>self.join:break
                    key=k,j,i
                    if k>0 and z>=self.join and (i==0 or i>=hn):
                        lookup[key]=lookup[-1,j,i]
                        continue
                    a=i*tau/sides-pi*.25
                    p=self.pos(k,a,z)
                    lookup[key]=len(vs)
                    vs.append(p)
            for j,z in enumerate(rows[:-1]):
                for i in range(sides if z<self.join else hn):
                    f=tuple(lookup[k,j+t,(i+u)%sides] for u,t in ((0,0),(1,0),(1,1),(0,1)))
                    fs.append(f if k==1 else f[::-1])
            def addrow(i,a,z,dep,up):
                x,y,zz=self.pos(k,a,z)
                # Return across the hem and under the tongue. The boot occupies the inner cavity.
                vs.append((x-k*dep*spow(sin(a),.95),y+dep*spow(cos(a),.9),zz+up))
            prev=[lookup[k,0,i] for i in range(sides)]
            for z,depth,rise in [(30,.54,-.91),(30,1.61,-1.53),(30,2.6,-1.72),(30,3.83,-1.5),(30,5.81,-.69),(30,6.81,.12),(31,7.71,.74),(34,8.21,1.18),(40,10.6,0),(49,15.1,0),(60,19.2,0)]:
                this=list(range(len(vs),len(vs)+sides))
                for i in range(sides):addrow(i,tau*i/sides-pi/4,z,depth,rise)
                for i in range(sides):
                    i2=(i+1)%sides;face=this[i],this[i2],prev[i2],prev[i]
                    fs.append(face if k>0 else face[::-1])
                prev=this
            fs.append(tuple(prev[::-1] if k==1 else prev))
        j=len(rows)-1
        fs.append(tuple([lookup[1,j,i] for i in range(hn)]+[lookup[-1,j,i] for i in range(hn,0,-1)]))
        b.s.mesh('Snow pants | continuous saddle and rolled hems',vs,fs,b.mat('cloth'))
        for k in LR:
            self.panels(k);self.pocket(k)
    def panels(self,k):
        b=self.b;b.set('21   Front seams • 压线与裤脚')
        def at(a,z,h=.03):return self.surface(k,a,z,h)
        # All topstitching uses points evaluated on the deformed cloth.
        self.b.line('Cuff | ridge'+grp(k),[at(t,39.69,.08) for t in series(0,tau,191)],.252,'rib',1)
        self.b.stitch('Cuff | lock stitch'+grp(k),[[at(t,z,.116) for t in series(0,tau,201)] for z in (38.73,40.56)],r=.134,pitch=1.74)
        crease=95.73-2.34*k
        core=.217+.073*k
        def ridge(a):
            return crease-7.32*abs(sin(a-core))**1.413-5.7*smooth(.68,1.48,a)+2.7*sin(a*2.19+.31*k)
        def vertical(z):
            return core-.286*smooth(111,32,z)+.046*sin(z*.061+k)+.11*smooth(133,187,z)
        def side(z):
            return 1.52+.145*sin(z*.04+.3*k)
        def double(label,fn):
            paths=[fn(.68),fn(-.68)]
            b.line(label+' | pressed'+grp(k),fn(0),.335,'rib',1)
            b.stitch(label+' | twin needle'+grp(k),paths,r=.152,pitch=1.723)
        double('Knee',lambda d:[at(a,ridge(a)+d,.102) for a in series(-1.521,side(85),165)])
        double('Front panel',lambda d:[at(vertical(z)+d/34.,z,.093) for z in series(ridge(core),205,107)])
        double('Boot panel',lambda d:[at(vertical(z)+d/34.,z,.084) for z in series(30.1,ridge(core),108)])
        double('Outseam',lambda d:[at(side(z)+d/44.,z,.103) for z in series(30.2,205,166)])
        def rear(z):
            return mix(side(z),2.746-.19*sin((z-126)*.024),smooth(109,135,z)**.448)
        double('Back yoke',lambda d:[at(rear(z)+d/38.,z,.076) for z in series(109,199,112)])
        run=[at(pi*1.25,z,.102) for z in series(self.join,207,36)]
        b.line('Centre back'+grp(k),run,.362,'rib',1)
        b.stitch('Seat stitch'+grp(k),[[at(pi*1.25-.054,z,.114) for z in series(self.join,208,47)]],r=.148,pitch=1.53)
        def fly(z,h,t):
            f=smooth(self.join,self.join+5.2,z)
            return at(-pi*.25+h*f,z,mix(-.617,t,smooth(self.join,self.join+2.6,z)))
        run=[fly(z,.039,.085) for z in series(self.join,204,51)]
        b.line('Front fly'+grp(k),run,.312,'rib',1)
        b.stitch('Centre stitch'+grp(k),[[fly(z,.088,.138) for z in series(self.join+1.46,205,60)]],r=.144,pitch=1.6)
    def pocket(self,k):
        b=self.b;b.set('22   Patches • 雪裤侧袋')
        # A turned flap on a low-profile patch, partly covered by the mitten.
        def cut(u,v,off=0):
            a=.741+1.253*u+.06*(v-.5)
            z=145.4+35.6*v-2.53*sin(a*1.841)+2.82*ga(v/.19)*smooth(.35,.5,abs(u-.5))
            return self.surface(k,a,z,off+.59+.48*sin(pi*v)*sin(pi*u))
        def flap(u,v,off=0):
            a=.703+1.334*u+.027*v
            z=165.+15.45*v-1.69*sin(a*1.784)+1.92*ga(v/.102)*smooth(.35,.5,abs(u-.5))
            return self.surface(k,a,z,off+1.776+.876*(1-v))
        for F,m,n,dep in [(cut,'cloth','Patch',1.25),(flap,'trim','Folded flap',2.07)]:
            b.panel(n+grp(k),F,m,37,19,flip=k<0,thickness=dep,bevel=.287)
            ps=[]
            edge=rect(.5,.5,.987,.962,.048,8)
            for p,q in zip(edge,edge[1:]):
                for t in series(0,1,1+int(hypot(q[0]-p[0],q[1]-p[1])*27))[:-1]:
                    ps.append(F(mix(p[0],q[0],t),mix(p[1],q[1],t),.068))
            b.line(n+' | lip'+grp(k),ps+[ps[0]],.336,'rib',1)
            path=[]
            controls=rect(.5,.5,.914,.835 if n!='Patch' else .946,.066,6)
            for p,q in zip(controls,controls[1:]):
                for t in series(0,1,1+int(hypot(q[0]-p[0],q[1]-p[1])*27))[:-1]:
                    path.append(F(mix(p[0],q[0],t),mix(p[1],q[1],t),.115))
            b.stitch(n+' | needle'+grp(k),[path],r=.166,pitch=1.76)
def legs(b):
    Overpants(b).build()
