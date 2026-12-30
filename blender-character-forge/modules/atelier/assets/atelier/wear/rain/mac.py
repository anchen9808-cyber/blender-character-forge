"""Red oilskin, turned hood, covered snaps and pockets fitted against the flared dress."""
from detail import *
class Rain:
    def __init__(self,b):
        self.b=b
        self.p=Profile([
            (125,-1.1,.3,74.59,48.93,62.77),(131,-1.,.4,74.44,48.24,62.11),
            (142,-1.1,.19,72.1,47.36,59.68),(168,-.68,.24,65.06,44.36,53.81),
            (191,-.63,.12,57.44,41.71,49.13),(217,.46,.48,49.21,38.42,45.08),
            (232,1.09,.62,47.13,36.86,42.8),(253,1.14,.54,45.62,35.64,40.02),
            (267,1.34,.51,45.32,34.92,38.58),(279,1.64,.38,44.81,33.31,36.32),
            (286,1.85,.35,41.32,31.34,32.14),(292,1.72,.74,35.87,27.57,28.4),
            (299,1.41,.91,25.43,21.31,21.68)],exponent=.941)
    def aof(self,x,z):
        c,y,w,d,r=self.p.track(z)
        return asin(spow(max(-.999,min(.999,(x-c)/w)),1./self.p.exp))
    def cloth(self,a,z,d=.0):
        x,y,_=self.p.at(a,z)
        q=ang(a);c=cos(a);s=sin(a)
        # Streaks radiate from the shoulders, with fabric tension at the snaps.
        side=abs(x-2.4)
        d+=.464*sin(7*a+.012*z)+.311*sin(14*a-.013*z+.71)+.22*cos(a*10-.061*z)
        d+=ga((z-191.)/83.)*(1.24*cos(9*a-.0067*z)+.47*sin(13*a+.034*z))
        d-=1.214*ga((abs(q)-1.05-.013*sin(.106*z))/.083)*ga((z-217.)/76.)
        d+=1.867*ga((abs(q)-.687-.0052*(z-232.))/.189)*ga((z-231)/29.)
        d-=1.313*ga((abs(q)-.595-.0051*(z-231))/.08)*ga((z-223)/26.)
        d+=2.33*sin((z-211.)*.31+side*.179)*ga((z-214.)/20.21)*ga((side-43.)/12.)*max(0,c)
        d+=sin(11.8*q+z*.021)*ga((z-155.)/47.)*smooth(.21,-.75,c)
        d+=.866*ga((abs(a%tau-pi)-.257)/.131)*ga((z-176)/61.)
        d+=.213*cos(a*32-2.67*z*.011)*ga((z-253)/43.)
        front=smooth(.357,.952,c)
        t=smooth(.75,7,side)
        d*=1.-front*(1-t)*.74
        d-=(.38+.062*cos(.625*z))*ga((side-11.24)/1.042)*front
        d+=.33*sin(.694*z+.25*x)*ga((side-11.)/4.32)*front
        d+=.287*sin(37*a+.82)*ga((z-137)/1.41)
        # Keep the frontal sheet in a single chart for pockets.
        return Vector((x+d*s*(1-smooth(.027,.31,c)),y-d*c,z))
    def at(self,x,z,d=.0):
        return self.cloth(self.aof(x,z),z)+Vector((0,-d,0))
    def mid(self,z):return 4.22+.612*sin(z*.027)+.32*sin(z*.093)
    def open(self,z):
        return 1.73+15.99*smooth(265,298,z)**1.037
    def polar(self,k,z):
        return self.aof(self.mid(z)+k*self.open(z),z)
    def surf(self,u,v,d=.0):
        z=mix(127.26,298.6,v)
        a=mix(self.polar(1,z),tau+self.polar(-1,z),u)
        z+=smooth(155,126,z)*(.472+1.28*sin(a)**2+1.11*sin(3*a+.13))
        return self.cloth(a,z,d)
    def shell(self):
        b=self.b;b.set('11   Oilskin • 雨衣裁片')
        b.panel('Mac | skirt',self.surf,'cloth',228,148,thickness=2.41,offset=-1.)
        def rim(u,v,d=0):
            return self.surf(u,v*.0571,.26+d+.435*sin(pi*v))
        b.panel('Mac | hem',rim,'cloth',227,11,thickness=1.2)
        b.line('Hem | turnback',[rim(t,0) for t in series(0,1,289)],.898,'welt',1,2)
        b.line('Hem | fold',[rim(t,1) for t in series(0,1,289)],.29,'welt',1,1)
        b.stitch('Hem | lockstitch',[[rim(t,.869,.207) for t in series(0,1,246)]],r=.168,pitch=1.873)
        for k in (-1,0,1):
            def sel(z,da):
                a=k*(1.59+.031*cos(.035*z)) if k else pi
                return self.cloth(a+da,z,.139)
            b.line('Raincoat | side seam',[sel(t,0) for t in series(129,291,94)],.339,'welt',1)
            b.stitch('Raincoat | seam stitches',[[sel(t,s*.018) for t in series(130,290,108)] for s in LR],r=.149,pitch=1.845)
        b.set('12   Placket • 门襟与按扣')
        def front(u,v,d=0.):
            z=mix(127.32,270.59,v)
            x=self.mid(z)+u*9.12
            di=1.441+.96*(1.-u*u)-.576*sum(ga((z-m)/3.94) for m in (137.01,178.9,220.1,261.3))
            return self.at(x,z,d+di)
        b.panel('Storm flap | cover',lambda u,v:front(2*u-1,v),'cloth',29,165,thickness=2.27,offset=-1.,bevel=.493)
        for k in LR:
            b.line('Storm flap | roll'+grp(k),[front(k,t) for t in series(0,1,165)],.603,'welt',1,2)
            b.stitch('Storm flap | thread'+grp(k),[[front(.812*k,t,.08) for t in series(.012,.994,124)]],r=.149,pitch=1.851)
        b.line('Storm flap | end',[front(t,0) for t in series(-1,1,18)],.613,'welt',1)
        b.stitch('Storm flap | hem',[[front(t,.012,.079) for t in series(-.76,.76,19)]],r=.141,pitch=1.85)
        for z in (137.01,178.9,220.1,261.3):
            t=(z-127.32)/143.27
            popper(b,'Popper | storm flap',front(.022,t,.11),axis_of(front,.022,t),4.37)
        for k in LR:self.pocket(k)
    def pocket(self,k):
        b=self.b;b.set('13   Flapped pocket • 下袋与斜插袋')
        def pocket(u,v,d=0):
            z=165.17+21.31*v-.81*u+.36*k
            x=2.8+k*(40.14+u*17.61-2.32*v-.32*u*v)
            h=1.48+1.05*(1-u*u)*(1-v*v)+.42*v+.28*sin(4*u-3*v)
            return self.at(x,z,h+d)
        disk(b,'Pocket | body'+grp(k),pocket,35.8,42.6,6.49,h=1.64,bead=.674,pitch=1.681,r=.16,hem=1.64,flip=k<0,sub=27)
        def flap(u,v,d=0):
            z=180.46+8.1*v-(1.425-v*1.347)*(1.-sqrt(.023+u*u))-.97*u+.364*k
            x=2.8+k*(38.15+u*17.61-.786*v)
            h=4.31+1.28*(1.-u*u)+.627*cos(3*v-.374*u)-.51*v
            return self.at(x,z,h+d)
        disk(b,'Pocket | flap'+grp(k),flap,37.,16.2,2.13,h=2.41,bead=.684,pitch=1.824,r=.174,hem=1.58,flip=k<0,sub=21)
        popper(b,'Popper | pocket'+grp(k),flap(.03,-.091,.03),axis_of(flap,.03,-.091,k<0),3.52)
        # Slash pocket in a convex welt. It stands proud of the sleeve wrist.
        def lip(t,v,d=0):
            x=2.12+k*(27.69+23.68*t+v*2.38)
            z=219.61-24.61*t+v*2.07-1.09*sin(t*pi)
            base=self.at(x,z,max(0.,d))
            f=sin(t*pi)**.631 if 0<t<1 else 0.
            y=mix(base.y-.62,-40.87+1.74*v-.49*(1-v*v)+7.04*t-d,.039+.961*f**.794)
            return Vector((x,y,z))
        b.panel('Side slit | raised lip'+grp(k),lambda u,v:lip(u,2*v-1),'cloth',56,12,flip=k<0,thickness=2.48,offset=-1)
        for s in LR:
            b.line('Side slit | piping'+grp(k),[lip(t,s) for t in series(0,1,79)],.37,'welt',1)
            b.stitch('Side slit | seam'+grp(k),[[lip(t,.51*s,.18) for t in series(.015,.982,62)]],r=.173,pitch=1.78)
        def inner(t,v):
            edge=lip(t,-.831)
            x=edge.x-k*13.62*v
            z=edge.z-6.03*v
            V=self.at(x,z,-1.731*v)
            return Vector((x,mix(edge.y+.71,V.y,smooth(0,1,v)**.68),z))
        b.panel('Side slit | return'+grp(k),inner,'cloth',51,18,flip=k>0,thickness=1.07)
