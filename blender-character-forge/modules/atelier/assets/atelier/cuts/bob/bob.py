"""Short bob. A high off-centre part, blunt micro-fringe and turned in ends.
The rear has a shorter underlayer so the volume clears the standing collar.
"""
from detail import *
clipspec=[(46.51,-58.63,87.93,36.,1.),(56.49,-50.23,71.24,33.,.954)]
def local(px,py,pz,tilt,j):
    O=Vector((px,py,pz))
    N=Vector((.63+.097*j,-.818+.093*j,.307-.143*j)).normalized()
    U=Vector((cos(radians(tilt)),.0,sin(radians(tilt))))
    U.y=-(N.x*U.x+N.z*U.z)/N.y
    U.normalize()
    V=N.cross(U).normalized()
    return O,N,U,V
def settle(no,arr):
    if no>456:return
    p=arr[...,:3]
    x,y,z=p[...,0],p[...,1],p[...,2]
    if no in (440,441,442,447,448,455):
        # In front of the ear, separate the small inward lock. Behind it pull back the rest.
        k=np.where(x>0.,1.,-1.)
        gain=np.where(k>0,1.,.541)*np.clip((np.abs(x)-35.)/14.,0.,1.)*np.exp(-((z-29.)/23.)**2)
        if no==448:
            cut=np.clip((61.-z)/32.,0.,1.)*np.clip((z+14.)/17.,0.,1.)
            cut=cut*cut*(3.-2.*cut)
            x-=k*cut*np.logaddexp((abs(x)-50.)*.48,0.)/.48
            y-=cut*np.logaddexp((y+28.4)*.53,0.)/.53
            z+=np.exp(-((z-6.01)/18.)**2)*5.67
        elif no==447:
            cut=np.clip((66.-z)/32.,0.,1.)*np.clip((z+6.)/16.,0.,1.)
            cut=cut*cut*(3.-2.*cut)
            y+=cut*np.logaddexp((8.-y)*.274,0.)/.274
            x+=cut*k*.42
        else:
            y+=gain*np.exp(-((y+15.)/27.)**2)*20.41
            x-=gain*k*5.21*np.exp(-((y+22.)/15.)**2)
        z+=np.clip((28.-z)/24.,0.,1.)*(2.13-.176*x)*.41
    if no==451:
        # Trim the bangs into little independent ends instead of a solid saw edge.
        f=np.exp(-((z-67.)/11.4)**2)
        x+=f*(.941*np.sin(.347*x)+.414*np.cos(.721*x))
        z+=f*(1.41*np.cos(.466*x)+1.14*np.sin(.271*x))
    if no in (455,457):return
    for j,(px,py,pz,tilt,sz) in enumerate(clipspec):
        O,N,U,V=map(np.array,local(px,py,pz,tilt,j))
        q=p-O
        u=q@U;v=q@V;w=q@N
        t=np.clip((19.71-abs(u))/6.,0.,1.)*np.clip((12.77-abs(v))/7.01,0.,1.)
        t*=t*(3.-2.*t)
        surface=-1.417-.00891*u*u-.0061*v*v
        amount=t*np.logaddexp((w-surface)*1.43,0.)/1.43
        p-=amount[...,None]*N
def groom(b,stage):
    b.comb_fit=settle
    cap(b)
    nape(b)
    tassels(b)
    sweep_temple(b)
    fringe(b)
    spark(b)
    if stage!='locks' and b.d.get('clips', False):clips(b)
def cap(b):
    b.set('05   Bob • 发底',b.head)
    # Upper scalp fits to the brow. Hair behind the ears extends below the cheek.
    def shell(u,v):
        a=tau*u
        m=smooth(.811,1.973,abs(ang(a)))
        q=mix(.004,1.402+m*1.273+.071*sin(6*a),v)
        r=sin(q)
        return (10.63*cos(q)**4*smooth(1.39,.36,q)+(59.32+2.68*m)*r*sin(a),
               -6.37*smooth(1.37,.04,q)+1.04-r*(63.6+1.77*m)*cos(a),61.69+64.17*cos(q))
    b.panel('Bob | underlay',shell,'hair',158,97,wrap=True,thickness=2.78,flip=True)
