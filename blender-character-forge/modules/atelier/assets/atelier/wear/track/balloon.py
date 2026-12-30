"""bob's balloon-cut jogging trousers with a diagonally pieced yoke."""
from court import *
def balloon(b,stage):
    for k in LR:
        Sneaker(b,k,(-.81,38.1,-4.73),(6.26,17.59),(1.02,.97,1.006),'retro')
    if stage not in ('boot','shoe'):Jogger(b).build()
class Jogger:
    low=31
    high=204
    join=118.
    def __init__(self,b):
        self.b=b
        # x axis, y axis, width and depth for each plane through the fabric.
        self.cut=Track([(31.,37.23,5.2,29.41,38.11),(33.,37.52,5.14,31.84,39.49),(36.,37.76,4.81,33.28,41.61),
            (40.,37.48,4.37,34.63,42.7),(46.,38.41,3.17,36.41,43.76),(52.,40.51,1.47,39.77,45.37),
            (58.,42.67,-.83,42.41,46.56),(66.,43.14,-1.14,44.13,50.27),
            (78.,42.82,-2.06,43.14,52.76),(90.,41.62,-2.68,41.69,53.29),
            (103.,40.23,-1.22,39.77,52.51),(118.,38.49,-.41,38.46,50.34),(139.,35.67,.67,34.96,49.11),
            (154.,33.17,1.29,32.44,46.71),(169.,30.11,2.24,29.64,44.3),
            (182.,27.52,2.37,26.77,41.41),(193.,25.83,2.61,25.11,38.53),(204.,23.4,2.24,23.34,35.81)])
    def pos(self,k,a,z):
        c,y,w,d=self.cut(z)
        y-=10.19*ga((z-69.-k*7.41)/33.14)
        S=sin(a);C=cos(a);front=max(.0,C);back=max(.0,-C);q=ang(a)
        # Stacks on the instep. The transverse fold droops on the inside and
        # breaks midway down the panel. Fit both legs to the same saddle.
        lift=-.17+15.61*front**1.73+1.89*k*S-.31*back-2.34*sin(3*a+.43*k)
        yaw=(.15+.092*k)*smooth(94,31,z)
        dz=lift*smooth(83,31,z)-1.64*k*smooth(124,53,z)
        x0=45.21+2.53*sin(3*a-.11*k)+1.24*k*S
        t0=z-x0
        depth=1.93*ga((t0+6.33)/4.81)-3.79*ga(t0/4.37)+2.53*ga((t0-5.12)/6.79)
        depth*=.56+.45*front
        dz-=1.18*ga((t0-3.81)/7.22)
        x1=59.46+10.721*sin(a+.48)-1.84*k*C+3.33*sin(2*a-.63*k)
        t1=z-x1
        depth-=7.84*ga(t1/7.18)-3.91*ga((t1-10.12)/10.74)
        dz-=3.31*ga((t1-4.79)/10.41)
        depth+=4.34*ga((z-76.51+18.61*sin(a+.57)*k)/10.44)*front
        depth+=4.37*ga((z-88.+24.1*sin(1.21*a+.14)+5.2*k)/10.52)*ga((q-.24)/1.31)
        depth-=2.66*ga((z-105.+28.71*sin(a+.25)+5.2*k)/10.16)*ga((q-.19)/1.24)
        depth+=2.38*ga((z-52.4-7.46*sin(2*a+1.276*k))/6.94)*front
        depth-=4.61*ga((z-91.71+28.72*sin(a+.267)*k)/10.41)*front
        depth-=3.14*ga((z-97.34-24.8*sin(2*a-.84)*k)/12.11)*ga((q+.67)/.88)
        depth+=2.67*sin(3*a+z*.061+.144*k)*ga((z-132.)/48.41)
        depth+=1.23*sin(8*a+z*.013+k*.581)*ga((z-149.)/57.8)
        depth+=1.73*cos(6.*a+z*.05+k*.86)*ga((z-89.)/34.8)
        depth-=1.59*ga((q+.473-.014*(z-131.))/.171)*ga((z-147)/41.41)
        depth-=1.17*ga((q+.116+.11*sin(z*.071))/.11)*ga((z-146)/23.)
        depth+=2.11*sin(4.*a+1.63*sin(.037*z)+.41*k)*ga((z-64.)/22.97)*back
        depth-=3.34*ga((z-78.+15.*sin(2.14*a+.7*k))/9.871)*back
        depth-=2.71*ga((q-.073+.0051*(z-142.)*k)/.177)*ga((z-176.)/31.)
        depth*=smooth(33,49,z)*smooth(198,174,z)
        depth+=1.376*sin(a*19.+.87*k+z*.106)*smooth(55,32,z)+.719*cos(a*28.+.63*k)*smooth(43,33,z)
        w+=1.476*back*smooth(57,38,z)
        d+=5.31*back*smooth(71,34,z)+3.27*smooth(69,34,z)
        x=c+(w+depth)*spow(S,.936)-smooth(.77,1,-S)*(4.22*smooth(122,91,z)+2.43*smooth(68,51,z))
        dy=-(d+depth)*spow(C,.914)
        if yaw:x,dy=c+(x-c)*cos(yaw)-dy*sin(yaw),dy*cos(yaw)+(x-c)*sin(yaw)
        if x<8:x=.047+log1p(exp((x-.051)*.63))/.63
        v=smooth(86,self.join,z)
        if v:
            t=ang(a-pi/2)
            phi=min(pi/2,max(-pi/2,t*2/3))
            X=spow(cos(phi),.936)*(c+w+depth)
            Y=spow(sin(phi),.957)*(d+depth)
            Y-=copysign((2.63*ga(X/3.54)+.78*ga(X/8.02))*smooth(184.,143.,z),Y)
            if abs(t)>=pi*.75-1e-6:
                X=0.
                Y=copysign((d-3.41*smooth(184.,143.,z))*(pi-abs(t))/(pi*.25),t)
                Y*=1.-.14*sin((pi-abs(t))*4.)
            x=mix(x,X,v);dy=mix(dy,Y,v)
        return (k*x-1.243+.0173*z,y+dy,z+dz)
    def surface(self,k,a,z,off=.0):
        p=Vector(self.pos(k,a,z))
        if off:
            D=Vector(self.pos(k,a+.003,z))-p;U=Vector(self.pos(k,a,z+.021))-p
            p+=D.cross(U).normalized()*k*off
        return tuple(p)
    def build(self):
        b=self.b;b.set('20   Joggers • 灯笼裤')
        # A single trouser shell with common yoke and saddle, returned over both boots.
        rows=profileheights([(31,41,19),(41,81,69),(81,95,18),(95,self.join,33),(self.join,204,84)])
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
            for z,depth,rise in [(31,.54,-.91),(31,1.61,-1.53),(31,2.6,-1.72),(31,3.83,-1.5),(31,5.81,-.69),(31,6.81,.12),(31,7.71,.74),(34,8.21,1.18),(40,10.6,0),(49,15.1,0),(60,19.2,0)]:
                this=list(range(len(vs),len(vs)+sides))
                for i in range(sides):addrow(i,tau*i/sides-pi/4,z,depth,rise)
                for i in range(sides):
                    i2=(i+1)%sides;face=this[i],this[i2],prev[i2],prev[i]
                    fs.append(face if k>0 else face[::-1])
                prev=this
            fs.append(tuple(prev[::-1] if k==1 else prev))
        j=len(rows)-1
        fs.append(tuple([lookup[1,j,i] for i in range(hn)]+[lookup[-1,j,i] for i in range(hn,0,-1)]))
        b.s.mesh('Joggers | soft cotton fleece',vs,fs,b.mat('cloth'))
        for k in LR:
            self.seams(k)
            self.loop(k)
    def edge(self,k,z):
        return 1.136-.823*smooth(103.,194.,z)-.181*ga((z-116.)/26.)+.115*sin(.039*z+k*.93)
    def seams(self,k):
        b=self.b;b.set('21   Panel seams • 拼接与压线')
        def at(a,z,d=.0):return self.surface(k,a,z,d)
        def arch(a):
            rise=12.76*(1.-cos(a-.416))
            return 137.-6.8*k-1.19*rise/4.+6.9*sin(1.06*a-.244*k)+.91*cos(3.*a)
        # Match the rear seat and the double topstitch on each side.
        def hem(u,v):
            a=mix(-.25*pi,1.25*pi,u)
            z=max(self.join+.01,arch(a)*(1.-smooth(3.08,3.921,a))+128.4*smooth(3.08,3.921,a))
            z=mix(z,124.37,smooth(-.14,-.785,a))
            return at(a,z+v*2.33,.35+.244*cos(.51*pi*v))
        b.panel('Knee | yoke'+grp(k),lambda u,v:hem(u,2.*v-1.),'fold',157,9,flip=k<0,thickness=.74)
        for h in LR:
            b.line('Knee | piping'+grp(k),[hem(t,h) for t in series(.0,1.,159)],.322,'rib',1)
            b.stitch('Knee | lock stitch'+grp(k),[[hem(t,h*.562) for t in series(.0,1.,139)]],r=.146,pitch=1.457)
        def side(z,v,d=0):return at(self.edge(k,z)+.051*v,z,d+.49+.179*cos(.51*pi*v))
        b.panel('Leg | seam'+grp(k),lambda u,v:side(42.71+151.*v,2.*u-1.),'fold',9,157,flip=k<0,thickness=.97)
        for s in LR:
            b.line('Leg | piping'+grp(k),[side(z,s) for z in series(42.67,193.71,186)],.297,'rib',1)
            b.stitch('Leg | needle'+grp(k),[[side(z,s*.59,.127) for z in series(43.17,192.11,187)]],r=.156,pitch=1.579)
        b.line('Seat | seam'+grp(k),[at(1.25*pi,z,.081) for z in series(self.join,194.,89)],.483,'rib',1)
        b.stitch('Seat | twin'+grp(k),[[at(1.25*pi-.043,z,.151) for z in series(self.join,192.,73)]],r=.159,pitch=1.74)
        if k>0:
            b.line('Fly | centre',[at(-pi/4,z,.314) for z in series(self.join,193.,72)],.427,'rib',1)
            b.stitch('Fly | seam',[[at(-pi/4+.24*sin(t)+.047*j,169.-j*1.63+9.9*(1-cos(t)),.18) for t in series(0,pi*.5,31)]+[at(-pi/4+.24+.047*j,z,.184) for z in series(178.9-j*1.63,196.,16)] for j in (0,1)],r=.168,pitch=1.51)
        b.line('Casing | join'+grp(k),[at(a,38.7,.174) for a in series(0.,tau,203)],.437,'rib',1)
        b.stitch('Casing | needle'+grp(k),[[at(a,37.5,.161) for a in series(0.,tau,206)]],r=.169,pitch=1.49)
    def loop(self,k):
        # Brass eyelet piercing an extra circular pad, a laid cord with two fibres.
        b=self.b;b.set('22   Drawstring • 裤脚抽绳')
        z=52.11
        a=self.edge(k,z)
        p=Vector(self.surface(k,a,z,.4))
        u=(Vector(self.surface(k,a,z,1.4))-p).normalized()
        u=unitv((.653*k,-.463,-.729)).lerp(u,.262).normalized()
        b.disc('Port | patch'+grp(k),p,5.67,2.47,'cloth',u,.771,39)
        eyelet(b,'Port'+grp(k),p+u*1.07,u,4.13)
        C=p+2.68*u
        curve=[]
        for j,(x,y,h) in enumerate([(-.66,0,.4),(.53,-1.76,-1.823),(1.96,-3.19,-4.51),(3.72,-5.84,-9.47),
            (6.01,-8.4,-15.74),(9.34,-9.3,-20.14),(13.73,-8.93,-21.37),(17.87,-7.81,-19.87),
            (19.29,-6.31,-16.43),(17.07,-3.74,-11.74),(12.63,-2.19,-7.28),(6.86,-1.04,-3.56),
            (3.04,.13,-1.027),(1.34,.71,.63)]):
            curve.append(tuple(C+Vector((k*x,y,h+1.034*k*sin(pi*j/13.)))))
        b.line('Cord | core'+grp(k),curve,1.43,'rib',5,3)
        guide=hermite(curve,161)
        rings=list(frames(guide,Y))
        for j in range(7):
            b.line('Cord | plies'+grp(k),[tuple(c+(A*cos(t+j*tau/7.)+B*sin(t+j*tau/7.))*1.371) for t,(c,A,B) in zip(series(.0,4.17*tau,160),rings)],.113,'trim',1,0)
