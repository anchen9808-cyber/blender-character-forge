"""Twin gathered sections and looped chignons. No instantiated caps or profile sprites."""
from coils import *
C=Vector((0,4.59,63.48))
R=Vector((65.65,68.9,64.1))
cut=Track([(0,1.226),(.67,1.263),(.804,1.407),(.98,1.593),(1.196,1.813),(1.413,1.909),(1.57,1.931),(1.673,1.966),(1.841,2.236),(2.32,2.588),(pi,2.703)])
def rim(t):
    return cut(abs(t))[0]+.021*sin(t*8.6)+.015*cos(t*11)
def base(k):
    return Vector((-49.47,20.34,116.27) if k<0 else (49.77,17.12,115.39))
def normal(k):
    return Vector((.76*k,.187,.627 if k<0 else .706)).normalized()
def sphere(v,d):
    a=v.normalized()
    return C+Vector((a[0]*R[0],a[1]*R[1],a[2]*R[2]))+d*a
def combup(b,k):
    comb=Comb(b,210+k,'Part | swept to crown'+grp(k))
    rng=random.Random(416+k);U=rng.uniform
    B=base(k);N=normal(k);P=Vector((0,-1,0));E=N.cross(P).normalized()
    # One parted hemisphere, from crown and nape, under the elastic.
    for j in range(38):
        theta=mix(-.733,2.731,(j+U(.0,.84))/38.)
        c=cos(theta);s=sin(theta)
        A=Vector((k*U(-.041,.002),s,c))
        axis=A.cross(N).normalized()
        side=axis.cross(A).normalized()
        alpha=A.angle(N)
        swing=U(-.035,.035)-.19*smooth(.8,2.6,theta)
        width=U(4.84,7.91)
        h=U(1.41,4.98)
        distance=U(5.,13.3)
        pts=[]
        for t in series(0,1,12):
            f=t*1.57
            L=alpha*t
            direction=A*cos(L)+side*sin(L)+Vector((0.,-.24,1.))*swing*sin(t*pi)
            V=sphere(direction,(-.53+1.94*smooth(0,.091,t))+h*(sin(t*pi)**.71))
            tail=B+N*((t-1.)*87.+4.7)+distance*(P*(-s)+E*(k*c))
            p=mix(V,tail,smooth(.613,1,t))
            pts.append(tuple(p))
        comb.lock(pts,width,U(2.3,4.07),None,U(-.433,.486),24,2,.566,'lift')
    # Sweep upward from both temple hairlines. One flow follows the exposed concha.
    for j in range(34):
        a=k*mix(.711,2.917,(j+U(-.01,.751))/34.)
        h=rim(a)+U(-.097,.021);T=capframe(C,R,a,h)[3]
        ang1=T.angle(N);side=T.cross(N).cross(T).normalized()
        p=[]
        dist=U(6.01,14.6)
        for t in series(0,1,12):
            u=ang1*t;co=sin(pi*t)
            d=T*cos(u)+side*sin(u)+Vector((k*.143*co,.04*co,-.09*co))
            f=-3.+5.*smooth(0,.214,t)+co*(2.82+sin(j*2.93))
            V=sphere(d,f)
            end=B+N*((t-1.)*79.+2.2)+dist*(P*cos(abs(a))-.864*k*E*sin(abs(a)))
            p.append(tuple(mix(V,end,smooth(.663,1.,t))))
        comb.lock(p,U(3.24,6.23),U(2.13,3.71),None,U(-1.18,1.18),int(U(21,32)),2,.813,'lift')
    # Crossing the fan where mass changes direction at each temple.
    for j in range(27):
        h=mix(.166,1.576,j/26.)
        a=k*(.477+.427*sin(.71*h)+U(-.113,.08))
        T=capframe(C,R,a,h)[3]
        side=T.cross(N).cross(T).normalized()
        alpha=T.angle(N);p=[]
        x=U(.84,4.19)
        for t in series(0,1,12):
            u=alpha*t;tuck=sin(t*pi)
            d=T*cos(u)+side*sin(u)+Vector((k*.071*tuck,-.071*tuck,-.048*tuck))
            H=sphere(d,-3.6+6.6*smooth(0,.26,t)+x*tuck)
            tip=B+N*(70.*(t-1.)+3.)+P*(8.31+1.39*cos(j*1.76))+E*k*13.*cos(h*1.7)
            p.append(tuple(mix(H,tip,smooth(.717,1.,t))))
        comb.lock(p,U(3.16,5.83),U(1.81,3.44),None,U(-.37,.54),19,2,.86,'lift')
    # Finer transition locks gather between the two sweeps beneath the double tie.
    for j in range(23):
        a=1.09+(j+.5)*1.37/23
        T=Vector((k*sin(a),-cos(a),.01+U(-.239,.258))).normalized()
        angle=T.angle(N);side=T.cross(N).cross(T).normalized()
        shift=U(-.088,.097);g=[]
        f=(j-11)/11
        for t in series(0,1,11):
            u=angle*t
            d=T*cos(u)+side*sin(u)+Vector((k*.031,shift,-.076))*sin(pi*t)
            tip=B+N*(82.*(t-1.)+3.48)-P*(12.3*f)-E*k*(13.-5.1*f*f)
            H=sphere(d,-3.1+6.6*smooth(0,.413,t)+2.37*sin(pi*t))
            g.append(tuple(mix(H,tip,smooth(.602,1.,t))))
        comb.lock(g,3.61,2.33,None,U(-.6,.41),14,1,.477,'lift')
    # Fine cusps right up to a narrow centre part, including short regrowth.
    for j in range(60):
        theta=mix(-.247,2.657,(j+.41+.23*sin(3.9*j+k))/60.)
        T=Vector((.0096*sin(5.4*theta)+.0051*sin(24.*theta)+.0013*k,sin(theta),cos(theta)))
        tangent=T.cross(N).cross(T).normalized()
        A=T.angle(N);swirl=U(-.116,-.061)
        PTS=[]
        for t in series(0,.462,9):
            a=t*A
            d=T*cos(a)+tangent*sin(a)+Vector((0,0,swirl*sin(pi*t)))
            PTS.append(tuple(sphere(d,1.14+3.91*smooth(0,.166,t)-3.53*smooth(.27,.457,t))))
        comb.lock(PTS,U(1.3,2.17),U(.73,1.34),None,.31,9,0,.89,'fall',1.17)
    comb.flush()
