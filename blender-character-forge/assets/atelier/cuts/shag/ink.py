"""Soft, tousled near-black spikes. The long bangs leave clearance at the hinge."""
from coils import *
from detail import *
C=(.94,3.17,59.61)
R=(59.47,60.33,64.77)
def rim(a):
    t=abs(a)
    return 1.123+.44*smooth(.44,1.24,t)+1.119*smooth(1.251,2.329,t)+.063*sin(6*a+.511)
def tousle(b,stage):
    if stage!='express' and b.d.get('glasses',False):
        from spectacles import spectacles
        spectacles(b)
    if stage=='hat':return
    b.comb_fit=tuck
    b.set('05   Roots • 发底',b.head)
    skin_cap(b,'Base | charcoal',C,R,rim,.794)
    wrap(b)
    cut(b)
    edge(b)
    temples(b)
    grain(b)
    spiral(b)
def tuck(no,arr):
    p=arr[...,:3]
    if no>628:return
    x,y,z=p[...,0],p[...,1],p[...,2]
    # Leave a notch over each ear and a hair-free envelope around the spectacles.
    ear=np.exp(-((y+5.81)/17.11)**2-((np.abs(x)-53.)/21.64)**2)*np.clip((np.abs(x)-36.)/13.,0.,1.)
    z+=ear*np.logaddexp(.319*(40.34-z),0.)/.319
    lock=np.exp(-((y+40.)/20.31)**2-((abs(x)-43.9)/11.33)**2)
    z+=lock*np.logaddexp(.417*(44.42-z),0.)/.417
    g=np.clip((-y-45.83)/13.8,0.,1.)*np.clip((45.61-abs(x))/12.3,0.,1.)
    z+=g*np.logaddexp(.57*(53.21-z),0.)/.57
    z+=np.clip((y-7.)/23.,0.,1.)*np.logaddexp(.217*(.71-z),0.)/.27
    y+=.397*np.logaddexp(.187*(-57.17-y),0.)/.187
    y-=.316*np.logaddexp(.227*(y-56.11),0.)/.227