class Sneaker(Court):
    def eval(self,a,y):
        p=super().eval(a,y)
        p.z-=4.21*smooth(8.,41.,y)*smooth(10.,30.,p.z)
        return p
    def build(self):
        super().build()
        b=self.b
        for s in LR:
            def overlay(u,v,d=.0):
                a=s*(.318+1.243*u)
                y=mix(-35.+8.041*u+.674*cos(u*4.74),-27.13+11.42*u,v)
                return self.on(a,y,1.157+d+.229*sin(pi*v))
            b.panel('Trainer | toe piping',overlay,'rib',51,17,flip=s<0,thickness=1.617)
            b.line('Trainer | seam',[overlay(t,.0,.031) for t in series(.0,1,51)],.286,'rib',1)
            b.stitch('Trainer | heel stitch',[[overlay(t,.811,.113) for t in series(.0,1.,46)]],r=.149,pitch=1.42)
            def flank(u,v,d=.0):
                a=s*mix(.714,1.569,u)
                y=mix(18.73-17.6*u,32.11-19.71*u,v)
                return self.on(a,y,1.391+d+.139*sin(pi*v))
            b.panel('Trainer | panel',flank,'rib',36,31,flip=s<0,thickness=1.19)
            for v in (0,1):b.line('Trainer | stripe',[flank(t,v) for t in series(.0,1,39)],.321,'rib',1)
            b.stitch('Trainer | panel stitch',[[flank(t,v,.14) for t in series(.0,1.,51)] for v in (.087,.918)],r=.167,pitch=1.61)
            def face(u,v,d=0):
                a=s*mix(.333,.786,u)
                y=mix(-34.5+1.34*u,18.11,v)
                return self.on(a,y,1.12+d+.114*sin(pi*v))
            b.panel('Trainer | eyestay',face,'rib',31,58,flip=s<0,thickness=1.16)
            b.stitch('Trainer | eyestay stitch',[[face(t,v,.134) for v in series(.011,.971,41)] for t in (.081,.964)],r=.157,pitch=1.63)
