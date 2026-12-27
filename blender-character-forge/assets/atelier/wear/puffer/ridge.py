"""winter. High, wheat-colour leather winter boots, pronounced welt and padded lace cover."""
from sew import *
class Ridge:
    def __init__(self,b,k):
        self.b=b;self.k=k
        b.set('18   Boots • 鞋楦与齿底')
        self.pivot=b.ctrl('Boot'+grp(k),(-1.63+38.76*k,-9.5,0),(0,0,6.48*k),7.)
        self.pivot.scale=(1.027,1.094,1.)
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
        return 2.23*smooth(-33,-54,y)**1.27+.48*smooth(39,53.9,y)+1.648*ga((y-9.51)/11.21)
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
        self.layer('Snow welt | rim',[(13.67,1.7),(13.93,.973),(14.27,.849),(15.23,1.04),(15.71,1.54),(16.,2.54)],'welt')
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
            (34.,.22,3.14,24.17,43.98,46.13),(37.,.35,5.7,23.19,42.03,41.3),
            (41.,.31,7.96,22.29,40.68,36.51),(47.,.4,11.27,21.91,39.04,29.26),
            (54.,.27,13.,21.48,36.78,25.24),(64.,.07,13.7,21.33,34.27,24.68),
            (78.,0.,13.8,23.3,34.64,24.27)],'cloth',.756,132,90)
        self.P=P
        def cap_height(a):
            return 34.14-16.47*abs(sin(a))**2.34+.72*cos(4*a)*ga(a/.76)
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
                z=mix(16.12,38.72+10.13*sin(u*1.68*pi)-15.62*ga((u-.217)/.26),v)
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
        b.pr('Ridge | leather cuff',[(63,0.,13.72,21.68,34.53,24.16),(66,0.,13.72,24.41,36.07,25.17),(73,0.,13.72,24.23,35.74,25.63),(77,0.,13.72,23.9,35.3,25.41),(79,0.,13.72,21.7,34.3,24.36)],'fold',.868,68,18)
        P=b.pr('Ridge | padded opening',[(71,0.,13.72,23.79,36.21,25.74),(73,0.,13.65,24.69,36.32,25.86),(77,0.,13.72,24.44,36.04,25.37),(80,0.,13.72,21.7,34.01,24.38)],'rib',.89,76,23)
        b.line('Ridge | lip',ringpath(P,75.81,.16),.457,'trim',1)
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
            z=32.25+38.86*v+.39*cos(u*tau)
            return top(x,z,.739+.67*sin(pi*u))[0]
        b.panel('Tongue | padded',T,'rib',35,48,thickness=1.4)
        for k in LR:
            def guard(u,v):
                x=k*(7.1+12.17*u+.79*v)
                z=32.78-5.14*u+v*39.46+1.54*ga(u/.19)+2.3*ga((u-1.)/.173)*ga(v/.15)
                return top(x,z,1.92+.163*sin(pi*u))[0]
            b.panel('Eyestay'+grp(k),guard,'welt',22,34,flip=k<0,thickness=2.22,bevel=.196)
            b.line('Eyestay | border'+grp(k),[guard(0,u) for u in series(1,0,41)]+[guard(t,0) for t in series(.05,1,19)]+[guard(1,u) for u in series(.04,1,23)],.396,'rib',1)
            b.stitch('Eyestay | needle'+grp(k),[[guard(.12,v) for v in series(.036,.91,51)],[guard(.887,v) for v in series(.036,.91,51)]],r=.169,pitch=1.65)
            for j,z in enumerate([34.21,40.18,46.15,52.12,58.09,64.06]):
                c,n=top(k*(13.43+j*.078),z,2.29)
                b.disc('Grommet'+grp(k),c,2.5,.73,'metal',n,.3,28)
                b.line('Grommet | rolled edge',circ(c+n*.34,2.24,normal=tuple(n),count=32),.416,'trim',1)
                b.disc('Grommet | well',c+n*.365,1.69,.191,'welt',n,.061,24)
        def cross(a,h1,h2,idx):
            out=[]
            for t in series(0,1,26):
                x=a*mix(-13.37-idx*.078,13.39+idx*.078,t)
                z=mix(h1,h2,t)+(1.483 if not idx else .85)*sin(pi*t)
                lift=2.21+1.72*sin(pi*t)**.75+.27*cos(tau*t)
                if idx and (a>0)==(idx%2==0):lift+=sin(pi*t)*2.27
                p,n=top(x,z,lift)
                out.append((*p,1.02,1.043))
            b.tube('Lace | crossing',out,'trim',Z,16,1)
            b.stitch('Lace | grain',[[tuple(Vector(p[:3])+Vector((0,-.616,.687))) for p in out]],r=.132,pitch=1.12)
        cross(1,34.21,34.21,0)
        for i in [1,2,3,4,5]:
            for k in LR:cross(k,34.21+(i-1)*5.97,34.21+i*5.97,i)
    def frost(self):
        b=self.b;rg=random.Random(58439+self.k);R=rg.uniform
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
        for j in range(128):
            a=R(-.81,.81);z=R(17.8,32)
            if z>36.-17*sin(a)**2:continue
            x,y,z=self.P.at(a,z)
            crystal(x+sin(a)*1.09,y-cos(a)*1.09,z+.18,R(.13,.452))
        for _ in range(7):
            a=R(-.411,.411);z=R(22.7,31.97)
            for l in range(rg.randint(8,22)):
                phi=a+rg.gauss(0,.079)
                x,y,v=self.P.at(phi,z+rg.gauss(.0,.88))
                crystal(x+sin(phi)*1.02,y-cos(phi)*1.11,v+.21,R(.26,.971))
        uvcloud(b,'Snow | a dusting along the welt',lumps,'trim')
