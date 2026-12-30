"""Forest green letter jacket over a warm-white T-shirt. Open press studs and a satin flash."""
from ribbed import *
def tee(b):
    b.set('11   Jersey • 短袖内搭')
    def drape(a,x,y,z):
        S=sin(a);C=cos(a)
        w=1.69*cos(5.*a-.091*z)*ga((z-236.)/42.)+.831*sin(7*a+.084*z)
        w+=1.86*cos(9*a-.117*z)*ga((z-213.)/18.)+.446*cos(11*a+.153*z)
        w+=1.16*sin(.71*z-.376*x)*ga((z-216.-x*.13)/12.51)*max(C,0.)
        w+=.697*cos(.39*z-.184*x)*ga((z-215.)/18.)*max(C,0.)
        w*=smooth(318,251,z)
        lift=(14.68*abs(S)**2+2.*S-.47*cos(3*a)+2.14*sin(3*a)+8.44*ga((S-.69)/.34)*max(0,C))
        bind=smooth(245,219,z)*(.37+.63*smooth(.73,-.03,C))*smooth(199.,207.,z)
        x-=S*4.63*bind
        y+=C*5.89*bind
        w*=1.-.724*bind
        lift-=6.93*smooth(.641,-.107,C)*abs(S)
        f=smooth(.57,-.23,C)*smooth(215.,205.,z)
        x+=f*S*2.83
        y-=f*C*4.1
        w*=1.-.827*f
        return x+w*S,y-w*C,z+lift*smooth(236,199,z)
    tee=b.pr('Tee | soft jersey',[(199.,1.,.91,49.81,47.31,44.86),(203.,1.,.88,50.93,47.88,45.41),
        (213.,1.21,.66,51.27,48.11,45.63),(224.,1.16,.57,47.89,46.81,42.36),(241.,1.06,1.14,44.96,40.62,37.41),
        (267.,1.61,0.,41.54,36.87,34.36),(281.,1.45,.54,40.51,32.41,30.58),(297.,1.31,.7,38.19,29.37,27.54),
        (311.,1.29,1.,34.06,24.81,23.33),(319.,1.21,.4,24.16,20.46,20.32),(324.3,.71,0.,16.87,17.96,17.79)],
        'cloth',.892,178,106,warp=drape)
    for z,r in [(199.,.61),(204.21,.29)]:
        b.line('Tee | hem',ringpath(tee,z,.061,n=207),r,'rib',1)
    b.stitch('Tee | lockstitch',[ringpath(tee,z,.146,n=278) for z in (202.47,203.55)],r=.124,pitch=1.71)
    ribbing(b,'Tee | neck',[(318.,.78,.7,25.61,21.67),(319.,.87,.71,26.73,22.98),(323.12,.77,.38,20.98,20.31),(325.71,.81,.29,16.31,17.78),(326.23,.7,.25,15.82,17.18)],grooves=69,height=.198)