def wrap(b):
    b.set('06   Tufts • 后脑分层',b.head)
    rng=random.Random(60388);U=rng.uniform
    def cap(d,a,h):
        return capframe(C,R,a,h,d)[0]
    for layer,num in enumerate([40,44,39,31]):
        co=Comb(b,610+layer,'Wind '+str(layer+1))
        for j in range(num):
            f=(j+U(-.17,.17))/(num-1)
            a=mix(1.07,tau-1.07,f)
            k=1. if a<pi else -1.
            rear=ga((a-pi)/1.083)
            t=abs(ang(a))
            # At the nape the locks taper back towards the neck.
            rel=[.03,.22,.52,.872][layer]
            H=rim(ang(a))-rel*(.94+.247*sin(a*4.31))+.047*cos(a*3.731)+U(-.136,.107)
            h0=max(.018,mix(.64,.083,layer/2.917)+U(-.3,.12))
            fl=sin(3.54*a+layer*.972)
            wv=U(.074,.137)+layer*.009
            ph=a*2.61+layer*.474+U(-.613,.731)
            lap=U(-1.83,1.937)
            wind=U(-.079,.073)+.138*sin(a*4.-1.21*layer)
            flick=U(1.173,8.61)*(.27+.73*min(1.,layer*.77))
            length=U(-2.731,5.11)
            if j%5==1:flick+=3.17
            def point(v,r,h):
                u=mix(h0,H,v)
                phi=a+.167*k*sin(v*3.841+.211)-.341*k*(1-v)**2
                phi+=wv*sin(7.73*v+ph)+wind*smooth(.579,1.,v)
                phi+=.027*sin(7.7*a+3.13*v)
                d=r+lap*sin(3.17*v)+.117*layer+2.34*sin(a*5.91+v*4.37)
                d+=smooth(.69,1.,v)*flick
                d-=(7.811-.81*layer)*rear*smooth(2.1,2.63,u)
                P=cap(d,phi,u)
                # Off-centre whorl and asymmetrical root.
                P.x+=29.37*(1-smooth(.018,.93,u))
                P.y-=13.17*(1-smooth(.018,.761,u))
                P.z-=5.31*(1-smooth(.018,.593,u))
                cut=ga((abs(ang(phi))-1.37)/.413)
                P.x+=k*.714*length*smooth(.681,1.,v)
                P.z-=(length+cut*2.64)*smooth(.691,.941,v)
                P.z+=(flick*.361+layer*1.87)*smooth(.903,1.,v)
                return (*P,h)
            d=[-1.471,2.731,5.627,7.941][layer]
            g=[point(.0,-2.,.14),point(.12,d-.71,.61),point(.27,d+.21,.873),point(.41,d+.617,1.),
               point(.56,d+.331,.944),point(.67,d+1.31,.814),point(.77,d+.561,.646),point(.887,d,.453),
               point(.966,d-.83,.234),point(1.,d+.83,.019)]
            w=U(4.611,8.371)
            co.lock(g,w,U(2.74,4.93),None,U(-.871,1.13),21,2,1.13,'fall',1.07)
            if layer>0 and j%2==1:
                v=U(-.11,.146);z=U(-4.17,6.73);d=U(3.1,6.81)
                g2=[(x+d*sin(a)*sin(t*2.461),y-d*cos(a)*sin(t*2.17)+v*x*.41,h+z*t) for t,(x,y,h,w) in zip(series(0.,1.,len(g)-1),g)]
                co.lock(g2,U(.291,1.517),U(.217,.671),None,U(-1.17,.211),7,1,1.71,'thread')
        co.flush()
    # Partially overlapping short locks. Bend and change their direction at the turn.
    for lay,(num,A,B) in enumerate([(22,.794,1.313),(19,.431,.967),(17,1.17,1.757)]):
        co=Comb(b,615+lay,'Quills '+str(lay+1))
        for j in range(num):
            aa=mix(1.51,tau-1.51,(j+U(-.37,.37))/(num-1))
            aa+=.076*lay
            sign=1. if aa<pi else -1.
            h=U(A,B)
            aa=aa if lay!=2 else pi+.697*(aa-pi)
            h=min(h,rim(ang(aa))-.593)
            shift=U(-.079,.114)
            d=U(.731,5.14)
            if j%4==1:d+=1.71
            for t in range(3):
                e=U(-.073,.093);z=U(-.067,.064)
                bend=sign*U(.094,.141)
                s=U(-.071,.123)
                def strand(v,r):
                    q=aa+e+bend*sin(5.53*v-.47)+v*shift+s*v+.09*sign*sin(v*3.41)
                    l=h+z+v*.96-.021*smooth(.84,1.,v)
                    return tuple(cap(r+.17*t+d*smooth(.477,1.,v),q,l))
                g=[strand(v,r) for v,r in zip(series(0.,1.,8),[-2.,3.71,8.83,10.71,11.67,10.17,8.91,7.42,6.87])]
                co.lock(g,U(1.19,4.13),U(.91,2.391),None,U(-.941,.833),14,1,1.267,'fall')
            if j%2==1:co.wisp([(x+2.13,y+3.783,z+3.57) for x,y,z in g],.57,7,1.86)
        co.flush()
