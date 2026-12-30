"""Plum track jacket. The welt around each pocket curves out over the lower sleeve."""
from ribbed import *
def plum(b,stage):
    b.set('11   Track top • 绒面上衣')
    def relief(x,z):
        r=.68*ga((x-3.23)/6.)+.398*sin(.311*x+z*.071)*ga((z-216.)/24.)
        r-=1.417*ga((x-3.21)/3.391)
        a=abs(x-2.01)
        r-=.916*ga((a-16.21-.23*(z-231.))/2.44)*ga((z-222.)/16.)
        return r
    def fit(a,x,y,z):
        c=cos(a);s=sin(a);g=ang(a)
        r=.843*sin(6.12*a+.051*z)*ga((z-242.)/37.)
        r+=.477*cos(9*a-.114*z)*ga((z-274.)/37.)
        r+=1.38*sin(13*a+.047*z)*ga((z-208.)/13.71)
        r-=2.07*ga((z-221.+2.45*cos(4.87*a))/4.37)*max(0.,-c)
        r+=2.41*ga((z-229.+3.31*cos(4*a))/7.41)*max(0.,-c)
        r-=1.17*ga((z-244.+10.81*sin(2*a+.86))/6.17)*ga((abs(g)-1.541)/.674)
        r-=1.374*ga((z-258.+20.43*cos(1.26*a-.34))/5.67)*ga((abs(g)-1.29)/.57)
        return (x+r*s,y-r*c,z+.711*sin(3*a+.04*z)+1.18*sin(4*a+.21)*ga((z-213.)/18.01))
    body=b.pr('Jacket | terry',[(191.,1.87,3.64,51.32,40.83,44.44),(197.,1.43,3.84,54.13,42.31,44.12),
        (201.,1.36,4.02,58.33,45.27,46.37),(207.,1.41,4.39,60.17,47.96,49.18),
        (214.,1.74,4.58,58.14,48.06,50.33),(223.,1.78,4.24,54.73,46.64,51.12),
        (234.,1.91,4.06,48.73,44.07,49.43),(248.,1.81,3.27,44.71,40.33,44.83),
        (267.,1.491,3.03,41.33,35.84,40.11),(284.,1.31,2.89,39.96,32.42,36.31),
        (298.,1.24,2.43,39.03,29.64,33.16),(309.,.93,1.73,34.21,26.22,29.87),
        (316.,.74,1.41,26.8,23.53,26.41),(319.,.67,1.22,22.69,20.44,22.6)],'cloth',.931,162,129,fit,relief)
    def belt(a,x,y,z):
        d=.247*(cos(132*a+.235*sin(z*.77))-.311*cos(264*a))
        return (x+d*sin(a),y-d*cos(a),z+.438*sin(4.*a+.1*z)+.734*cos(3.*a))
    band=b.pr('Waist | ribbed',[(184.75,1.61,3.74,52.31,40.87,43.91),(185.17,1.57,3.71,54.71,42.79,45.63),
        (186.64,1.56,3.61,55.68,43.84,46.32),(189.,1.56,3.57,55.84,43.94,46.27),
        (196.64,1.54,3.57,55.09,43.42,45.19),(198.72,1.46,3.58,55.39,43.82,45.61),
        (200.36,1.42,3.61,56.23,44.21,46.14),(201.41,1.41,3.64,54.31,42.44,44.31)],'rib',.926,660,28,belt)
    b.line('Waist | facing',ringpath(body,201.37,.121,n=223),.913,'fold',1,2)
    b.stitch('Waist | twin needle',[ringpath(body,z,.19,n=208) for z in (202.83,204.274)],r=.174,pitch=1.52)
    b.line('Waist | binding',ringpath(band,186.34,-.046,n=274),.524,'rib',1,2)
    b.set('12   Collar • 堆叠立领')
    def shift(a,x,y,z):
        r=.681*sin(5.*a+.23*z)*ga((z-320.)/7.64)+.51*cos(3.*a+.14*z)
        r+=.143*cos(84*a-.049*z)
        return x+r*sin(a),y-r*cos(a),z-.991*cos(3*a+.821)+1.21*sin(2*a-.339)-.36*cos(a)
    collar=b.pr('Collar | turned over',[(309.51,.77,1.31,24.81,22.94,26.61),(311.47,.77,1.42,27.47,25.39,29.17),
             (314.74,.73,1.49,28.77,26.78,29.73),(317.04,.64,1.56,28.19,27.31,29.36),
             (320.37,.57,1.63,25.27,26.69,26.42),(323.1,.46,1.58,26.11,26.24,26.97),
             (327.14,.31,1.51,28.14,27.47,28.21),(330.21,.31,1.41,27.93,27.14,28.09),
             (332.11,.33,1.38,26.34,26.19,26.67),(332.68,.34,1.33,24.97,24.92,25.76),
             (333.17,.36,1.31,23.56,23.6,23.74)],'cloth',.935,336,36,shift,cap=False,thickness=3.47,offset=-1)
    b.line('Collar | rolled edge',ringpath(collar,332.71,-.131,n=184),.716,'rib',1)
    b.line('Collar | bottom',ringpath(collar,312.63,.11,n=162),.668,'fold',1,2)
    b.stitch('Collar | seam',[ringpath(collar,313.81,.179,n=163)],pitch=1.41,r=.146)
    def zipline(k,z):
        x=3.86+.59*cos(z*.067)+k*2.46
        f=body.front(x,z,strict=False)-1.96
        if z<204.:f=mix(band.front(x,z,strict=False)-.84,f,smooth(197.,203.,z))
        if z>308.:
            f=mix(f,collar.front(x,z,strict=False)-1.32,smooth(309.,315.,z))
        return Vector((x,f,z))
    b.set('13   Zip • 金属拉链')
    center=zipper(b,'Fastener',185.61,328.73,331.36,zipline,gap=5.34,space=1.55,sz=.866,br=2.67)
    for k in LR:
        def edge(u,v,d=0.):
            z=185.03+146.54*v
            x,y,h=zipline(k,z)
            return x+k*(1.82+1.69*u),y+.224+.471*u-d,h
        b.panel('Zip | guard'+grp(k),edge,'cloth',8,197,flip=k<0,thickness=1.61)
        b.line('Zip | bead'+grp(k),[edge(.0,v,.164) for v in series(0,1,218)],.576,'fold',1)
        b.stitch('Zip | needle'+grp(k),[[edge(.766,v,.151) for v in series(.004,.992,219)]],r=.162,pitch=1.53)
    if b.d.get('star_pull',False):
        star(b,center)
    else:
        b.set('13   Zip • 金属拉链')
        b.box('Fastener | pull tab',tuple(Vector(center)+Vector((0.,-4.4,-10.))), (4.8,1.5,10.),.65,'metal',(-8,0,0))
    for k in LR:
        if stage!='collar':arm(b,k)
        if stage!='torso':pocket(b,k,body)
