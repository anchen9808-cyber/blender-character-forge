from court import *
def cargo(b,stage):
    for k in LR:Court(b,k,(.51,36.14,-1.41),(4.1,11.6),(1.,.986,1.),'deck')
    if stage not in ('boot','shoe'):legs(b)

class Fatigue:
    # Developed vertical length. Raising the front edge over the laces shortens it on the body.
    low=30
    high=233
    join=118.
    def __init__(self,b):
        self.b=b
        self.cut=Track([(30,35.22,9.67,33.38,44.86),(32.,35.59,9.11,34.18,45.61),(35.,35.93,8.8,35.66,46.57),
            (41,36.24,8.21,36.1,47.53),(49,37.31,7.41,37.17,47.81),(58,37.65,6.12,39.61,49.27),
            (66,38.31,5.81,39.83,51.47),(78,38.99,5.64,38.4,51.91),(88,38.83,6.41,37.3,51.83),
            (94,38.02,6.44,36.61,51.69),(104,36.92,6.37,35.46,50.76),(121,36.42,5.69,34.15,49.6),
            (139,35.33,4.3,32.23,48.36),(153,33.19,3.68,31.83,47.34),(169,30.65,3.2,29.92,46.15),
            (181,29.3,3.13,28.33,44.1),(193,27.91,3.21,26.89,41.81),(203,26.56,3,25.22,39.52),
            (211,25.4,3.44,24.77,39.02),(224,24.7,3.42,23.51,36.13),(233,23.6,3.83,22.41,32.1)])
    def pos(self,k,a,z):
        c,y,w,d=self.cut(z)
        y+=.24*smooth(94,32,z)
        d+=4.21*smooth(77,30,z)
        S=sin(a);C=cos(a);front=max(0.,C);back=max(0.,-C)
        q=ang(a);sgn=1 if k>0 else -1
        lift=-13.77+29.36*front**2.07+2.12*sin(2*a-.54*k)+1.93*k*S-3.31*back**1.6
        dz=lift*smooth(95,30,z)+1.97*k*smooth(132,43,z)
        x0=46.74+1.23*S-5.33*sin(2*a+.47*k)-1.21*k*C
        t0=z-x0
        depth=(-6.96*(1.-.47*back)*ga(t0/5.78)+3.71*ga((t0-8.36)/6.77)+.82*ga((t0+6.49)/5.07))
        dz-=4.38*ga((t0-4.73)/7.45)
        x1=69.12-7.46*sin(a+.91*k)+7.18*sin(2*a-.7*k)+2.38*sin(3*a+.64*k)
        t1=z-x1
        depth-=8.66*ga(t1/6.34)-4.48*ga((t1-11.1)/9.24)
        dz-=5.51*ga((t1-4.31)/10.66)
        x2=83.41+15.51*sin(a+.48*k)+2.31*sin(2*a-.41)
        depth+=3.21*ga((z-x2)/10.31)-2.54*ga((z-x2-11.1)/6.84)
        depth+=1.51*sin(4*a+.051*z+k)*ga((z-114.5)/38.)
        depth+=1.37*cos(8*a-.51*sin(z*.067))*ga((z-93)/53.)
        depth+=.87*sin(9*a+.61*k-.008*z)*smooth(92,124,z)
        depth-=1.16*ga((q-1.27-.0051*(z-136))/.201)*ga((z-132)/36.33)
        depth-=1.55*ga((q+.107+.18*sin(z*.071))/.097)*ga((z-146)/32.)
        depth-=2.27*ga((q+.46+.017*(z-94))/.358)*ga((z-92)/19.31)
        depth+=1.03*ga((q+.413-.023*(z-67))/.35)*ga((z-62)/22.)
        depth+=3.61*ga((t0-10.)/6.07)*ga((a-.11)/.917)
        depth-=4.51*ga((z-62.11+6.47*sin(1.91*a+.57*k))/4.58)*ga((q+.033)/.84)
        depth-=2.63*ga((z-92.+10.63*sin(a+.64*k))/5.4)*ga((q-.134)/.614)
        depth+=1.67*sin(7.6*a+z*.083)*ga((z-112.)/36.)*ga((q+.44)/1.12)
        depth*=smooth(30,41,z)*smooth(213,165,z)
        # Measure inner-leg pressure at the tangent rather than clipping the mesh to a plane.
        x=c+(w+depth)*spow(S,.91)-smooth(.76,1,-S)*((1.41+1.31*smooth(35,63,z))*smooth(81,68,z))
        if x<8:x=.016+log1p(exp((x-.043)*.896))/.896
        dy=-(d+depth)*spow(C,.912)
        v=smooth(89,self.join,z)
        if v>0:
            t=ang(a-pi/2)
            phi=min(pi/2,max(-pi/2,t*2/3))
            X=spow(cos(phi),.932)*(c+w+depth)
            Y=spow(sin(phi),.923)*(d+depth)
            Y-=copysign((2.55*ga(X/3.68)+.72*ga(X/8.21))*smooth(224,193,z),Y)
            if abs(t)>=pi*.75-1e-6:
                X=0.
                # Make a shared crotch curve with the same y on each side.
                Y=copysign((d-3.27*smooth(224,193,z))*(pi-abs(t))/(pi*.25),t)
                Y*=1.-.043*sin((pi-abs(t))*4)
            x=mix(x,X,v);dy=mix(dy,Y,v)
        w0=smooth(73.,37.,z)*back
        x+=1.349*S*w0
        return (k*x+.51+.0122*z,y+dy+2.38*back*back*ga((z-62.)/21.)+3.72*w0*back,z+dz)
    def surface(self,k,a,z,off=.0):
        p=Vector(self.pos(k,a,z))
        if off:
            D=Vector(self.pos(k,a+.003,z))-p;U=Vector(self.pos(k,a,z+.021))-p
            p+=D.cross(U).normalized()*k*off
        return tuple(p)
    def build(self):
        b=self.b;b.set('20   Fatigues • 工装裤')
        # A single trouser shell with common yoke and saddle, returned over both boots.
        rows=profileheights([(30,41,19),(41,81,69),(81,95,18),(95,self.join,33),(self.join,233,101)])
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
        b=self.b;b.set('21   Seams • 折边与袋口')
        def at(a,z,h=.03):return self.surface(k,a,z,h)
        # On a double-needle machine, the seam extends past the pocket and into the turn-up.
        b.line('Cuff | ridge'+grp(k),[at(t,36.79,.08) for t in series(0,tau,191)],.267,'rib',1)
        b.stitch('Cuff | lock stitch'+grp(k),[[at(t,z,.168) for t in series(0,tau,221)] for z in (35.08,37.53)],r=.172,pitch=1.646)
        def side(z):
            return 1.484-.345*ga((z-63.)/33.)+.134*k*ga((z-49)/17.)+.11*sin(z*.047+k)
        b.line('Outseam | join'+grp(k),[at(side(z),z,.128) for z in series(30.1,219.,216)],.414,'rib',1)
        b.stitch('Outseam | twin needle'+grp(k),[[at(side(z)+v*.036,z,.131) for z in series(30.1,218.,199)] for v in LR],r=.178,pitch=1.75)
        b.line('Seat | join'+grp(k),[at(1.25*pi,z,.167) for z in series(self.join,222.,116)],.381,'rib',1)
        b.stitch('Seat | twin'+grp(k),[[at(1.25*pi-.046,z,.143) for z in series(self.join,221.,98)]],r=.182,pitch=1.66)
        if k>0:
            b.line('Fly | placket',[at(-.25*pi,z,.137) for z in series(self.join+.1,218.,89)],.377,'rib',1)
            path=[]
            for j in range(2):
                path.append([at(-.25*pi+.307*sin(t)+.037*j,166.-j*1.86+11.7*(1-cos(t)),.161) for t in series(0,pi*.5,29)]+[at(-.25*pi+.307+.037*j,z,.165) for z in series(177.7-j*1.86,217.,29)])
            b.stitch('Fly | tack',path,r=.182,pitch=1.61)
        def rim(u,v,d=0):
            a=1.064+.613*u
            x=54.37*sin(a)+1.22+2.13*cos(.5*pi*u)+v*.517
            y=2.53-40.14*cos(a)-14.76*ga((u+.123)/.645)-.82*v
            z=201.39-11.33*u+2.87*v
            return Vector((k*(x+.711*d)+3.03,y-.721*d,z))
        def slope(u,v):
            z=201.49-11.33*u-39.91*v
            a=.817+.813*u
            foot=Vector(at(a,z,-.68+1.743*(1.-u*u)*sin(v*pi)))
            pt=rim(u,0.,-.86)
            pt.z=z
            return mix(pt,foot,smooth(-.095,.948,v))
        disk(b,'Inset | channel'+grp(k),rim,54.41,5.72,1.82,'fold',4.36,.514,1.56,.167,1.11,k<0,29,'rib')
        b.panel('Inset | skirt'+grp(k),lambda u,v:slope(2*u-1,v),'cloth',79,43,flip=k>0,thickness=1.39)
        for h in LR:
            def close(v,t):
                q=slope(h,t)
                return mix(q,Vector(at(.817+.813*h,q.z,-.64)),v)
            b.panel('Inset | return'+grp(k),close,'cloth',9,27,flip=h*k<0,thickness=.43)
    def pocket(self,k):
        b=self.b;b.set('22   Bellows • 工装风琴袋')
        # Bellows pleat sewn into both bag corners. The flap gets its own volume and bias.
        def field(u,v,d=0,top=False):
            a=.874+.753*u-.063*v+.024*sin(v*3.84)
            z=134.66+34.26*v-2.79*cos(a)+.782*u+.843*sin(a*1.13+v+k)
            if top:
                a=.807+.775*u-.021*v
                z=158.28+11.7*v-2.9*cos(a)+.811*u+.317*sin(6.*a+.4*k)
                f=11.67-2.57*v+1.28*cos(2.67*u)-3.87*smooth(.19,1,v)
            else:
                f=7.09-.94*v+.886*cos(3*u)
                f+=1.69*ga((u+.118)/.143)-1.31*ga((u-.006)/.058)
                f+=.726*sin(5.64*u-3.61*v*k+2.71)*ga((u+.42)/.833)+.766*cos(15.3*v+3.62*u)*ga((v+.742)/.26)
                f+=.76*sin(6.3*u+5.2*v+.63*k)+.83*cos(5.51*u-2.16*v)
                f-=1.12*ga((v+.8+.073*u)/.126)*ga((u-.2)/.91)
            # The patch is cut separately. Do not project the changing trouser
            # normals through the accordion pleat near the seat.
            p=sat((z-101.)/68.)
            x0=mix(37.24,31.22,p)
            w=mix(35.71,30.45,p)
            dep=mix(51.3,46.77,p)
            return k*(x0+(w+f+d)*sin(a))+.51+.0122*z,5.14-(dep+f+d)*cos(a),z+.631*sin(2.61*u-.36*k)
        def pouch(u,v,d=0):return field(u,v,d)
        def flap(u,v,d=0):return field(u,v,d,True)
        # Turn in the outside edge of the gusset.
        for h in LR:
            def side(u,v):
                tuck=1.89*ga((u-.484)/.217)
                p=pouch(h*(.987-.046*tuck),2.*v-1.,-14.34*u)
                return p
            b.panel('Bellows | return'+grp(k),side,'cloth',18,51,thickness=.641,flip=h*k<0)
            b.line('Bellows | raised rib'+grp(k),[side(.563,t) for t in series(0,1.,64)],.273,'rib',1)
        b.panel('Bellows | base'+grp(k),lambda u,v:pouch(2*u-1,-.963,-14.29*v),'cloth',53,9,flip=k>0,thickness=.613)
        disk(b,'Bellows | body'+grp(k),pouch,56.,68.52,3.913,'cloth',2.714,.737,1.68,.178,(1.97,3.1),k<0,47,'rib')
        b.line('Bellows | pleat'+grp(k),[pouch(-.066,v,.157) for v in series(-.99,.986,71)],.41,'rib',1)
        b.stitch('Bellows | pleat seam'+grp(k),[[pouch(-.116,v,.177) for v in series(-.937,.911,68)]],r=.171,pitch=1.71)
        disk(b,'Bellows | flap'+grp(k),flap,58.31,23.4,3.78,'fold',2.57,.672,1.654,.199,(1.52,2.91),k<0,37,'rib')
        b.line('Bellows | taped seam'+grp(k),[flap(u,.911,.0) for u in series(-.963,.962,59)],.819,'rib',1,2)
def legs(b):Fatigue(b).build()