class Coat:
    def __init__(self,b):
        self.b=b
        self.sh=Profile([(208.,1.,.73,52.31,48.86,44.62),(214.,1.1,.74,51.64,47.,43.71),(221.,1.12,.48,51.51,48.81,44.68),
            (228.,1.24,.43,53.21,51.43,46.33),(234.,1.18,.28,55.81,52.87,48.57),(242.,1.14,.13,55.09,51.64,48.91),
            (254.,1.26,.11,52.49,47.68,45.11),(271.,1.47,.24,50.71,42.16,40.83),(284.,1.6,.28,49.23,39.37,38.21),
            (299.,1.68,.35,50.73,36.53,35.21),(310.,1.51,.72,48.76,32.79,31.58),(315.,1.42,.59,44.67,30.64,28.71),
            (321.,1.14,.51,37.12,28.16,25.19),(326.3,.86,.44,25.67,24.53,23.14),(329.,.72,.49,21.48,22.28,21.33)],exponent=.916)
    def angle(self,k,z):
        theta=.052+.366*smooth(295.,207.,z)**2.3
        theta+=.034*sin(.033*z+.416*k)+.076*smooth(282.,329.,z)**2.06
        return k*theta
    def field(self,a,z,h=0):
        x,y,_=self.sh.at(a,z)
        s,c=sin(a),cos(a);q=ang(a);L=abs(q)
        back=max(0,-c);front=max(0,c)
        g=smooth(1.08,.071,L)
        v=ga((z-233.)/19.86)
        d=.33*cos(6.94*q+.061*z)+.383*sin(10.*a+.079*z)
        d+=1.27*ga((z-237.)/24.)*cos(12*a-.038*z)
        d+=1.33*ga((z-245.)/18.2)*sin(9*a+.13*z)
        d-=1.51*ga((z-262.)/29.)*ga((L-.725-.0044*(z-251.))/.057)
        d+=1.32*ga((z-273.)/32.)*ga((L-.91-.0041*(z-247.))/.14)
        d+=v*(1.27*cos(a*17+.071*z)+.48*cos(31.*a-.028*z)+1.71*ga((z-234.)/7.5)*sin(7.*a+z*.12))
        d+=.72*ga((z-251.)/33.)*ga((L-1.46)/.413)*sin(.61*z+.421*x)
        d*=smooth(212.,233.,z)*smooth(325.,308.,z)
        d+=h+(3.47*front+1.86*back+.617)*smooth(238.,216.,z)
        u=smooth(241,208,z)
        zr=z+u*(1.76+.94*sin(3*a-.37)+2.69*g+5.42*ga((q-.57)/.39))
        # neck opening sits lower at the front
        zr-=13.31*smooth(285.,329.,z)*front**2.36
        return Vector((x+s*d,y-c*d,zr))
    def at(self,x,z,d=0):
        cx,cy,w,dep,r=self.sh.track(z)
        a=asin(spow(max(-.998,min(.998,(x-cx)/w)),1./self.sh.exp))
        return self.field(a,z,d)
    def around(self,u,z,d=0):
        return self.field(mix(self.angle(1,z),tau+self.angle(-1,z),u),z,d)
    def core(self):
        b=self.b;b.set('12   Varsity • 棒球服')
        b.panel('Body | wool',lambda u,v:self.around(u,208.+121.*v),'cloth',222,132,thickness=2.56,offset=-1)
        def waistband(u,v,d=0):
            return self.around(u,208.+17.63*v,1.417+.391*sin(pi*v)+d)
        striped(b,'Waist',waistband,153,height=.131)
        for k in LR:
            def shoulder(t,d=0.):
                z=297.3+30.73*t
                a=pi*.5-.073+.164*cos(pi*t)
                return self.field(k*a,z,d)
            b.line('Body | shoulder'+grp(k),[shoulder(t) for t in series(0,1,42)],.511,'welt',1)
            b.stitch('Body | needle'+grp(k),[[shoulder(t,.467) for t in series(0,1,42)]],r=.146,pitch=1.78)
            self.binding(k)
            self.inset(k)
        self.neck()
    def neck(self):
        b=self.b;b.set('13   Neckline • 条纹领与门襟')
        def neckband(u,v,d=0):
            a=mix(self.angle(1,329.),tau+self.angle(-1,329.),u)
            phi=a+.411*v*sin((pi-a)*.64)
            x=.72+(21.74+1.33*v)*spow(sin(phi),.937)
            y=.49-(24.04-.41*v)*spow(cos(phi),.957)
            z=327.04-12.28*max(0,cos(a))**2.36+v*(15.833+2.86*max(0,cos(a)))
            d+=1.41*sin(pi*v)+1.247
            return Vector((x+sin(phi)*d,y-cos(phi)*d,z))
        striped(b,'Collar',neckband,74,height=.158,depth=2.85,periods=((.216,.402),(.568,.764)))
    def binding(self,k):
        b=self.b;b.set('13   Neckline • 条纹领与门襟')
        def end(u,z,d=0.):
            wt=.19+.151*smooth(291.,329.,z)
            a=self.angle(k,z)+k*wt*u
            return self.field(a,z,d+1.068+.66*sin(pi*u)+1.42*smooth(229.,225.,z))
        b.panel('Placket | facing'+grp(k),lambda u,v:end(u,208.+121.*v),'cloth',17,113,flip=k<0,thickness=2.97)
        for h in (.01,.98):
            b.line('Placket | edge'+grp(k),[end(h,z,.121) for z in series(208.,329.,132)],.612,'welt',1,2)
            b.stitch('Placket | needle'+grp(k),[[end(.162+.693*h,z,.171) for z in series(209.,327.6,117)]],r=.152,pitch=1.64)
        for j,z in enumerate([213.19,221.64,245.67,277.09,311.93]):
            center=end(.455,z,.429);axis=axis_of(end,.455,z,k<0)
            b.disc('Snap | base'+grp(k),center,2.8,.954,'metal',axis,.412,37)
            b.line('Snap | rim'+grp(k),circ(center+axis*.482,2.324,normal=tuple(axis),count=32),.294,'metal',1,2)
            if k>0:popper(b,'Snap | dome'+grp(k),center,axis,2.32,'metal','metal')
            else:
                b.disc('Snap | well',center+axis*.517,1.396,.127,'rim',axis,.041)
                b.disc('Snap | inner',center+axis*.687,.841,.69,'metal',axis,.146)
    def inset(self,k):
        b=self.b;b.set('12   Varsity • 棒球服')
        def area(u,v,d=0):
            x=35.86+5.67*u+4.62*v-.68*v*v
            z=254.29-13.21*v+1.39*u
            return self.at(k*x+1.11,z,d+.776)
        disk(b,'Welt pocket | slot'+grp(k),area,11.34,27.98,1.03,'welt',1.1,.39,0.,flip=k>0)
        def braid(u,v,d=0):
            return area(-.094+.583*u,v,d+1.14+.37*cos(.5*pi*u))
        disk(b,'Welt pocket | ivory'+grp(k),braid,6.56,27.61,.76,'rib',1.33,.364,1.32,.128,.978,k>0,25,'rib')

    def bolt(self):
        b=self.b;b.set('15   Flash • 闪电绣片')
        # A filled non-convex outline built in three bands, with laid satin stitches.
        corners=[(26.41,309.11),(36.52,309.11),(31.15,301.03),(36.61,301.03),(19.82,282.53),(25.79,296.08),(19.86,296.08)]
        def depth(x,z):return 1.52+.077*cos((x-.618*z)*5.88)
        def at(x,z,h=0.):return self.at(x,z,h+depth(x,z))
        borders=[]
        for p,q in zip(corners,corners[1:]+corners[:1]):
            borders.extend([at(mix(p[0],q[0],t),mix(p[1],q[1],t),.14) for t in series(0,1,17)[:-1]])
        b.line('Flash | satin edge',borders+[borders[0]],.564,'trim',1,2)
        def span(a,b,z):
            p=corners[a];q=corners[b]
            return mix(p[0],q[0],(z-p[1])/(q[1]-p[1]))
        threads=[]
        for low,high,i,j,l,h in [(282.53,296.08,4,5,4,3),(296.08,301.03,6,0,4,3),(301.03,309.11,6,0,2,1)]:
            def fl(u,v,off=0.):
                z=mix(low+.004,high,v)
                return at(mix(span(i,j,z),span(l,h,z),u),z,off)
            b.panel('Flash | laid silk',fl,'rib',18,29,thickness=1.72)
            for v in series(.008,.998,round((high-low)/.385)):
                threads.append([fl(u,v,.147+.071*sin(pi*u)) for u in series(.012,.99,9)])
        b.lines('Flash | embroidered',threads,.113,'fold',1,0)