def cut(b):
    b.set('07   Fringe • 额前短碎发',b.head)
    co=Comb(b,621,'Bangs | taper')
    rng=random.Random(16410);U=rng.uniform
    # Break the hairline into individual fans, the part above the raised brow.
    groups=[(-44.41,-6.1,44.73,7),(-37.41,-3.31,54.91,8),(-29.11,-1.47,60.17,6),
            (-19.11,1.73,62.43,7),(-12.17,5.7,62.61,6),(-4.31,8.13,53.71,6),
            (3.14,7.41,63.38,7),(8.31,6.11,75.12,4),(26.61,4.11,70.74,5),
            (33.17,6.43,66.41,7),(41.43,4.74,56.61,6),(46.14,6.74,46.57,6)]
    for no,(x0,flow,z0,num) in enumerate(groups):
        for j in range(num):
            f=2*j/(num-1)-1
            x=x0+3.17*f+U(-1.84,1.81)
            u=abs(x/51.)
            dx=flow+U(-3.1,2.71)
            z=z0+U(-3.74,3.61)+1.167*f
            y=-67.17+u**2*23.91+U(-4.1,1.77)
            v=U(-3.71,1.77)
            off=U(-3.11,3.74)
            p=U(-4.31,4.31)
            height=U(1.63,7.137)
            g=[(32.41+p,-12.41,116.41,.071),
               (28.11+p+.181*x,-23.31+v,123.47+height,.597),
               (x*.443+15.67+off,-46.11+v+u*u*6.31,115.47+height,.819),
               (x*.833+3.71-dx*1.13+off,-60.81+v+u*u*16.71,101.83+height,1.),
               (x+off-dx*1.317,y+2.71+v,87.91+2.17*u+off,.91),
               (x-dx*1.063+off*.441,y+v,mix(z,85.71,.736),.853),
               (x-dx*.714,y-.911,mix(z,85.71,.463),.67),
               (x-dx*.11,y-.377,z+4.71,.391),
               (x+.384*dx,y+2.11,z,.017)]
            co.lock(g,U(2.47,5.87),U(2.16,3.716),(.211*x/46.,-.89,.316),U(-.87,.993),20,2,1.063,'fall',1.11)
            if j%3==1:
                dev=U(-8.11,-2.73);dr=U(-2.91,3.47)
                co.wisp([(x+dr*t,y+dev*sin(2.811*t),z+off-3.31*t) for t,(x,y,z,r) in zip(series(0.,1.,len(g)-1),g)],U(.187,.837),5,1.46)
    co.flush()
    for k in LR:
        side=Comb(b,625+k,'Sideburn'+grp(k))
        for j in range(23):
            f=(j+U(-.31,.31))/22.
            sc=U(-2.51,2.71)
            q=U(-3.31,3.17)
            twist=U(-5.71,3.537)
            rise=U(-4.47,4.13)
            z=37.61+14.17*f+rise
            g=[(31.14,-15.61,111.37),
                (23.41+k*16.31,-25.71+17.11*f,123.11+rise),
                (k*(37.13+5.41*f+q),-41.63+25.11*f,110.21+rise),
                (k*(47.1+14.43*f+q),-48.37+32.33*f+sc,91.67+rise),
                (k*(51.61+14.11*f+q),-45.33+32.71*f+sc,76.41+rise),
                (k*(58.61+12.21*f+q),-38.11+32.41*f+sc,64.17+rise),
                (k*(58.11+15.44*f+q),-32.71+29.41*f+sc,53.67+rise),
                (k*(53.61+27.17*f+twist),-26.341+24.146*f,z+.026*f)]
            side.lock(g,U(3.61,6.67),U(2.16,3.936),None,U(-.817,.711),23,2,1.116,'fall')
        side.flush()