def nape(b):
    rng=random.Random(23462);U=rng.uniform
    for layer,num in enumerate([56,66,63]):
        b.set('06   Locks • 内扣与外翻',b.head)
        co=Comb(b,440+layer,'Bob '+str(layer+1))
        # Stop the bob behind the ears, drop the front pieces separately.
        start=(1.486,1.349,1.318)[layer]
        for j in range(num):
            a=mix(start,tau-start,(j+U(-.361,.381))/(num-1))
            side=1. if a<pi else -1.
            scale=(.871,.957,1.009)[layer]+U(-.019,.022)
            q=U(-.059,.077)
            toward=ga((abs(ang(a))-1.32)/.56)
            slope=U(-.063,.081)+.048*sin(7*a+.426*layer)
            sweep=U(-5.63,4.21)+1.47*sin(3.*a)
            back=ga((a-pi)/.847)
            lift=1.27*sin(3.26*a)+1.24*cos(5.6*a)+.714*sin(9.4*a)
            end=-4.16+U(-6.68,5.81)+lift+4.67*side+2.96*(2-layer)-5.7*back
            width=U(4.21,7.91);dep=U(2.83,5.84)
            flank=U(-3.49,5.23)+1.17*layer
            swing=U(-.11,.12)
            def curl(u,w,z,rad=1.):
                # The upper hair radiates from a common point over a wider surface below.
                az=a+q+.168*sin(3.61*u+a*2.66)*(1.-u)+slope*sin(6.1*u)+swing*smooth(.48,.95,u)
                if u>.47 and toward>.17:
                    edge=1.441-.083*layer-.063*sin(5.64*u)+.316*smooth(.63,.98,u)
                    az=mix(az,side*max(abs(ang(az)),edge)+(0 if side>0 else tau),toward*smooth(.47,.69,u))
                r=w*scale
                r+=sweep*sin(2.7*pi*u+.633)*sin(pi*u)+flank*smooth(.663,.861,u)
                x=12.32*smooth(.51,.0,u)+r*sin(az)+.776*sin(a*5.73)*u
                y=-8.39*smooth(.371,.0,u)+1.53+2.43*sin(3.31*a)*u-r*1.041*cos(az)
                return (x,y,z+lift*sin(pi*u)+end*smooth(.617,1.,u)+.053*lift,rad)
            g=[curl(0.,1.4,124.84+U(-1.3,1.6),.123),curl(.07,15.11,126.64+U(-1.44,1.11),.511),
               curl(.16,32.12,120.72+U(-2.44,2.39),.817),curl(.27,49.3,107.73+U(-3.13,2.77),1.),
               curl(.38,60.72,90.21,1.),curl(.53,68.54,68.3,.947),curl(.651,74.77,48.3,.83),
               curl(.764,79.13,32.71,.793),curl(.862,77.8,17.58,.556),curl(.941,72.64,6.94,.312),
               curl(1.,63.17+U(-4.,5.),.54,.012)]
            co.lock(g,width,dep,None,U(-.677,.771),rng.randint(19,28),2,U(.73,1.216),'fall',1.06)
            if layer==2 and j%2==0:
                ra=U(4.68,10.34);f=U(-2.,.71);dr=U(1.,5.1)
                g0=[(x+ra*sin(t*pi*.857)*sin(a)+dr*sin(t*6.53),y-ra*sin(t*pi*.917)*cos(a),z+w*f+dr*t,w) for t,(x,y,z,w) in zip(series(0,1,len(g)-1),g)]
                co.lock(g0,U(.246,2.03),U(.14,.674),None,U(-.53,.81),8,1,1.5,'fall',1.19)
        co.flush()