def knot(b,k):
    B=base(k);N=normal(k)
    U=Vector((.0,-1.,.0));U=(U-N*U.dot(N)).normalized()
    V=N.cross(U)
    ctr=B+N*25.61
    rng=random.Random(k+1716);uni=rng.uniform
    b.set('07   Loops • 双丸子',b.head)
    b.ball('Coil | inner'+grp(k),ctr,(22.81,21.54,21.33),'hair',n=42)
    comb=Comb(b,k+214,'Coil | twisted crown'+grp(k))
    def pt(a,t,r=0,along=0,style=0):
        height=23.71-25.21*cos(t)+along
        q=a+k*.91*t+.45*sin(1.31*t+style)
        rad=max(.5,24.14*sin(t)+6.5*smooth(1.78,.025,t)+r)
        return B+N*height+U*rad*cos(q)+V*rad*sin(q)*(1.035+.068*cos(3*q+style))
    for j in range(23):
        alpha=(j+uni(-.16,.27))*tau/23
        wing=uni(-2.4,3.6)
        lift=uni(-3.76,4.71)
        g=[tuple(pt(alpha,t,wing*sin(t),lift*sin(t*.83),.81*sin(j*.83))) for t in series(.137,pi+.04,14)]
        g[-1]=tuple(ctr+N*12.)
        comb.lock(g,uni(5.12,7.36),uni(3.34,5.71),None,uni(-.91,2.07),39,3,.97,'fall')
    for j in range(10):
        alpha=uni(-pi,pi)
        shift=uni(.22,.61)
        g=[]
        for t in series(0,1,20):
            a=alpha+(4.1+cos(j*1.331))*t*k
            q=mix(.4,2.43,t)+shift*sin(t*tau+j*2.67)
            g.append(tuple(pt(a,q,4.*sin(pi*t)-.85,2.91*sin(j+.753),0.3)))
        comb.lock(g,uni(2.31,4.42),uni(1.43,3.37),None,uni(-.92,1.28),18,2,.932,'loose')
    for j in range(27):
        alpha=uni(-pi,pi)
        f=uni(5.12,14.21)
        lift=uni(-1.,13.6)
        drift=uni(-.48,.63)
        g=[]
        for t in series(0,1,16):
            a=alpha+drift*t
            g.append(tuple(pt(a,mix(.531,3.03,t),f*sin(t*pi),lift*sin(pi*t*.85),.51*j)))
        r=uni(.164,.776) if j>3 else uni(.83,1.39)
        comb.lock(g,r,.6*r,None,.36,4,0,1.66,'thread',1.32)
    # Short escapes beside the wrap curl away from the root, thinning out in space.
    for j in range(15):
        a=uni(-pi,pi);w=uni(1.38,2.39);L=uni(3.3,9.41)
        g=[]
        for t in series(0,1,11):
            angle=a+w*(t-.22*t*t)
            n=(U*cos(angle)+V*sin(angle))
            g.append(tuple(B+n*(8.21+L*sin(pi*t)+16.36*t)+N*(1.36+9.74*t+L*sin(t*pi+.18))))
        comb.wisp(g,uni(.092,.314),1,.74)
    comb.flush()
    b.set('08   Elastics • 发圈',b.head)
    for i in range(2):
        v=[]
        for a in series(0,tau,112):
            r=16.62+1.24*cos(2*a+.21*k)+.275*sin(7*a)+(.51 if i else 0)
            u=(4.15*i-1.96)+.495*cos(2*a+k)+.44*sin(3*a-.47)
            v.append(tuple(B+(U*cos(a)+V*sin(a))*r+N*u))
        b.line('Elastic | double'+grp(k),v,2.26,'trim',1,3)