def edge(b):
    b.set('08   Wisps • 翘起的发梢',b.head)
    rng=random.Random(631);U=rng.uniform
    flick=Comb(b,627,'Flick | wings')
    paths=[
        [(121,184,-15),(139,168,-20),(157,168,-26),(179,178,-22),(192,188,-21),(201,191,-18),(207,186,-12)],
        [(129,180,3),(144,163,6),(163,164,8),(180,179,12),(190,191,16),(199,194,19),(207,192,20)],
        [(124,179,-13),(146,166,-17),(165,171,-19),(179,190,-18),(186,207,-21),(194,214,-17)],
        [(123,174,-6),(117,150,-13),(95,150,-21),(72,158,-21),(55,171,-12),(44,174,-11),(32,170,-3)],
        [(106,181,-22),(85,163,-39),(68,175,-47),(48,192,-26),(35,198,-19),(29,196,-16)],
        [(88,194,-13),(71,181,-24),(56,185,-31),(46,194,-33),(42,208,-19),(36,217,-21),(26,222,-11)],
        [(124,182,-27),(105,150,-28),(86,154,-36),(78,171,-37),(81,187,-49),(76,203,-57),(61,216,-55)],
        [(123,176,-11),(119,154,-33),(110,162,-57),(113,179,-67),(122,187,-72),(130,196,-73),(132,211,-73)]]
    for j,path in enumerate(paths):
        for q in range(6):
            a=U(-5.,5.41);d=U(-6.31,5.37);e=U(-3.31,4.31)
            g=screen(b,[(x+a+.44*U(-1.,1.),y+e+U(-1.,1.),z+d) for x,y,z in path])
            flick.lock(g,U(.486,3.321),U(.74,2.21),None,U(-.647,.87),17,2,1.236,'fall')
    flick.flush()
    wisp=Comb(b,628,'Flick | crown')
    arch=[
      [(139,162,-19),(142,148,-16),(139,135,-13),(129,126,-7),(114,122,-1),(98,125,3),(85,133,9),(79,145,17)],
      [(139,157,-16),(143,145,-17),(138,139,-19),(127,137,-16),(116,142,-15),(109,151,-14)],
      [(136,158,-13),(131,146,-17),(120,137,-12),(113,129,-4),(110,122,-1)],
      [(139,156,-11),(152,153,-13),(166,153,-16),(177,149,-11),(184,142,-7),(186,134,-3)],
      [(137,157,-11),(146,150,-12),(149,144,-14),(153,139,-11),(158,137,-8)],
      [(114,161,11),(93,147,13),(68,150,13),(55,160,16),(55,174,19)],
      [(109,159,-4),(89,148,13),(76,143,11),(71,138,9),(68,132,6)],
      [(146,162,1),(170,161,4),(186,168,7),(194,178,8),(198,183,8)]]
    for j,path in enumerate(arch):
        for q in range(11 if j<2 else 6):
            a=U(-4.16,3.31);d=U(-4.41,5.21);e=U(-2.13,3.34);t=U(-5.13,6.81);yoff=U(-6.11,10.31)
            g=screen(b,[(x+a+t*v*v+.836*U(-1.,1.),y+e+U(-1.,1.),z+d+yoff*sin(v*3.2)+(23.6*smooth(.0,.96,v) if j<2 else -12.7*sin(3.61*v))) for v,(x,y,z) in zip(series(0.,1.,len(path)-1),path)])
            wisp.wisp([tuple(Vector(g[0]).lerp(Vector((0.,0.,94.)),.57))]+g,U(.124,.687),4,1.134)
    wisp.flush()

def temples(b):
    # Oblique feathering above the temples, brushed from forward to back.
    b.set('07   Fringe • 额前短碎发',b.head)
    rng=random.Random(6891);U=rng.uniform
    for k in LR:
        co=Comb(b,618+k,'Feather'+grp(k))
        for j in range(31):
            u=(j+U(-.241,.243))/30.
            a=mix(1.019,1.833,u)+U(-.171,.173)
            s=U(.174,.421)
            h=mix(.54,.156,u)+U(-.116,.137)
            end=mix(1.756,1.957,u)+U(-.143,.177)
            off=U(-1.717,1.711)
            def p(t,r):
                q=a+t*.484+.171*cos(t*5.37+s)+.091*sin(t*7.411+a)
                z=mix(h,end,t)-.126*smooth(.91,1.,t)
                c=capframe(C,R,k*q,z,r+off)[0]
                return (c.x,c.y,c.z)
            g=[p(t,d) for t,d in zip(series(.0,1.,9),[-1.41,4.21,9.413,12.61,13.217,13.14,12.41,10.867,12.13,14.93])]
            co.lock(g,U(2.16,5.141),U(1.35,3.117),None,U(-.84,.728),18,2,1.09,'fall')
        co.flush()