def star(b,C):
    # Pierced bail, rolled edge and faceted star. No material decal.
    b.set('13   Zip • 金属拉链')
    pos=Vector(C)+Vector((.031,-8.21,-16.18))
    def p(x,z,d):return pos+Vector((x-.127*z,-d+.173*z,z+.126*x))
    b.line('Star | loop', [p(1.79*cos(t),9.83+2.68*sin(t),.0) for t in series(0,tau,48)],.724,'metal',1,2)
    out=[]
    for j in range(10):
        a=pi*.5+pi*.2*j
        r=8.61 if j%2==0 else 4.43
        out.append((r*cos(a),r*sin(a)))
    vs=[];fs=[]
    for q,d in [(.817,-1.24),(1.,-.911),(1.,.311),(.931,.79),(.77,.767),(.74,.26),(.681,.387)]:
        vs.extend(p(q*x,q*z,d) for x,z in out)
    for j in range(6):
        for k in range(10):
            a=j*10+k;c=j*10+(k+1)%10
            fs.append((a,c,c+10,a+10))
    vs.extend([p(0.,0.,2.16),p(0.,0.,-1.51)])
    for j in range(10):
        fs.append((70,j+60,(j+1)%10+60))
        fs.append((71,(j+1)%10,j))
    obj=b.s.mesh('Star | pendant',vs,fs,b.mat('metal'))
    for f in obj.data.polygons:f.use_smooth=False
    b.line('Star | bead',[p(x*.934,z*.934,.778) for x,z in out+[out[0]]],.221,'trim',1,2)