def sleeve(b,k):
    b.set('14   Sleeves • 象牙色袖筒')
    def M(x,y,z):
        f=smooth(254.,218.,z)
        return k*(x+2.717*f)+1.23,y+.27*k+4.11*f,z+.46*k
    def drift(t,a):
        d=.536*sin(4*a-10.7*t)+.942*sin(8*a+5.43*t)
        for j,(g,p,w) in enumerate([(.421,3.53,.052),(.563,5.11,.053),(.707,4.96,.05),(.829,3.14,.039)]):
            q=t-g-.067*sin(a+.47*k+1.53*j)-.045*cos(2*a+.69*j-.17*k)
            d+=(.73+.28*cos(a+k*.83))*(-p*ga(q/w)+p*.589*ga((q-.071)/.076))
        d-=2.21*ga((t-.867)/.083)*cos(5*a+.477)
        return d*smooth(0.,.31,t)*smooth(.811,.704,t),sin(pi*t)*cos(3.*a-t*11.7)*.567
    g=[(*M(x,y,z),w,h) for x,y,z,w,h in [
        (24.,.5,309.,11.,16.),(32.11,.71,306.,14.83,18.7),(39.2,1.5,299.7,17.16,20.4),
        (47.91,2.94,288.46,17.7,21.42),(55.34,4.63,275.69,18.3,22.51),(59.11,4.81,263.94,19.03,22.71),
        (60.68,1.74,254.37,19.54,21.94),(61.73,-4.11,246.31,19.34,21.36),
        (60.44,-11.83,239.51,19.44,20.51),(57.71,-17.16,234.12,18.27,19.51),
        (54.56,-20.81,230.65,14.96,15.7),(52.43,-24.11,227.23,13.53,14.26),(49.71,-27.06,222.81,13.17,13.75),(46.64,-29.11,217.67,12.81,13.43)]]
    arm=relax(Bend(g,(k,0.,.66),147,.978,drift),.166)
    # A dark, double-bound armhole with twin-needle topstitch.
    def cuffline(a):return .116+.055*cos(a-.24*k)
    b.panel('Sleeve | melton'+grp(k),lambda u,v:arm.at(mix(cuffline(tau*u)-.013,.819,v),tau*u),'cloth',112,124,wrap=True,thickness=2.16)
    b.panel('Shoulder | yoke'+grp(k),lambda u,v:arm.at(cuffline(tau*u)*v,tau*u,.184),'fold',112,33,wrap=True,thickness=1.99)
    def seam(a,t=0,d=0):return arm.at(cuffline(a)+t,a,.34+d)
    b.panel('Shoulder | binding'+grp(k),lambda u,v:seam(tau*u,.029*(v-1.),.317),'fold',106,8,wrap=True,thickness=1.98)
    b.line('Shoulder | seam'+grp(k),[seam(a) for a in series(0,tau,131)],.861,'welt',1,2)
    b.stitch('Shoulder | thread'+grp(k),[[seam(a,-.012,.648) for a in series(0,tau,117)]],r=.162,pitch=1.62)
    b.line('Sleeve | join'+grp(k),[arm.at(t,-k*1.139+.086*sin(t*4.46),.149) for t in series(.16,.776,96)],.384,'rib',1)
    b.set('16   Cuffs • 针织袖口')
    def band(u,v,d=0.):
        return arm.at(.797+.203*v,u*tau,1.11+.67*sin(pi*v)+d)
    striped(b,'Cuff'+grp(k),band,56,depth=3.66,periods=((.233,.39),(.564,.731)),continuous=True)
    for h in (0.,1.):b.line('Cuff | rolled'+grp(k),[band(u,h,-1.06) for u in series(0,1,124)],1.556,'rib',1,2)
    # Visible wrist and thumb base. Remainder of the hand sits inside the slant pocket.
    b.set('17   Wrist • 插袋手腕')
    path=[(*M(x,y,z),w,h) for x,y,z,w,h in [
        (51.6,-25.31,230.,8.31,9.71),(49.61,-27.11,222.86,9.78,9.74),
        (45.63,-27.61,216.58,9.63,9.46),(44.03,-25.46,208.41,9.44,9.42),
        (40.04,-22.71,202.37,9.14,8.17),(36.11,-18.21,195.81,7.54,8.36),(32.84,-13.31,188.,5.57,6.41)]]
    relax(Bend(path,(k,0.,.33),62,1.),.28).sew(b,'Hand | tucked'+grp(k),'skin',51)
def jacket(b,stage):
    tee(b)
    coat=Coat(b);coat.core()
    if b.d.get('varsity_bolt',False):coat.bolt()
    for k in LR:sleeve(b,k)