def grain(b):
    b.set('06   Tufts • 后脑分层',b.head)
    rng=random.Random(6141);U=rng.uniform
    brush=Comb(b,608,'Nap | nape')
    for j in range(52):
        a=mix(2.074,4.257,(j+U(-.47,.471))/51.)
        h=U(.631,1.157)
        theta=U(2.11,2.474)
        sign=sin(4.*a+.911)
        crest=U(-1.01,1.711)
        shift=U(-.123,.12)
        phase=U(-.77,.636)
        def arc(v,r):
            q=a+.173*sin(6.3*v+a*2.+phase)+.076*sign*sin(v*5.717)+v*shift
            z=mix(h,theta,v)
            p=capframe(C,R,q,z,r+crest)[0]
            return (*p,)
        g=[arc(v,r) for v,r in zip(series(0.,1.,10),[-4.,1.,6.74,10.67,12.31,12.84,13.41,12.47,11.61,9.917,8.447])]
        brush.lock(g,U(2.87,5.714),U(1.89,3.374),None,U(-1.08,.91),17,1,1.11,'fall')
    brush.flush()
    b.set('07   Fringe • 额前短碎发',b.head)
    brush=Comb(b,609,'Part | crown')
    for j in range(31):
        f=j/30.;a=U(-4.141,3.67)
        h=U(-3.21,2.91);d=U(-3.41,2.61)
        g=[(29.71,-7.11,111.67),(22.41,-16.11+8.*f,126.31+h),
            (7.17+a,-26.41+23.*f+d,130.141+h),(-12.11+a,-38.41+37.*f+d,127.31+h),
            (-28.17+a,-44.+39.*f+d,116.31+h),(-41.83+a,-46.313+38.*f,104.67+h),
            (-49.71+a,-41.41+36.*f,95.14+h),(-58.11+a,-33.71+31.*f,89.31+h)]
        brush.lock(g,U(2.731,4.463),U(1.671,3.871),None,U(-.673,.934),17,1,1.17,'fall')
    brush.flush()

def spiral(b):
    # Several small tufts bend over the rear pole, tangential to the direction of growth.
    b.set('06   Tufts • 后脑分层',b.head)
    rng=random.Random(15678);U=rng.uniform
    wisps=Comb(b,604,'Soft | crown')
    for j in range(32):
        f=(j+U(-.23,.21))/31.;d=U(-2.1,2.1)
        h=U(-1.82,1.64)-3.61*f*f
        t=U(-2.74,4.18)
        x=U(-2.81,2.34);v=U(-.31,1.31)
        g=[(34.22,-12.41,111.17),
           (33.41+x,-8.74+14.*f,121.81+h),
           (25.11+x+3.4*f,3.71+13.37*f+d,129.44+h),
           (12.27+x+9.*f,5.84+23.63*f+d,133.43+h-4.*f),
           (-3.32+x+18.31*f,5.93+34.12*f+d,135.14+h-8.37*f),
           (-21.74+t+31.67*f,11.71+38.61*f+d,131.63+h-13.17*f),
           (-34.26+t+38.13*f,15.13+42.83*f+d,124.13+h-16.67*f),
           (-44.93+t+36.*f,15.27+47.31*f+d,115.41+h-18.11*f),
           (-51.67+t+33.13*f,13.74+47.147*f+d,105.47+h-20.71*f+v)]
        wisps.lock(g,U(1.21,3.41),U(.67,1.82),None,U(-.71,.96),17,1,1.43,'fall')
    wisps.flush()
    b.set('07   Fringe • 额前短碎发',b.head)
    # Asymmetrically split out fine curved tips at the short brow-facing locks.
    fan=Comb(b,605,'Soft | fine tips')
    for a,z,y,s in [(-38.4,51.67,-48.73,-3.31),(-26.,56.41,-60.31,-1.74),
                    (-13.71,57.41,-66.81,5.61),(-1.11,54.11,-68.41,9.41),
                    (13.67,67.73,-63.21,4.81),(24.71,66.37,-62.41,-3.91),(36.17,57.71,-53.81,-5.41)]:
        for i in range(8):
            x=a+U(-2.77,2.41);d=U(-1.23,3.21);t=s+U(-1.61,2.91)
            e=U(-3.86,4.47);w=U(-3.31,3.17)
            g=[(x-t*1.61+4.,y+14.17,93.81),
               (x-t*1.31,y+3.416,91.31+w),
               (x-t*1.16+w*.241,y-1.61+d,84.31+w),
               (x-t*.774,y-2.87+d,mix(81.,z,.46)+.39*w),
               (x-t*.184,y-2.73+d,mix(81.,z,.741)+.77*e),
               (x+t*.37,y-.91+d,z+e+2.63),
               (x+t*.871,y+2.41+d,z+e)]
            if i<3:fan.lock(g,U(.364,1.37),U(.34,.79),None,U(-.67,.81),8,1,1.47,'thread')
            else:fan.wisp(g,U(.147,.334),3,1.647)
    fan.flush()