def tassels(b):
    b.set('07   Temples • 耳前短束',b.head)
    co=Comb(b,448,'Side | panels')
    behindear=Comb(b,447,'Side | tucked')
    rng=random.Random(3935);U=rng.uniform
    for k in LR:
        for j in range(15):
            f=(j+.12*U(-1.,1.))/14.
            r=U(-1.97,1.49);d=U(-1.31,1.12)
            behind=f**1.76*31.
            start=U(7.,15.);az=U(-3.,4.)
            gap=ga((f-.312)/.37)
            end=U(-3.76,6.43)+3.14*k+1.17*sin(f*9.24)
            g=[(start,-10.+az,122.34),((13.+k*14.)+r,-22.+az,124.31),
               (k*(34.42+7.4*f+r),-40.41+5.2*f+d,113.77),
               (k*(39.93+13.1*f+r),-53.11+15.*f+d,99.54),
               (k*(43.31+17.2*f+r),-55.92+22.61*f+d,80.53),
               (k*(46.84+16.*f+r),-50.24+29.47*f+d,58.24),
               (k*(48.7+13.*f+r),-43.63+behind*.86+d,38.14),
               (k*(48.12+12.1*f+r),-36.44+behind*.86+d,23.82),
               (k*(44.95+7.41*f+r),-30.+behind+d,10.44+end*.46),
               (k*(41.31+9.*f+r),-25.11+behind+d,end)]
            # pulled behind the ear on the clip side
            if k>0 and j>5:
                g=[(x+3.76*ga((z-59.)/25.),y+(6.21+.84*(j-7))*smooth(61,29,z),z) for x,y,z in g]
            brush=behindear if (j>5 and k>0 or j>9 and k<0) else co
            brush.lock(g,U(3.36,6.13),U(2.14,4.61),None,U(-.63,.637),31,2,1.027,'fall')
        # Scissor-cut ends and one separated lock towards the jaw.
        for j in range(13):
            h=U(-2.61,3.31);a=U(-6.91,6.44)
            g=[(k*36,-42.,105.),(k*(44.+h),-55.+a,84.),(k*(49.+h),-51.+a,58.),
              (k*(49.+h),-45.+a,36.),(k*(47.+h),-39.+a,20.),(k*41.,-33.+a,U(6.,16.))]
            co.wisp(g,U(.118,.653),3,1.36)
    co.flush()
    behindear.flush()
    shade=Comb(b,449,'Side | soft edge')
    for k in LR:
        for j in range(12 if k>0 else 19):
            t=U(-4.,4.33)+(0. if k>0 else -2.57)
            y=U(-2.21,3.31);rise=U(-2.31,5.41)
            g=[(k*41.,-36.,92.),(k*(49.14+t),-41.+y,76.),(k*(53.14+t),-39.+y,59.13),
               (k*(54.76+t),-32.43+y,48.63),(k*(53.17+t),-29.51+y,36.11),
               (k*(51.63+t),-26.71+y,24.81),(k*(49.1+t),-24.41+y,13.+rise)]
            shade.lock(g,U(1.73,3.33),U(.96,2.46),(k*.891,-.71,0.),U(-.48,.513),14,1,.971,'fall')
    shade.flush()
    cut=Comb(b,450,'Side | layering')
    for k in LR:
        for j in range(19):
            f=j/18.
            r=U(-2.41,2.819)
            t=U(-1.64,2.61)
            h=U(-4.31,5.33)
            g=[(12.,-8.,123.92,.037),(k*26.,-14.,125.41+h*.32,.64),
               (k*(46.52+t),-21.4+17.1*f,114.11+h,.861),
               (k*(57.41+t+2.*f),-28.4+18.4*f,96.21+h,.949),
               (k*(61.48+r+3.21*f),-30.61+20.14*f,78.54+h,1.),
               (k*(62.33+r+6.*f),-26.91+22.*f,60.4+h,.817),
               (k*(60.11+r+9.61*f),-19.97+21.*f,48.51+h*.89,.726),
               (k*(58.14+r+12.3*f),-9.82+21.1*f,41.11+h,.511),
               (k*(55.53+r+15.8*f),.82+22.51*f,32.21+h,.062)]
            cut.lock(g,U(1.53,3.65),U(1.11,2.76),(k,-.31,.37),U(-.573,.731),19,1,1.07,'fall')
    cut.flush()
    side=Comb(b,453,'Side | sweep')
    for j in range(21):
        m=j/20.
        p=U(-3.31,2.27);r=U(-3.24,.71)
        q=U(-1.37,1.28)
        g=[(-24.,-26.,110.),(-45.+q,-32.,101.),(-55.31+q,-37.+9.1*m,84.31),
           (-57.71+p,-35.27+12.17*m,67.71),(-60.31+p-m*3.34,-32.16+16.31*m,49.31),
           (-61.77+r-m*5.31,-24.37+11.4*m,33.11+p),
           (-59.27+r-m*8.11,-24.07+14.*m,20.+p),
           (-53.27+r-m*6.79,-25.37+13.41*m,7.31+q),
           (-47.31+r-m*4.47,-22.43+10.4*m,U(-6.74,-.11))]
        side.lock(g,U(2.03,4.21),U(1.34,3.17),(-.83,-.41,0.),U(-.816,.73),17,1,1.18,'fall')
    side.flush()
    fly=Comb(b,454,'Side | wind')
    for k in LR:
        for j in range(15):
            r=U(-.14,1.1);y=U(-15.,31.);v=U(-9.,9.)
            h=U(-2.34,11.1)
            g=[(k*29.,y*.4,114.),(k*(47.31+v),y*.51,109.31+h),(k*(71.33+v),y*.69,87.11+h),
               (k*(75.71+v),y*.88,65.7+h),(k*(81.14+v+6.31*r),y-.81,52.67+h),
               (k*(88.13+v),y-2.34,41.21+h),(k*(91.17+v-3.61*r),y-2.16,26.81+h),
               (k*(87.27+v),y+.61,10.71+h),(k*(76.24+v),y+1.13,1.7+h)]
            fly.wisp(g,U(.186,.521),4,1.913)
    fly.flush()