def compression(no,arr):
    xyz=arr[...,:3]
    for k in LR:
        B=np.asarray(base(k))
        N=np.asarray(normal(k))
        delta=xyz-B
        axial=delta@N
        rad=delta-axial[...,None]*N
        dist=np.linalg.norm(rad,axis=-1)
        d=np.maximum(0.,np.abs(axial)-3.)
        factor=np.clip((45.-dist)/15.,0.,1.)*np.clip((17.-d)/8.,0.,1.)
        target=13.92+.092*d*d
        depth=np.logaddexp(0,(dist-target)*.567)/.567
        xyz-=rad*(factor*depth/np.maximum(.01,dist))[...,None]
def hair(b,stage):
    b.set('05   Hair • 中分与后发',b.head)
    b.comb_fit=compression
    skin_cap(b,'Part | base',C,R,rim,.843)
    for k in LR:combup(b,k)
    if stage!='skull':
        for k in LR:knot(b,k)
        fringe(b)

def fringe(b):
    b.set('06   Fringe • 碎刘海与鬓发',b.head)
    co=Comb(b,217,'Fringe | parted')
    def fall(w,d,pts,twist=0.,air=1.,cnt=39):
        fl=co.no==217
        i=co.n
        # Split each end so that tufts taper between the eyebrows.
        guide=[]
        for j,(x,y,z) in enumerate(pts):
            t=j/(len(pts)-1)
            f=smooth(.27,.97,t)
            if fl:
                z+=(6.77+2.57*cos(i*2.17)+.8*sin(i*1.79))*f
                y+=f*.73
            else:
                x-=copysign((.451+1.71*sin(i*.612))*f,x)
                z+=f*(6.92-2.17*cos(i*.856))
                if x<0:x+=f*2.4
            thick=Track([(0,.15),(.17,.893),(.364,1.),(.563,.693),(.812,.428),(.946,.152),(1,.006)])(t)[0]
            guide.append((x,y,z,thick))
        co.lock(guide,w*(.827 if fl else .472),d*(.912 if fl else .54),None,twist,cnt,2,air,'fall',1.136)
    # Arrange the tips along the eyebrow line, keeping the glare unobstructed.
    fall(8.23,5.21,[(-6,-14,126),(-18,-31,121),(-26,-52,110),(-34,-60,92),(-37,-61,80),(-43,-58,71),(-49,-53,63),(-48,-49,54)],-.371)
    fall(7.52,4.21,[(1,-12,126),(-14,-31,123),(-24,-47,116),(-32,-59,100),(-39,-62,84),(-44,-57,74),(-51,-52,62),(-50,-51,52)],.573)
    fall(7.91,4.551,[(1,-16,127),(-16,-37,121),(-22,-53,113),(-30,-62,98),(-34,-64,83),(-38,-63,74),(-44,-58,60),(-46,-54,54)],-.667)
    fall(7.96,4.18,[(2,-14,128),(-8,-35,124),(-17,-54,113),(-22,-62,99),(-28,-66,84),(-34,-65,71),(-42,-59,58)],.411)
    fall(7.1,4.04,[(.5,-20,129),(-3,-38,123),(-13,-56,111),(-18,-65,96),(-20,-69,83),(-25,-68,70),(-31,-64,61),(-36,-62,58)],.531)
    fall(5.84,3.07,[(0,-21,129),(-4,-41,123),(-13,-60,109),(-17,-67,92),(-18,-69,79),(-22,-68,67),(-29,-65,60)],.121)
    fall(7.43,4.74,[(1,-20,129),(-5,-40,123),(-8,-60,109),(-9,-69,95),(-11,-71,79),(-15,-69,68),(-21,-66,60),(-24,-65,58)],.139)
    fall(4.01,2.64,[(-2,-24,125),(-6,-46,117),(-7,-66,95),(-9,-70,79),(-13,-70,66),(-17,-68,57),(-21,-66,55)],.471,1.22)
    fall(7.2,4.23,[(1,-24,129),(1,-42,123),(-2,-64,105),(0,-70,88),(-3,-70,74),(-7,-68,65),(-12,-64,57)],-.441)
    fall(5.21,3.84,[(1,-18,129),(-3,-42,124),(0,-60,112),(3,-67,97),(6,-70,81),(4,-70,67),(0,-66,58),(-4,-64,54)],.651)
    fall(6.03,3.61,[(1,-16,129),(5,-35,126),(8,-57,113),(10,-67,96),(11,-69,81),(10,-68,69),(7,-66,63)],-.556)
    fall(6.18,3.67,[(1,-19,129),(7,-37,126),(12,-55,116),(16,-66,98),(19,-67,79),(18,-66,68),(15,-63,62)],-.497)
    fall(6.66,4.21,[(1,-19,128),(13,-39,121),(21,-56,113),(24,-64,99),(24,-66,86),(24,-65,75),(20,-63,63)],-.518)
    fall(7.31,4.64,[(2,-19,127),(14,-36,122),(25,-54,111),(32,-60,97),(32,-63,84),(31,-62,71),(33,-60,62)],.414)
    fall(6.46,4.18,[(3,-16,126),(21,-37,121),(30,-51,109),(37,-58,92),(39,-57,77),(43,-53,63),(46,-48,56)],.611)
    fall(6.37,4.34,[(5,-16,127),(21,-40,120),(37,-53,103),(43,-55,90),(43,-53,77),(48,-48,66),(50,-44,57),(50,-43,51)],.421)
    rng=random.Random(4728);U=rng.uniform
    for k in LR:
        for i in range(22):
            xx=U(-4.,48.7)
            w=k*xx
            z=U(53.84,66.21)+1.65*(k>0)
            y=-68.26+(xx*.083)**2
            n=U(-6.3,6.31)
            g=[(0,-33,121),(.36*w,-53,109),(.67*w+n,-65+xx*.127,94),(.84*w+n,y-3.,82),(w+n*.617,y-3.,68.+U(-1,3)),(w+n,y+.97,z)]
            co.wisp(g,U(.113,.667),4,1.13)
    co.flush()
    co=Comb(b,227,'Fringe | outer blend')
    for k in LR:
        for j in range(7):
            f=j/6.
            p=[(x*k,y,z) for x,y,z in [(11.,-24.,121.),(29.+6.7*f,-40.,116.),(35.+9.*f,-52.+5.3*f,109.),(40.+9.*f,-57.+6.9*f,97.),(42.+10.*f,-57.+8.2*f,87.),(44.+9.4*f,-55.+8.1*f,78.),(48.+4.5*f,-51.+6.*f,67.),(48.+5.3*f,-49.+4.16*f,54.-j*.7)]]
            co.lock(p,3.27,2.94,None,k*(.42-.18*j),26,2,.918,'fall')
    co.flush()
    co=Comb(b,224,'Part | hairline')
    for k in LR:
        for j in range(12):
            a=j/11.
            pts=[(k*x,y,z) for x,y,z in [(4.,-33,117.),(29.+5.2*a,-39.+9.*a,113.),(47.+6.*a,-42.+16.*a,98.),(54.+7.7*a,-42.+19.*a,80.),(56.+6.4*a,-40.+19.*a,69.),(54.+6.2*a,-35.+12.*a,53.),(53.+5.3*a,-39.+19.*a,40.)]]
            co.lock(pts,4.3,3.2,None,-.265*k,21,2,.716,'loose')
    co.flush()
    co=Comb(b,218,'Fringe | temples')
    for k in LR:
        def ear(w,d,p,t,air=1.):
            fall(w,d,[(k*x,y,z) for x,y,z in p],t*k,air,29)
        ear(8.74,5.76,[(2,-23,127),(27,-37,119),(42,-48,107),(52,-46,91),(55,-40,72),(56,-39,54),(55,-37,36),(55,-35,20),(58,-32,7)],.43)
        ear(6.46,4.54,[(6,-20,125),(29,-36,118),(45,-43,106),(53,-44,86),(57,-43,71),(57,-40,48),(55,-37,29),(58,-36,12),(63,-28,4)],.571)
        ear(5.11,2.76,[(21,-37,120),(42,-51,104),(48,-53,93),(50,-52,78),(50,-48,60),(49,-46,46),(49,-43,27),(51,-40,15),(54,-38,6)],-.34,1.21)
        ear(6.04,4.51,[(46,-15,100),(58,-28,80),(60,-28,63),(61,-28,44),(59,-25,32),(59,-27,22),(61,-28,17)],.66)
        ear(3.02,2.56,[(46,-46,82),(51,-44,69),(53,-42,54),(54,-40,33),(53,-39,20),(54,-38,6),(58,-32,-3)],-.47)
        ear(1.82,1.56,[(52,-29,78),(59,-33,61),(61,-32,43),(62,-29,31),(64,-29,21),(63,-31,10),(60,-32,1),(61,-31,-6)],.43)
        ear(2.7,1.36,[(61,-6,72),(66,1,60),(62,7,47),(59,11,31),(62,9,17),(68,8,8),(69,9,-1)],.351)
    co.flush()
    loose(b)