def boots(b):
    for k in LR:
        shoe=Ridge(b,k)
        shoe.treadmill();shoe.last()
def cargo(b,stage):
    if stage not in ('shoe','boot'):legs(b)
    if stage!='leg':boots(b)
class Overpants:
    # Developed vertical length. Raising the front edge over the laces shortens it on the body.
    low=30
    high=211
    join=159.
    def __init__(self,b):
        self.b=b
        self.cut=Track([(30,37.18,1.67,34.01,43.61),(32.,37.41,1.68,35.5,44.58),(35.,37.82,1.81,37.33,46.31),
            (42,38.17,1.06,39.1,47.63),(52.,37.95,.42,38.81,48.46),(62.,37.75,-2.7,37.11,49.14),
            (70,37.61,-3.11,37.23,48.29),(82,39.46,-3.73,40.12,50.69),(96,40.44,-2.95,40.72,52.71),
            (109,38.61,-1.13,38.76,50.46),(121,37.34,1.82,37.27,50.08),(134,35.17,2.9,35.41,49.51),
            (143,34.37,2.96,34.54,47.9),(153,33.65,1.33,33.72,46.26),(163,32.95,.737,32.93,44.29),
            (171,31.73,.47,31.75,43.66),(181,29.89,.16,29.74,42.92),(192,28.93,.33,28.89,41.12),
            (202,26.28,.56,25.88,38.67),(211,25.16,1.6,24.6,36.58)])
    def pos(self,k,a,z):
        c,y,w,d=self.cut(z)
        S=sin(a);C=cos(a);front=max(0.,C);back=max(0.,-C)
        q=ang(a);sgn=1 if k>0 else -1
        # Bellows over the instep and a diagonal crease at each knee.
        lift=6.32+25.7*front**2.08+1.91*sin(2*a-.347*k)+1.62*k*S
        dz=lift*smooth(114,30,z)+.639*k*smooth(120,43,z)
        x0=52.12+2.69*S-7.94*sin(2*a+.64*k)-.54*k*C
        t0=z-x0
        depth=(-5.64*ga(t0/5.84)+2.21*ga((t0-9.28)/7.7)+.73*ga((t0+6.67)/5.34))
        dz-=3.48*ga((t0-4.71)/8.75)
        x1=72.24-11.23*sin(a+.67*k)+4.85*sin(2.6*a-.77*k)
        t1=z-x1
        depth-=6.32*ga(t1/6.13)-3.36*ga((t1-10.34)/7.81)
        dz-=3.11*ga((t1-4.13)/10.44)
        x2=97.43+13.34*sin(a+.51*k)+3.71*sin(2*a-.41)
        depth+=3.64*ga((z-x2)/9.63)-3.91*ga((z-x2-10.1)/6.9)
        depth+=1.64*sin(4*a+.051*z+k)*ga((z-114.5)/45.)
        depth+=1.16*cos(8*a-.51*sin(z*.063))*ga((z-93)/58.)
        depth+=1.54*sin(7*a+.61*k-.0077*z)*smooth(96,143,z)
        depth-=1.67*ga((q-1.13-.0072*(z-145))/.238)*ga((z-132)/37.2)
        depth-=1.95*ga((q+.023+.15*sin(z*.067))/.123)*ga((z-154)/26.)
        depth-=2.27*ga((q+.46+.017*(z-94))/.358)*ga((z-92)/19.31)
        depth+=1.03*ga((q+.413-.023*(z-67))/.35)*ga((z-62)/22.)
        depth*=smooth(30,43,z)*smooth(192,151,z)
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
        return (k*x-4.22+.011*z,y+dy+2.38*back*back*ga((z-62.)/21.),z+dz)
    def surface(self,k,a,z,off=.0):
        p=Vector(self.pos(k,a,z))
        if off:
            D=Vector(self.pos(k,a+.003,z))-p;U=Vector(self.pos(k,a,z+.021))-p
            p+=D.cross(U).normalized()*k*off
        return tuple(p)
    def build(self):
        b=self.b;b.set('20   Field pants • 宽腿裤')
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
        b.s.mesh('Cargo | continuous saddle and rolled hems',vs,fs,b.mat('cloth'))
        for k in LR:
            self.panels(k);self.pocket(k)
    def panels(self,k):
        b=self.b;b.set('21   Knee • 膝盖与外缝')
        def at(a,z,h=.03):return self.surface(k,a,z,h)
        # All topstitching uses points evaluated on the deformed cloth.
        self.b.line('Cuff | ridge'+grp(k),[at(t,36.29,.08) for t in series(0,tau,191)],.252,'rib',1)
        self.b.stitch('Cuff | lock stitch'+grp(k),[[at(t,z,.116) for t in series(0,tau,201)] for z in (35.21,37.06)],r=.134,pitch=1.74)
        def side(z):
            return 1.647-.76*ga((z-81.)/40.)+.148*k*ga((z-49)/19.)+.09*sin(z*.055+k)
        def seam(a):
            return 111.37-8.11*sin(a-.17*k)**2+4.44*sin(2.14*a-.89*k)-2.23*k
        def double(label,fn):
            b.line(label+' | join'+grp(k),fn(0),.323,'rib',1)
            b.stitch(label+' | pair'+grp(k),[fn(-.78),fn(.74)],r=.177,pitch=1.636)
        double('Knee',lambda d:[at(a,seam(a)+d,.196) for a in series(-1.533,side(108),128)])
        double('Outseam',lambda d:[at(side(z)+d/47.,z,.152) for z in series(30.1,203,216)])
        double('Yoke',lambda d:[at(a,168.12+6.31*sin(a)+d,.112) for a in series(1.67,1.249*pi,89)])
        run=[at(pi*1.25,z,.117) for z in series(self.join,209,45)]
        b.line('Centre back'+grp(k),run,.365,'rib',1)
        b.stitch('Seat stitch'+grp(k),[[at(pi*1.25-.054,z,.12) for z in series(self.join,208,47)]],r=.143,pitch=1.47)
        b.line('Front fly'+grp(k),[at(-pi*.25+.018,z,.113) for z in series(self.join,202,46)],.267,'rib',1)
    def pocket(self,k):
        b=self.b;b.set('22   Cargo • 风琴袋')
        def coord(u,v,h=0,cap=False):
            a=.916+1.131*u-.049*v
            z=128.22+45.62*v-4.82*cos(a)+2.22*smooth(.41,.51,abs(u-.5))*ga(v/.087)
            # Rounded bellows and a stitched central pleat, backed by the leg itself.
            off=3.69+2.01*sin(pi*u)*sin(v*pi)-1.46*ga((u-.5)/.058)+1.48*ga((u-.45)/.067)
            off+=.51*sin(u*6.7+v*4.72+k)
            if cap:
                a=.895+1.195*u-.083*v
                z=153.12+20.54*v-4.5*cos(a)+1.58*smooth(.37,.5,abs(u-.5))*ga(v/.14)
                off=8.24-2.06*v+.83*sin(pi*u)+.51*cos(5*u+1.76*v)
            return self.surface(k,a,z,off+h)
        for s in (0,1):
            label='Pocket | bellow' if not s else 'Pocket | top flap'
            def panel(u,v,h=0):return coord(u,v,h,s)
            b.panel(label+grp(k),panel,'cloth' if s==0 else 'fold',54,41,flip=k<0,thickness=2.26,offset=-1,bevel=.48,segments=3)
            for u in (0.,1.):
                def edge(t,v):
                    P=Vector(panel(u,v))
                    Q=Vector(panel(u,v,-(6.4 if not s else 4.69)))
                    return mix(P,Q,t)
                b.panel(label+' side'+grp(k),edge,'cloth',6,37,thickness=.467)
            def turnunder(u,v):return panel(u,.012,-v*(6.4 if not s else 3.86))
            b.panel(label+' bottom'+grp(k),turnunder,'cloth',44,7,thickness=.622)
            def ring(d):
                path=[]
                for a,c in [(0,1),(1,2),(2,3),(3,0)]:
                    V=[(d,d),(1-d,d),(1-d,1-d),(d,1-d)]
                    for t in series(0.,1.,31)[:-1]:
                        path.append(panel(mix(V[a][0],V[c][0],t),mix(V[a][1],V[c][1],t),.127))
                return path+[path[0]]
            b.line(label+' piping'+grp(k),ring(.01),.461,'rib',1)
            b.stitch(label+' thread'+grp(k),[ring(.08 if s else .041)],r=.17,pitch=1.55)
            if not s:
                b.line('Cargo | dart'+grp(k),[panel(.469,v,.13) for v in series(.02,.877,32)],.359,'rib',1)
                b.stitch('Cargo | dart stitch'+grp(k),[[panel(.445,v,.149) for v in series(.01,.953,49)]],r=.184,pitch=1.66)
        from ice import Snowfall
        grains=Snowfall(b,4593+k);R=grains.rg.uniform
        for _ in range(44):
            a=R(-.413,1.271);z=R(80,109)
            grains.rub(self.surface(k,a,z,.14),R(.083,.414),None,1,.32)
        for _ in range(39):
            grains.rub(coord(R(.14,.873),R(.834,1.01),.13,True),R(.138,.605),None,1,.37)
        grains.flush('Pocket | traces'+grp(k))
def legs(b):Overpants(b).build()