def coat(b,stage):
    rain=Rain(b)
    rain.shell()
    if stage!='torso':
        if stage!='gear':hood(rain)
        if stage!='collar':
            for k in LR:arm(b,k)

def arm(b,k):
    b.set('14   Sleeves • 叠袖和手腕')
    def M(x,y,z):return (k*x+1.71,y+.66*k,z+.49*k)
    guide=[(*M(x,y,z),w,d) for x,y,z,w,d in [
        (22.7,.0,275.4,13.1,14.3),(31.6,.1,272.6,15.4,18.7),(38.42,1.2,264.7,16.15,19.71),
        (44.6,3.,254.8,15.63,19.81),(50.6,4.11,244.6,16.54,20.33),(54.36,2.,235.7,17.54,19.41),
        (56.23,-3.81,230.,18.67,18.03),(56.48,-10.33,226.41,18.46,18.05),
        (55.11,-17.38,223.8,17.6,17.73),(52.08,-22.31,219.67,16.8,17.34),
        (48.71,-26.26,215.16,15.8,16.26),(47.18,-27.66,212.43,15.6,15.92)]]
    def drape(t,a):
        d=.46*sin(a*3.77+t*12.3)+.27*cos(5*a+7.31*t)
        d+=.21*sin(9*a-t*10.)
        # Bias cut folds bunch along the bent, inner side of the elbow.
        for j,(u,r,w) in enumerate([(.323,2.68,.049),(.497,3.53,.049),(.659,3.16,.042),(.815,3.02,.044)]):
            v=t-u-.052*sin(a+k*j*2.31)-.037*cos(a*2.0+k*2.71*j)
            d+=(-r*ga(v/w)+r*.491*ga((v+.065)/(.063+.031*t)))*(1.+.291*cos(a-.41*j))
        d+=1.651*ga((t-.457)/.292)*(sin(2.11*t+a*4.+k*1.87)*.56+.41*cos(7*a-16.7*t))
        d*=smooth(.071,.271,t)*smooth(.957,.834,t)
        return d,.462*sin(4*a+t*11.6)*sin(pi*t)
    sleeve=relax(Bend(guide,(k,.05,.74),124,.975,drape),.163)
    b.panel('Sleeve | raincloth'+grp(k),lambda u,v:sleeve.at(.946*v,u*tau),'cloth',108,136,wrap=True,thickness=1.76)
    # The short shoulder dart crosses the sleeve-head beneath the hood.
    def dart(a,h=0.0,z=.08):
        t=.199+.052*cos(a+.46*k)+.011*cos(3.*a-.7*k)+h
        return tuple(sleeve.at(t,a,z))
    b.line('Shoulder | welt'+grp(k),[dart(a) for a in series(0,tau,129)],.427,'welt',1,2)
    b.stitch('Shoulder | needle'+grp(k),[[dart(a,.016,.136) for a in series(0,tau,130)]],r=.139,pitch=1.53)
    # Stitch line spirals slightly as the arm turns towards the pocket.
    for h in [0.,.021]:
        path=[tuple(sleeve.at(t,k*(-1.46+.31*t)+h,.144)) for t in series(.21,.86,112)]
        if h:b.stitch('Sleeve | needle'+grp(k),[path],r=.147,pitch=1.724)
        else:b.line('Sleeve | join'+grp(k),path,.384,'welt',1)
    def cuff(u,v,d=0):
        return tuple(sleeve.at(.849+.151*v,u*tau,1.617+.374*sin(pi*v)+d))
    hem(b,'Turned cuff'+grp(k),cuff,'cloth',19,116,2.74,.467,.131,.873)
    b.panel('Turned cuff | inside'+grp(k),lambda u,v:sleeve.at(.714+.286*v,u*tau,-1.386+.441*v),'fold',106,19,wrap=True,flip=True,thickness=.743)
    g=[(*M(x,y,z),w,d) for x,y,z,w,d in [(54.61,-15.,231.,10.41,11.21),(51.,-23.,218.,10.2,10.57),
                    (46.12,-25.81,211.5,9.04,9.71),(42.37,-22.63,205.,8.89,8.49),(38.42,-16.5,198.5,8.05,7.84),(34.,-14.,190.,7.11,7.72),(30.,-12.,185.,4.1,3.76)]]
    relax(Bend(g,(k,0,.852),48,1.),.119).sew(b,'Wrist | tucked'+grp(k),'skin',54)