def loose(b):
    co=Comb(b,219,'Strays | flyaways')
    rng=random.Random(2101);U=rng.uniform
    for k in LR:
        def trace(pts,count,dx,sz=.39):
            for j in range(count):
                z=U(-6.4,7.)
                amp=U(-dx,dx)
                h=U(-5.,7.)
                g=[]
                for i,(x,y,w) in enumerate(pts):
                    t=i/(len(pts)-1)
                    g.append((k*(x+amp*sin(pi*t)+U(-1.3,1.3)),y+h+U(-1.3,1.8),w+z*t+1.73*sin(i*.893+j)))
                co.wisp(g,U(.146,sz),3,1.73)
        trace([(25,-35,115),(50,-44,104),(61,-48,89),(68,-49,72),(64,-48,60),(57,-44,44),(58,-44,32),(61,-43,26)],3,6.)
        trace([(36,-23,111),(58,-26,96),(69,-24,79),(67,-24,62),(73,-24,47),(74,-23,33),(68,-19,21),(66,-19,10)],3,7.)
        trace([(63,27,92),(74,23,75),(75,21,61),(71,24,48),(66,17,35),(68,13,17),(74,11,4),(71,12,-14)],4,8.43,.52)
        trace([(54,22,109),(71,11,101),(82,10,87),(80,8,68),(74,4,57),(76,2,47)],2,5.)
        trace([(51,8,54),(62,20,38),(62,19,24),(50,17,9),(48,12,0),(53,7,-12)],3,4.)
        trace([(36,36,34),(34,32,19),(40,28,8),(41,22,3),(38,18,-1),(37,18,-9)],4,6.)
        trace([(36,-21,82),(53,-36,56),(53,-30,34),(56,-30,22),(52,-31,5),(53,-32,-10),(61,-31,-22)],2,4.2)
        trace([(30,-23,106),(49,-26,113),(63,-21,114),(76,-15,103),(82,-2,93),(79,1,84)],2,5.)
        trace([(58,0,129),(64,1,153),(70,9,168),(83,18,170),(91,29,158),(92,34,148),(87,32,135)],2,4.6,.52)
        trace([(50,12,128),(56,11,153),(61,12,164),(73,14,168),(84,14,164),(91,15,157)],2,4.6,.48)
        trace([(67,26,136),(94,23,144),(100,14,132),(99,18,118),(87,13,112),(74,12,116)],2,5.8,.46)
    co.flush()