def arm(b,k):
    b.set('14   Sleeve • 宽袖和双条纹')
    def drift(t,a):
        w=.476*sin(3*a-10.84*t)+.624*sin(6*a+6.72*t)
        for j,(m,f,d) in enumerate([(.36,2.63,.056),(.491,4.96,.053),(.623,4.13,.046),(.786,3.54,.051)]):
            s=t-m-.081*sin(a*k+.841*j+.61)-.041*cos(2.*a-1.34*j+.77)
            w+=(-f*ga(s/d)+f*.473*ga((s-.061)/.063))*(.604-.218*cos(a))
        w-=1.44*ga((t-.827)/.083)*cos(4.*a+.49*k)
        return w*smooth(.02,.234,t)*smooth(.916,.77,t),.631*sin(3.*a-t*12.31)*sin(pi*t)
    path=[(20.,1.31,302.,8.2,12.1),(28.43,1.41,300.,13.84,17.21),(35.4,2.46,293.91,16.96,19.81),
        (42.51,4.17,284.23,18.71,22.64),(49.77,5.64,273.37,19.89,23.74),
        (55.49,7.33,263.1,21.18,24.31),(57.61,7.13,252.04,21.37,25.93),
        (58.67,2.79,241.61,21.66,25.19),(58.03,-6.53,233.47,21.61,24.41),
        (56.24,-15.91,228.16,20.43,21.54),(53.19,-23.68,225.84,18.27,19.16),
        (49.14,-30.47,224.11,15.31,16.16),(43.88,-33.74,222.53,13.69,15.83),(38.24,-33.65,220.64,12.31,14.38)]
    arm=relax(Bend([(1.162+k*x,y+.51*k,z+.163*k,w,h) for x,y,z,w,h in path],(k,0.,.467),151,.963,drift),.132,.921)
    b.panel('Sleeve | shell'+grp(k),lambda u,v:arm.at(.937*v,tau*u),'cloth',116,113,wrap=True,thickness=2.67)
    def seam(a,d=0):return arm.at(.183+.037*cos(a),a,.121+d)
    b.line('Sleeve | shoulder'+grp(k),[seam(a) for a in series(0,tau,128)],.588,'fold',1,2)
    b.stitch('Sleeve | seam'+grp(k),[[arm.at(.196+.037*cos(a),a,.173) for a in series(.0,tau,128)]],r=.158,pitch=1.57)
    # Rotate both tapes together as the arm turns from outside to facing forward.
    modes=[]
    for j,(_,A,B) in enumerate(arm.frames):
        t=j/arm.n
        n=Vector((k*(1.-.656*smooth(.49,.836,t)),-.176-.149*smooth(.11,.271,t)-1.056*smooth(.407,.81,t),.24+.317*smooth(.31,.91,t)))
        aa=atan2(n.dot(B),n.dot(A))
        if modes:
            aa=modes[-1]+ang(aa-modes[-1])
        modes.append(aa)
    for delta in (-1.,1.):
        def stripe(u,v,d=0.):
            t=mix(.013,.918,v)
            a=along(modes,t*arm.n)+(4.06*delta+2.19*u)/along(arm.g[:,4],t*arm.n)
            return arm.at(t,a,d+.749+.113*(1.-u*u))
        b.panel('Braid | cream'+grp(k),lambda u,v:stripe(2.*u-1.,v),'trim',11,145,thickness=.92)
        for h in LR:
            b.line('Braid | woven edge'+grp(k),[stripe(h,v) for v in series(0.,1.,145)],.19,'trim',1)
            b.stitch('Braid | stitch'+grp(k),[[stripe(h*.74,v,.06) for v in series(.0,.997,132)]],'welt',.141,1.33)
    b.set('15   Wrist • 罗纹收口')
    def end(u,v,d=0):
        return arm.at(.903+v*.097,tau*u,.977+.579*sin(v*pi)+d)
    striped(b,'Cuff'+grp(k),end,57,depth=2.31,periods=(),height=.202,continuous=True)
    for h in (.0,1.):b.line('Cuff | lip'+grp(k),[end(u,h,-.53) for u in series(0,1,147)],.782,'rib',1)
def pocket(b,k,body):
    b.set('16   Pocket • 斜插袋')
    # Rolled mouth of the pocket over the sweatshirt body. Admit the sleeve cuff.
    def rim(u,v,d=.0):
        f=.5*(1.-v)
        x=26.61+21.17*f+2.08*sin(f*pi)+3.23*u
        z=253.1-48.33*f+1.637*u
        y=-32.37-17.43*sin(f*pi)+2.27*(1.-smooth(.003,.326,f))-2.84*f+u*1.68
        return Vector((1.93+k*(x+.33*d),y-d,z))
    def layered(u,v,d=.0):
        p=rim(-.147,1.941*v-.967,-1.22)
        x=1.3+k*(4.1+u*(abs(p.x-1.3)-4.1))
        z=p.z+.61*cos(4*u+.317*v)
        y=body.front(x,z,strict=False)
        q=ga((u-.436)/.38)
        r=body.track(z)
        a=asin(min(.999,max(-.999,spow((x-r[0])/r[2],1./body.exp))))
        edge=body.at(a,z)[1]
        base=min(y-.83,edge-1.41)-.336*cos(u*7.6-v*3.3)
        puff=mix(base-1.21*q-.64*sin(v*pi),p.y,smooth(.081,1.,u))
        y=base-log1p(exp((base-puff)*.93))/.93
        y=mix(y,p.y,smooth(.831,1.,u))
        y+=.624*ga((u-.71-.41*v)/.168)*sin(11.*v-.813)
        return Vector((x,y-d,z))
    b.panel('Pocket | bag'+grp(k),layered,'cloth',57,68,flip=k<0,thickness=1.83)
    for v in (.0,1.):
        def welt(u,t):
            x,y,z=layered(u,v)
            return (x,y+t*(body.front(x,z,strict=False)-y+4.61),z)
        b.panel('Pocket | facing'+grp(k),welt,'cloth',42,9,thickness=1.21,flip=(v==0.)==(k>0))
        b.line('Pocket | bound'+grp(k),[layered(u,v,.117) for u in series(.04,1,64)],.463,'fold',1)
    disk(b,'Pocket | welt'+grp(k),rim,6.46,53.6,2.284,'fold',3.39,.612,1.53,.17,1.192,k<0,33,'rib')
    def cover(u,v):
        x,y,z=rim(.79,1.817*v-.917,-.649)
        return (x-u*3.24*k,y+u*(3.64+3.06*sin(pi*v)),z)
    b.panel('Pocket | fold'+grp(k),cover,'fold',7,55,thickness=1.41,flip=k<0)
    b.stitch('Pocket | tack'+grp(k),[[layered(u,v,.141) for u in series(.056,.942,63)] for v in (.037,.964)],r=.155,pitch=1.53)