def fringe(b):
    b.set('08   Fringe • 剪短的刘海',b.head)
    co=Comb(b,451,'Blunt | fringe')
    rng=random.Random(44244);U=rng.uniform
    for layer in range(2):
        for j in range(23):
            u=(j+U(-.32,.32))/22.
            x=mix(-43.6,43.1,u)
            angle=x/45.
            line=68.39-2.47*angle*angle+.81*angle+1.471*sin(4.*x/7.7)+U(-1.97,2.39)+1.24*layer
            side=-1 if x<2.61 else 1
            f=angle**2
            v=-64.11+16.91*abs(angle)**2.26-2.31*layer-U(.0,2.11)
            dx=U(-3.31,3.44)
            sweep=U(3.11,9.61)*side + 1.73*sin(.27*x)
            g=[(U(8.,13.),-9.31,125.,.083),
               (9.31+x*.173+dx,-23.-U(-1.4,1.7),125.51+layer*1.76,.529),
               (x*.54+5.17+dx,-42.7+5.7*f-layer*2.91,115.74+1.53*layer,.892),
               (x*.811+dx-2.17,-57.47+9.1*f-2.61*layer,100.92,1.),
               (x-.611*sweep+dx,v+3.41,86.87+1.77*layer,.876),
               (x-.493*sweep+dx*.381,v-.67,77.67+1.13*layer,.713),
               (x-.178*sweep,v-.33,line+3.45,.388),
               (x+.228*sweep,v+.322,line,.027)]
            co.lock(g,U(2.37,4.31),U(1.38,2.34),(0,-1.,.34),U(-.46,.446),26,2,.809,'fall',1.17)
            if j%2==1:
                g2=[(x+dx-.41+U(-.43,.42),y-1.84,h+U(-1.63,.16)) for x,y,h,r in g]
                co.wisp(g2,U(.196,.483),5,1.44)
    co.flush()
    tip=Comb(b,452,'Fringe | broken edge')
    for j in range(29):
        x=U(-41.1,34.26)
        z=U(62.17,68.71)+.97*sin(x*.71)
        k=-1. if x<1.61 else 1.
        df=U(.517,7.64)*k
        d=-71.52+20.2*abs(x/46.)**2.5+U(-.63,1.711)
        g=[(x*.483+6.61,-43.03,112.6,.2),(x-.834*df,d+8.77,96.81,.833),
           (x-.91*df,d+2.11,85.13,1.),(x-.426*df,d,76.2,.953),
           (x+.076*df,d+1.1,z+4.37,.565),(x+.693*df,d+2.68,z,.032)]
        tip.lock(g,U(.33,1.311),U(.121,.573),(0.,-1.,.11),U(-.566,.477),8,1,1.311,'fall')
    tip.flush()
