from derby import *
def brown(b,stage):
    for k in LR:
        d=Derby(b,k);d.treadmill();d.last()
    if stage not in ('boot','shoe'):
        Trouser(b).build()
        from nap import nap
        nap(b)
class Trouser:
    low=31.
    high=231.
    join=156.
    def __init__(self,b):
        self.b=b
        self.cut=Track([(31.,31.34,6.83,30.73,45.42),(34.,31.71,6.44,32.19,46.66),(38.,32.73,5.37,32.84,47.74),
            (42.,33.14,5.21,33.14,48.43),(47.,33.14,5.07,33.74,48.61),(54.,33.11,3.11,33.19,48.17),
            (62.,33.74,.89,34.31,48.43),(73.,35.67,-1.84,36.73,50.31),(89.,36.66,.77,36.81,51.66),
            (97.,36.14,2.09,35.13,51.23),(109.,35.63,3.17,34.46,51.57),(118.,35.18,4.11,33.93,51.94),
            (133.,34.41,5.31,33.41,51.38),(144.,33.14,5.97,32.51,49.96),(156.,32.13,5.91,31.43,48.13),
            (172.,29.93,5.37,29.23,45.74),(186.,28.43,4.81,27.93,43.39),(192.,27.61,4.11,27.17,41.71),
            (200.,26.66,3.77,26.37,39.11),(211.,24.11,3.41,24.04,36.14),(221.,21.31,1.91,21.03,34.83),
            (231.,19.93,1.34,19.87,33.17)])
    def warp(self,a,z,k):
        q=.071*sin(2.*a+.623*k)*sin(.037*z)+.034*sin(7.*a+.061*z+k*.745)
        q+=.061*sin(2.*a+.013*z-k*.51)*ga((z-142)/52.)
        return 72.*(a+q)
    def wale(self,a,z,k):
        t=self.warp(a,z,k)
        # Velvet tufts have a rounded top and steeper sides.
        q=.5+.5*cos(t)
        return q**.461
    def pos(self,k,a,z):
        c,y,w,d=self.cut(z)
        y-=8.21*ga((z-62.)/28.17)+5.11*ga((z-97.)/31.22)
        d+=2.13*smooth(77.,30.,z)
        S=sin(a);C=cos(a);front=max(0.,C);back=max(0.,-C)
        q=ang(a)
        # Bias the ankle tube to follow the outward tilt of the shoes.
        yaw=(.043+.052*k)*smooth(82.,30.,z)
        lift=-2.71+20.11*front**1.53+2.41*sin(2.*a-.51*k)+1.61*k*S-3.21*back
        dz=lift*smooth(98,30,z)+1.93*k*smooth(132,43,z)
        x0=51.74+2.513*S-4.14*sin(2*a+.48*k)-1.24*k*C
        t0=z-x0
        depth=(-6.86*(1.-.352*back)*ga(t0/6.08)+3.73*ga((t0-7.56)/6.77)+2.01*ga((t0+6.21)/5.17))
        dz-=4.18*ga((t0-4.73)/7.45)
        x1=71.49-7.56*sin(a+.91*k)+6.84*sin(2*a-.7*k)+2.43*sin(3*a+.64*k)
        t1=z-x1
        depth-=7.91*ga(t1/7.36)-3.63*ga((t1-11.1)/10.49)
        dz-=3.77*ga((t1-4.31)/10.66)
        x2=89.41+14.51*sin(a+.648*k)+3.31*sin(2*a-.41)
        depth+=4.14*ga((z-x2)/10.71)-3.87*ga((z-x2-13.61)/7.74)
        depth+=1.51*sin(4*a+.051*z+k)*ga((z-114.5)/38.)
        depth+=1.37*cos(8*a-.51*sin(z*.067))*ga((z-93)/53.)
        depth+=.87*sin(9*a+.61*k-.008*z)*smooth(92,124,z)
        depth-=1.16*ga((q-1.27-.0051*(z-136))/.201)*ga((z-132)/36.33)
        depth-=1.55*ga((q+.107+.18*sin(z*.071))/.097)*ga((z-146)/32.)
        depth-=2.27*ga((q+.46+.017*(z-94))/.358)*ga((z-92)/19.31)
        depth+=1.03*ga((q+.413-.023*(z-67))/.35)*ga((z-62)/22.)
        depth+=3.61*ga((t0-10.)/6.07)*ga((q-.11)/.917)
        depth-=4.51*ga((z-62.11+6.47*sin(1.91*a+.57*k))/4.58)*ga((q+.033)/.84)
        depth-=2.63*ga((z-92.+10.63*sin(a+.64*k))/5.4)*ga((q-.134)/.614)
        depth+=1.67*sin(7.6*a+z*.083)*ga((z-112.)/36.)*ga((q+.44)/1.12)
        depth+=2.27*ga((z-125.+7.48*sin(a-1.28))/16.)*ga((q+.1)/1.151)
        depth*=smooth(31,43,z)*smooth(221,177,z)
        depth+=1.89*ga((z-94.+11.21*sin(a-.317*k))/17.34)
        depth+=.917*sin(.085*z+1.31*k+a*6.)*ga((z-122.)/36.)
        depth+=1.07*smooth(184.,124.,z)*ga((q+.217)/.146)*cos(.147*z)
        depth+=2.47*ga((z-54.4)/9.437)*back**2
        depth+=1.23*ga((z-66.1)/8.131)*back**2
        # The upper edge of the side panel cups the hand below the slanted welt.
        u=sat((q-.274)/1.217)
        mouth=220.73-13.37*u-3.71*sin(pi*u)
        depth+=7.24*ga((q-.771)/.521)*smooth(.08,.29,q)*smooth(1.61,1.34,q)*smooth(1.3,3.41,mouth-z)*ga((mouth-z-3.81)/11.11)
        depth-=.84*ga((q-.931)/.46)*ga((z-175.)/13.)
        depth+=.91*sin(8*a+k+z*.037)*ga((z-172.)/29.)
        depth+=2.17*ga((q-1.13+(.037*z-6.31))/.31)*ga((z-161.)/31.)
        depth+=.477*cos(21.*a+z*.196)*ga((z-44.)/17.71)
        side=.986+.051*cos(z*.067+.61*k)
        depth-=.77*ga((q-1.499+.031*cos(z*.036))/.061)
        pressure=smooth(-.99,-.71,S)*smooth(.01,.161,abs(a+pi*.25)+smooth(164.,114.,z))*smooth(.014,.137,abs(a-1.25*pi)+smooth(164.,114.,z))
        depth+=(self.wale(a,z,k)-.561)*(.613+.111*sin(a*4.0+.717*k))*pressure
        depth+=.567*sin(a*19.+1.07*k)*smooth(43,32,z)
        # Measure inner-leg pressure at the tangent rather than clipping the mesh to a plane.
        x=c+(w+depth)*spow(S,.91)-smooth(.76,1,-S)*((1.41+1.31*smooth(35,63,z))*smooth(81,68,z))
        x-=smooth(.48,.962,-S)*(3.71+7.17*ga((z-51.)/27.)+2.71*ga((z-121.)/37.))
        if x<8:x=.016+log1p(exp((x-.043)*.896))/.896
        dy=-(d+depth)*spow(C,.912)
        if yaw:
            x,dy=c+(x-c)*cos(yaw)-dy*sin(yaw),dy*cos(yaw)+(x-c)*sin(yaw)
            if x<8:x=.031+log1p(exp((x-.044)*.636))/.636
        v=smooth(126,self.join,z)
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
        dy+=4.47*ga((z-62.)/11.71)*back**2
        w0=smooth(73.,37.,z)*back
        x+=.634*S*w0
        return (k*(x-.819*smooth(-.31,-.73,S)*smooth(106.,76.,z)*smooth(.03,1.1,x))-1.713+.0132*z,y+dy+1.73*w0*back,z+dz)
    def surface(self,k,a,z,off=.0):
        p=Vector(self.pos(k,a,z))
        if off:
            D=Vector(self.pos(k,a+.003,z))-p;U=Vector(self.pos(k,a,z+.021))-p
            p+=D.cross(U).normalized()*k*off
        return tuple(p)
    def build(self):
        b=self.b;b.set('20   Corduroy • 灯芯绒长裤')
        # A single trouser shell with common yoke and saddle, returned over both boots.
        rows=profileheights([(31,41,17),(41,81,63),(81,95,18),(95,self.join,67),(self.join,231,73)])
        sides=576;hn=3*sides//4
        vs=[];fs=[];lookup={};tex=[]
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
                    vs.append(p);tex.append((self.wale(a,z,k),self.warp(a,z,k)/72.,z))
            for j,z in enumerate(rows[:-1]):
                for i in range(sides if z<self.join else hn):
                    f=tuple(lookup[k,j+t,(i+u)%sides] for u,t in ((0,0),(1,0),(1,1),(0,1)))
                    fs.append(f if k==1 else f[::-1])
            def addrow(i,a,z,dep,up):
                x,y,zz=self.pos(k,a,z);tex.append((self.wale(a,z,k),self.warp(a,z,k)/72.,z))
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
        o=b.s.mesh('Cords | whole cut',vs,fs,b.mat('cloth'))
        data=o.data.attributes.new(name='Weft',type='FLOAT_VECTOR',domain='POINT')
        data.data.foreach_set('vector',np.asarray(tex,dtype=np.float32).reshape(-1))
        for k in LR:
            self.panels(k)


    def panels(self,k):
        b=self.b
        def seam(t):
            return self.surface(k,1.499-.031*cos(.036*t),t,.397)
        b.line('Outseam | piping'+grp(k),[seam(z) for z in series(33.,221.,292)],.51,'fold',1,2)
        b.stitch('Outseam | lockstitch',[[self.surface(k,1.532-.031*cos(z*.036),z,.263) for z in series(34.,218.,297)]],r=.137,pitch=1.971)
        def arc(a,z):
            return Vector(self.surface(k,a,z,.314))
        b.stitch('Hem | set',[[arc(a,34.713) for a in series(-pi/4,1.75*pi,397)]],r=.211,pitch=2.11)
        # A reinforced, slightly gaping pocket mouth.
        def mouth(u,v,d=0.):
            a=.274+1.217*u+.034*sin(pi*u)
            z=220.73-13.37*u-3.71*sin(pi*u)-.74-v*3.37
            x,y,zz=self.surface(k,a,z)
            p=.3333333*sum((Vector(self.surface(k,a+v1,z)) for v1 in [-.021,0.,.021]),Vector((0.,0.,0.)))
            N=Vector((k*sin(a),-cos(a),.13))
            return p+N*(d+.46-4.31*smooth(.347,.0,u)-.57*smooth(.913,1.,u)+1.213*sin(pi*u)+.513*sin(pi*u)**.91*smooth(.0,.771,v))
        b.panel('Slant | opening'+grp(k),mouth,'rim',79,13,flip=k>0,thickness=1.76)
        b.line('Slant | fold'+grp(k),[mouth(u,.93,.04) for u in series(0.,1.,117)],1.11,'fold',1,2)
        b.line('Slant | inset'+grp(k),[mouth(u,.18,.07) for u in series(0.,1.,117)],.51,'cloth',1,2)
        b.stitch('Slant | side',[[mouth(u,.944,.991) for u in series(.03,.97,94)]],r=.169,pitch=1.67)