def hood(rain):
    b=rain.b
    b.set('15   Hood • 雨帽与格纹里布')
    ribbing(b,'Crew | band',[(274,1.21,0,18.74,20.71),(282,1.31,0,20.31,26.74),(291,1.21,-.43,19.57,25.33),(296.22,1.14,-1.,15.3,21.91),(297.66,1.11,-.72,13.21,19.41)],grooves=46,height=.314)
    b.pr('Crew | shirt',[(251,1.11,0,22,24),(270,1.41,0,23.5,31.51),(283,1.27,0,23.11,29.8),(292,1.21,0,17.,21.31)],'rib',1,58,32)
    # Piped rim runs from the throat around the back. The shoulder line slopes towards the nape.
    bot=Track([(0,0,-37.38,266.1),(.08,7.91,-34.63,270.62),(.173,18.86,-31.86,274.7),
        (.32,33.11,-21.49,275.71),(.46,42.21,-8.46,273.73),(.51,43.34,2.,271.9),
        (.62,42.87,22.,261.43),(.77,32.04,40.81,248.02),(.9,18.74,45.86,239.66),(1.,0,47.62,238.27)])
    rim=Track([(0,0,-38.25,266.13),(.08,6.78,-39.1,275.11),(.173,21.8,-39.3,282.67),
        (.32,40.8,-29.94,288.52),(.46,49.32,-10.16,292.39),(.51,50.01,3.97,295.74),
        (.62,47.83,23.78,298.71),(.77,38.43,45.54,299.1),(.9,19.43,54.98,297.4),(1.,0.,55.74,297.21)])
    top=Track([(0,0,-36.34,266.82),(.08,4.17,-35.7,277.48),(.173,9.47,-31.76,289.72),
        (.32,20.23,-26.72,302.58),(.46,29.44,-11.17,310.1),(.51,29.78,3.17,315.2),
        (.62,31.26,16.8,316.86),(.77,26.88,30.73,314.49),(.9,16.88,40.42,313.11),(1.,0.,42.12,312.44)])
    def polar(u):
        k=1 if u<.5 else -1
        t=2*min(u,1.-u)
        return k,t
    def out(u,v,h=0):
        k,t=polar(u)
        a,b,c=bot(t);x,y,z=rim(t)
        q=smooth(.0,.12,t)
        theta=t*pi
        r=sin(pi*v)
        back=smooth(.369,1.,t)
        p=smooth(.34,.72,t)
        l=(.43*sin(t*18.74-4.5*v+k)*sin(theta)+.294*cos(t*22.1+1.8*v)+.343*sin(theta*5.-19*v))*r
        l+=.611*sin(5.81*t-.6*k)*r-.148*cos(.224*z+27*t)*r
        c1=1.32+.31*sin(8.7*theta)+1.057*ga((t-.27)/.21)
        swell=((c1+4.02*p-1.16*ga((v-.791)/.049))*r+h+l)*q
        stretch=sin(theta)*.84+.32*sin(2*theta)
        xx=mix(a,x,v)+swell*stretch
        yy=mix(b,y,v)-cos(theta)*swell+10.32*back*sin(pi*v)**.836
        zz=mix(c,z,v)+.35*swell*sin(theta)+.483*r*sin(17.1*t)-.411*back*cos(t*31.)*r
        # The folded point is continuous with the storm flap, even at v=0.
        return Vector((4.17-3.37*t+3.37*(1-k)*t*(1-t)*.16+k*xx,yy,zz))
    def lining(u,v,h=0):
        k,t=polar(u)
        x,y,z=top(t)
        end=Vector((4.17-3.37*t+k*x,y,z))
        p=out(u,1.)
        f=sin(v*pi)*smooth(.0,.19,t)
        theta=t*pi
        up=Vector((.79*k*sin(theta),-cos(theta),.63))
        amp=(4.39+.81*sin(26*t+4.2*v)+1.16*cos(7.68*t))*f+h
        return mix(p,end,v)+up*amp
    b.panel('Hood | outside',out,'cloth',238,54,thickness=1.52,offset=-1)
    b.panel('Hood | gingham',lining,'fold',256,47,thickness=1.5,offset=-1)
    def tape(u,v,h=0):
        k,t=polar(u)
        span=.125+.264*smooth(.19,.49,t)+.194*smooth(.82,.96,t)
        return lining(u,v*span,.42+.12*sin(pi*v)+h)
    b.panel('Hood | facing',tape,'cloth',262,21,thickness=1.08,offset=-1)
    b.line('Hood | turned edge',[tape(u,1.,.114) for u in series(0.,1.,351)],.371,'welt',1,2)
    b.stitch('Hood | top seam',[[tape(u,.823,.17) for u in series(.03,.97,318)]],r=.143,pitch=1.81)
    def ret(u,v):
        k,t=polar(u)
        p=lining(u,1)
        q=out(u,0.)
        return mix(p,q,v)+Vector((-k*3.68*sin(pi*t),3.73*cos(t*pi),-.53))*(sin(pi*v)*smooth(0.,.17,t))
    b.panel('Hood | reverse',ret,'fold',158,23,thickness=1.27,offset=-1)
    for a in [.0,1.]:
        b.line('Hood | rolled piping',[out(t,a) for t in series(0,1,322)],1.041 if a else .84,'welt',1,3)
    b.stitch('Hood | rim stitches',[[out(t,.857,.198) for t in series(.012,.988,319)]],r=.181,pitch=1.752)
    for k in LR:
        a=.5+k*.064
        b.line('Hood | gusset'+grp(k),[out(a,t,.106) for t in series(0,1,78)],.363,'welt',1)
        b.stitch('Hood | parallel needle'+grp(k),[[out(a+k*.0052,t,.127) for t in series(.021,.977,77)]],r=.155,pitch=1.633)
    b.set('16   Laces • 抽绳和结头')
    for k in LR:
        t=.088 if k>0 else .912
        c=out(t,.889,.114)
        a=unitv((k*.23,-.969,-.081))
        eyelet(b,'Grommet'+grp(k),c,a,2.53)
        tip=Vector((c.x+.44*k,-47.11,254.95-2.31*k))
        g=[c,c+a*2.03,c+a*4.24+Vector((0,0,-1.63)),c+a*6.11+Vector((.236,0,-7.2)),tip+Vector((.253,-.132,6.21)),tip,tip+Vector((.1,.14,-5.72))]
        cable(b,'Mac string'+grp(k),g,1.49,'rib',.214,3,7.65+.52*k)
        b.disc('Mac string | stopper'+grp(k),tip,3.07,3.51,'trim',Z,.92,36)
        for s in LR:
            c0=tip+Vector((s*.871,-.01,-3.48))
            b.ball('Mac string | knot'+grp(k),c0,(1.83,2.16,2.64),'rib',(0,8*s,0),20)
            b.lines('Knot | thread'+grp(k),[circ(c0+Vector((0,0,z)),1.69,1.99,count=26) for z in (-.637,0.,.698)],.173,'rib',1,0)