def spark(b):
    b.set('09   Flyaways • 细发',b.head)
    rng=random.Random(3268);U=rng.uniform
    co=Comb(b,455,'Silhouette | ends')
    for k in LR:
        for j in range(32):
            y=U(-34.,27.)
            lift=U(-8.3,12.71)
            sc=U(-9.,8.63)
            dr=U(3.,14.8)
            g=[(14,-4.+.03*y,123.),(39.*k,y*.34,119.43+lift*.41),(k*(57.+sc),y*.63,100.+lift),
               (k*(66.+sc),y*.73,81.+lift),(k*(75.+sc),y,64.+lift),
               (k*(84.+sc),y+dr,45.+lift),(k*(86.+sc),y+dr+2.,29.+lift),(k*(85.+sc),y+dr+4.,17.+lift),
               (k*(78.+sc),y+dr,10.+lift)]
            co.lock(g,U(.18,1.32),U(.13,.573),(k,.1,.34),U(-.61,.717),7,0,1.71,'thread',1.31)
        for j in range(24):
            y=U(-23.,23.);lift=U(-2.11,7.61)
            drift=U(-14.64,9.7)
            g=[(13.,-8.,124.),(k*27.,y*.31,129.+lift),(k*46.,y*.67,122.+lift),(k*64.,y,101.+lift),
               (k*(72.+drift),y-3.74,88.+lift),(k*(72.+drift),y-8.4,76.+lift)]
            co.wisp(g,U(.14,.487),4,1.66)
    co.flush()
    co=Comb(b,457,'Crown | flick')
    guides=[[(15.,-3.,119.),(19.,-6.,132.),(19.,-7.,142.),(14.,-5.,149.),(4.,-3.,152.),(-8.,-1.,150.),(-24.,3.,142.),(-34.,4.,131.)],
            [(16.,-9.,119.),(17.,-11.,131.),(14.,-12.,140.),(6.,-12.,143.),(-1.,-12.,142.),(-16.,-11.,138.),(-32.,-9.,134.),(-44.,-7.,138.),(-47.,-6.,143.)],
            [(14.,-4.,120.),(17.,-6.,134.),(15.,-7.,144.),(8.,-6.,153.),(.5,-4.,155.),(-9.,-3.,155.2),(-18.,-1.,152.)]]
    for g in guides:
        for j in range(6):
            y=U(-6.,5.3);phi=U(-2.6,2.41);a=U(-2.7,2.31)
            co.wisp([(x+a+U(-.63,.52),r+y,z+phi+U(-.51,.773)) for x,r,z in g],U(.119,.731),4,1.41)
    co.flush()


def clips(b):
    b.set('10   Barrettes • 丁香紫发夹',b.head)
    for j,(px,py,pz,tilt,sz) in enumerate(clipspec):
        O,N,U,V=local(px,py,pz,tilt,j)
        def spot(u,v,d=0):
            return O+sz*(u*U+v*V+N*(d-.00891*u*u-.0061*v*v))
        # A soft moulded acetate frame with a recessed click spring inside.
        def ring(u,v):
            a=tau*u
            x=(10.29+3.24*v)*spow(cos(a),.501)-1.16*(1.-v)
            w=(2.78+2.81*v)*(1-.221*x/13.)
            y=w*spow(sin(a),.791)
            return spot(x+.633*(1-v),y,.12+.321*sin(v*pi))
        b.panel('Clip | lilac frame',ring,'cloth',112,14,wrap=True,flip=True,thickness=1.45,offset=-1)
        for v in (0.,1.):b.line('Clip | edge',[ring(t,v) for t in series(0,1,133)],.361,'rib',1,2)
        b.tube('Clip | steel tongue',[(*spot(u,0.,-5.62+4.46*(u/12.51)**2),2.37,.376) for u in series(-12.21,12.21,33)],'metal',V,18,1)
        def hinge(u,v,d=0):return spot(-9.436+u*3.613,v*5.13*(1.-.071*u),d+.291+.19*(1-u*u))
        disk(b,'Clip | hinge',hinge,7.226,10.26,2.64,'cloth',1.77,.144,0.)
        b.disc('Clip | head',spot(-9.41,0.,.674),1.567,.773,'fold',N,.286)
        b.line('Clip | dimple',circ(spot(-9.41,0.,1.03),.918,normal=tuple(N),count=26),.116,'rib',1,2)

def sweep_temple(b):
    """Bridge the part beside the fringe without burying the enamel clips."""
    b.set('07   Temples • 耳前短束',b.head)
    brush=Comb(b,453,'Soft part | temple')
    for k in LR:
        for j in range(6):
            f=j/5
            g=[(9.6,-8.5,124.),(k*(16.+4*f),-15.-3*f,127.),
               (k*(39.+3*f),-18.-7*f,119.5-.71*j),
               (k*(52.1+3.54*f),-21.-12*f,107.4-1.5*j),
               (k*(63.4+3.6*f),-17.-14.16*f,89.5-1.43*j),
               (k*(68.1+1.1*f),-14.-13.7*f,69.-1.26*j),
               (k*(64.61+1.27*f),-8.26-15.1*f,46.-j)]
            brush.lock(g,3.14+.27*j,2.04+.21*j,None,.46-.16*j,18,1,.92,'fall')
    brush.flush()
