"""Overlap of quilting, collar, tucked sleeves and separate nylon tapes.
Local units are pixels measured from the front, side and back winter sheet.
"""
from sew import *
from ice import Snowfall
def waves(a,d):
    return .328*sin(a*31+.171*d)+.191*cos(a*46-.309*d-1.13)+.17*sin(a*57+.34*d+1.13)+.142*sin(a*84-.271*d)
class Shell:
    def __init__(self,b):
        self.b=b
        self.p=Profile([(178,-3,.46,49,41,46),(181,-3,.51,58.46,47.54,52),(187,-3,.67,60.05,48.03,52.85),
               (198,-3.46,.88,62.29,49.41,53.02),(209,-3.8,1.1,61.18,49.69,53.24),
               (228,-2.78,1.23,54.04,47.82,50.21),(252,-1.86,1.07,52.21,45.12,47.71),
               (272,-.84,.33,51.4,41.78,43.8),(282,-.22,.34,50.35,39.8,41.5),(292,-.12,1,45.61,36.3,38.91),
               (300,.3,1.16,36.1,31.58,31.31),(305,.5,1.,32.,28.94,27.83),(310,1,.9,28.8,24.14,24.18),
               (313,1.4,1.45,26.63,23.3,21.42)],exponent=.863)
    def band(self,a,i):
        k=sin(a);c=cos(a);f=smooth(-.823,.827,c)
        z=mix([183.1,188.71,207.91,233.49,257.63,309.41][i],[180.47,186.43,217.18,250.48,271.06,306.47][i],f)
        return z+1.44*k+.716*sin(3*a+.371*i)-.41*sin(a*5+.523*i)+[3.96,2.67,.84,.41,1.17,1.69][i]*(k*k)
    def gap(self,z):
        return 4.26+.62*sin(.224*z)*ga((z-227)/56)+12.4*smooth(287,312,z)**1.17
    def unzip(self,z):
        _,_,w,*_=self.p.track(z)
        return asin(min(.99,(self.gap(z)/w)**(1/self.p.exp)))
    def point(self,a,i,v,d=0):
        z=mix(self.band(a,i),self.band(a,i+1),v)
        cx,cy,w,_,_=self.p.track(z)
        f=sin(a);c=cos(a)
        x,y,_=self.p.at(a,z)
        u=ang(a)
        # Loft grows in the middle of each quilted cell, compresses at the stitched valleys.
        dist=(min(v,1.-v))*[6.3,28.,34.,21.,35.][i]
        puff=max(.000001,sin(pi*v))**.527
        radius=[1.2,4.16,4.53,4.17,2.42][i]
        rip=waves(a+.23*i,dist)
        amt=1.11*ga(dist/3.96)+.245
        bulge=puff*(radius+.735*sin(a*8+.326*z)*sin(a*.69+1.))
        if i==0:bulge+=.741*sin(60*a+v*.39)+.293*cos(97*a-v*.284)
        if i==2 or i==1:bulge-=2.26*ga((abs(u)-.886)/.204)*ga((z-213.)/18.)
        if i==4:bulge+=.85*cos(a*14.)*ga((z-286.)/10.)
        opening=abs(x-cx)-self.gap(z)
        bulge+=amt*rip-1.03*ga(dist/.78)+.41*sin(z*.27+a*9.67)
        bulge+=1.26*sin(z*.69-abs(x)*.68)*ga((opening-2.)/6.)*ga(u/.63)
        bulge*=.074+.926*smooth(.41,10.12,opening)
        z+=.355*sin(a*26+i*.17+v*.17)*smooth(9.,0.,dist)
        x+=.29*ga(u/.538)+.17*cos(z*.17)
        return x+(d+bulge)*f,y-(d+bulge)*c-1.54*ga(opening/6.63)*ga(u/.63),z
    def at(self,u,i,v,d=0):
        z=mix(self.band(0,i),self.band(0,i+1),v)
        h=self.unzip(z)
        return self.point(mix(h,tau-h,u),i,v,d)
    def border(self,k,z,dx=0):
        x,y,u=self.p.at(self.unzip(z)*k,z)
        return x+k*dx+.17*cos(z*.17),y-2.79,z
    def xz(self,x,z,h=.0):
        cx,cy,w,_,_=self.p.track(z)
        a=asin(spow(max(-.997,min(.997,(x-cx)/w)),1./self.p.exp))
        j=max(0,min(4,sum(z>self.band(a,v) for v in range(6))-1))
        d=sat((z-self.band(a,j))/(self.band(a,j+1)-self.band(a,j)))
        for _ in range(5):
            X,Y,Z=self.point(a,j,d)
            a+=(x-X)/w
            d=sat(d+(z-Z)/(self.band(a,j+1)-self.band(a,j)))
        return x,Y-h,z
    def build(self):
        b=self.b
        b.set('12   Quilting • 分格羽绒')
        for i,name in enumerate(['Hem | elastic','Down | waist','Down | chest','Down | upper','Yoke | storm panel']):
            b.panel(name,lambda u,v:self.at(u,i,v),'cloth' if i in (1,2,3) else 'fold',303,[14,31,35,27,32][i],thickness=2.26,offset=-1)
            if i>0:
                pts=[self.at(u,i,0,.15) for u in series(0,1,327)]
                b.line(name+' | pressed',pts,.305,'welt',1)
                b.stitch(name+' | stitch',[[self.at(u,i,.023,.097) for u in series(0,1,249)]],r=.186,pitch=1.61)
        b.stitch('Hem | lock stitches',[[self.at(u,0,.24,.145) for u in series(0,1,249)]],r=.172,pitch=1.62)
        for k in LR:
            path=[self.point(k*(1.59+.04*cos(pi*t)),i,t,.33) for i in range(1,5) for t in series(.0,1.,25)[:-1]]
            b.line('Quilt | side'+grp(k),path,.46,'welt',1)
            b.stitch('Quilt | seam'+grp(k),[path],r=.148)
        b.set('13   Fastenings • 门襟与拉链')
        ribbing(b,'Sweater | marl',[(264,1.,0,30,31),(281,.83,0,28.,34.1),(297,.7,-1.,23.,29.5),(303,1,-2.,18.86,23.78),(311,1.24,-2.,15.09,21.64)],grooves=38)
        b.pr('Sweater | inside',[(226,1.,0,25,34),(280,.83,0,20.,34.6),(294,.7,-1.,16.,28.8),(301,1,-1,15.45,24.)],'rib',1,56,52)
        zipper(b,'Coat zipper',180.85,282.83,309.2,lambda k,z:self.border(k,z,-1.41),gap=6.9,space=1.56,sz=1.11,br=2.87)
        for k in LR:
            # A padded frame bridges, instead of following, the waist quilting valley.
            centers=Track([(0,52.86,-34.7,191.58),(.09,51.43,-38.65,194.8),(.29,47.7,-41.78,201.64),
                           (.58,41.68,-42.25,213.19),(.83,36.16,-41.53,222.48),(1.,33.5,-39.72,228.34)])
            def pip(t,v,d=0):
                x,y,z=centers(t)
                return (-2.31+k*(x+v*3.07+1.27),y+v*2.16-2.21*(1-v*v)-d-1.3*sin(pi*t)-3.42*smooth(.71,1.,t),z+1.24*v)
            b.panel('Slash pocket | padded lip'+grp(k),lambda u,v:pip(v,u*2-1),'cloth',14,62,flip=k<0,thickness=2.65,offset=-1,bevel=.547)
            for s in LR:
                b.line('Slash pocket | piping'+grp(k),[pip(t,s) for t in series(.0,1,73)],.56,'welt',1)
                b.line('Slash pocket | cap'+grp(k),[pip(.5+.5*s,t) for t in series(-1,1,18)],.57,'welt',1)
            b.stitch('Slash pocket | stitching'+grp(k),[[pip(t,v,.11) for t in series(.01,.99,55)] for v in (-.736,.73)],r=.156,pitch=1.462)
            def gusset(u,v):
                x,y,z=pip(v,-.81)
                x-=k*5.68*u
                return x,mix(y+.74,self.xz(x,z,-3.74)[1],smooth(0,1,u))+.86*sin(u*pi),z
            b.panel('Slash pocket | gusset'+grp(k),gusset,'cloth',12,66,flip=k>0,thickness=.912)
def sleeves(b,k):
    b.set('14   Sleeves • 弯袖')
    a0=2.9 if k<0 else -1.7
    guide=[(27,-.85,280,11.1,14.4),(39,-1,277,23,23.2),(49,-.5,270,24.1,24.6),(56,1.61,262,23.94,23.92),
        (61.13,3.04,253.,24.87,24.21),(64.06,2.68,244.2,25.05,23.87),
        (65.08,-2.69,236.6,25.23,23.64),(65.13,-9.56,230.86,24.79,22.83),(64.25,-15.31,225.71,22.63,21.77),(61.8,-21.37,221.,21.52,20.38),
        (57.92,-24.12,218.3,20.51,19.63),(53.56,-24.61,215.6,17.91,17.51)]
    G=[(x*k-2.19,y+k*1.18,z+a0*(1-(i/12))*.52,w,d) for i,(x,y,z,w,d) in enumerate(guide)]
    def detail(t,a):
        # Three compressible down sections. Short wrinkles at the elbow.
        d0=t-.262-.029*cos(a+.71)
        d1=t-.493-.027*sin(a+.25)
        d2=t-.719-.046*sin(a+.471)
        g=min(abs(d0),abs(d1),abs(d2),abs(1-t))
        d=2.81*(1.-ga(g/.078))-1.31*ga(g/.025)
        d+=.267*sin(12*a+4.34*t)+.451*cos(7*a-8.26*t)+.53*cos(5*a+28*t)
        d+=waves(a+.056*sin(13*t),t*96.)*(.217+.914*ga(g/.038))
        d+=(-2.06*ga((t-.603+.035*cos(2*a))/.034)+1.8*ga((t-.678)/.042))*ga(ang(a-1.)/1.83)
        return d*smooth(.04,.18,t),.87*sin(a*4+8*t)*sin(pi*t)
    sleeve=Bend(G,(k,0.,.63),n=141,ex=.966,detail=detail)
    relax(sleeve,.151,.993)
    n=131
    coat=sleeve.sew(b,'Down sleeve'+grp(k),'cloth',n)
    coat.data.materials.append(b.mat('fold'))
    for j in range(51):
        for m in range(n):
            a=(m+.5)*tau/n;t=(j+.5)/sleeve.n
            if t<.262+.029*cos(a+.71):coat.data.polygons[j*n+m].material_index=1
    coat.data.polygons[-2].material_index=1
    for j in range(3):
        def seam(a):
            return [.262+.029*cos(a+.71),.493+.027*sin(a+.25),.719+.046*sin(a+.471)][j]
        path=[sleeve.at(seam(a),a,.297) for a in series(0,tau,n)]
        b.line('Arm | baffle'+grp(k),path,.269,'welt',1)
        b.stitch('Arm | topstitch'+grp(k),[[sleeve.at(seam(a)+.009,a,.226) for a in series(0,tau,n)]],r=.147,pitch=1.75)
    # Knit emerges from beneath the compressed end. Last rows disappear into body.
    d=unitv((-k*.84,-.247,-.442))
    q=sleeve.frames[-1][0]+Vector((-k*1.,-1.092,-.32))
    G=[(*tuple(q+d*t+Vector((-k*max(0,t-5)*.104,.14*max(0,t-9),0))),w,v) for t,w,v in [(-6,15.69,15.91),(-.82,16.51,16.74),(5.,16.28,15.71),(12,14.84,14.36),(20.3,10.44,11.96)]]
    hem=Bend(G,sleeve.frames[-1][1],31,.982,lambda t,a:(.357*cos(a*34+.19*sin(8*t)),0))
    # Carry ribbing behind the raised welt. Its edge is not quite a straight diagonal.
    bare=hem.at
    def tucked(t,a,push=0,out=0):
        p=bare(t,a,push,out)
        d=(p.x+2.31)*k-(43.56-.527*(p.z-212.))
        ease=smooth(5.26,-.89,d)*smooth(.07,.37,t)
        p.y+=ease*(2.92+max(0.,-38.13-p.y))
        return p
    hem.at=tucked
    hem.sew(b,'Pocket cuff'+grp(k),'rib',204)
    b.line('Pocket cuff | edging'+grp(k),hem.ring(.36,.08,130),.521,'trim',1)
    b.lines('Pocket cuff | knit'+grp(k),[[hem.at(t,tau*(j+.23)/34+.007*sin(33*t),.18) for t in series(0,.8,25)] for j in range(34)],.156,'rib',1,0)
    b.set('16   Flurries • 肩膀积雪')
    drift=Snowfall(b,316+k)
    R=drift.rg.uniform
    for j in range(6):
        t=R(.092,.241);a=k*R(.296,1.31)
        for l in range(drift.rg.randint(8,25)):
            v=R(-.059,.059);da=R(-.251,.24)
            rad=R(.163,1.03) if l else R(1.4,1.97)
            drift.rub(tuple(sleeve.at(t+v,a+da,rad*.427)),(rad,rad*.846,rad*.799),None,2 if rad>.8 else 1,.38)
    drift.flush('Shoulder | powder'+grp(k))
def parka(b,stage):
    Shell(b).build()
    if stage not in ('torso','collar'):
        for k in LR:sleeves(b,k)
    if stage not in ('torso','gear'):hood(b)
def hood(b):
    b.set('15   Hood • 帽沿和抽绳')
    def face(t,v,d=0):
        start=.167+.147*v
        a=mix(start,tau-start,t);c=cos(a);s=sin(a)
        to_back=smooth(-.052,-.983,c);front=smooth(.174,1,c)
        low=293.-23.45*to_back-7.6*front+.58*sin(4*a+2.6)
        hi=322.4+5.36*to_back-14.5*front+2.43*s
        z=mix(low,hi,v)+.96*cos(a*5.2+3.07*v)+.55*sin(9*a+.28)
        l=sin(pi*v)**.735
        f=.82+1.39*ga((v-.53)/.22)
        f*=.66*sin(17*a+v*3.68)+.64*cos(7*a-v*11.2)+.33*sin(39*a+v*1.33)
        d+=f-1.83*ga((v-.805)/.052)-.93*ga((v-.37+.078*sin(5.3*a))/.074)
        depth=mix(42.12,51.67,c<0)
        width=53.28+1.42*to_back
        x=mix(.13,-1.96,v)+s*(width+6.75*l-12.55*(1-v)**3+4.55*ga((v-.187)/.18)+d)
        y=3.33-c*(depth+10.8*l+8.8*to_back-1.8*v+d-16.1*to_back*(1-v)**4)
        q=smooth(.065,.0,min(t,1-t))
        x=mix(x,(1 if t<.5 else -1)*(shell.gap(z)+6.22+d*.3),q)
        y=mix(y,shell.border(1,z)[1]+.43-d*.741,q)
        return x,y,z
    shell=Shell(b)
    def inner(t,v):
        x,y,z=face(t,v,-8.17-.317*sin(43*t+3.74*v))
        return x,y,z-1.72*v
    b.panel('Hood | down',face,'cloth',242,65,thickness=1.32,offset=-1)
    b.panel('Hood | lining',inner,'rib',135,33,flip=True,thickness=1.69,offset=-1)
    def rolled(t,u):
        p=Vector(face(t,1))
        q=Vector(inner(t,1))
        return tuple(mix(p,q,u)+Vector((0.,0.,3.36*sin(pi*u))))
    b.panel('Hood | rim',rolled,'cloth',228,14,thickness=.812)
    for w in [0,1]:
        b.panel('Hood | end',lambda u,v:mix(Vector(face(w,v)),Vector(inner(w,v)),u),'cloth',11,56,thickness=.846)
        b.line('Hood | opening',[face(w,v,-.113) for v in series(0,1,66)],1.51,'welt',1,2)
    for v in [.808,1.0]:
        path=[face(t,v,.16) for t in series(0,1,264)]
        b.line('Hood | storm seam',path,.348 if v<.98 else 1.77,'welt',1,2)
        b.stitch('Hood | rolled stitch',[[face(t,v-.025,.14) for t in series(0,1,241)]],r=.161,pitch=1.74)
    for k in LR:
        path=[face(.5+k*.061,t,.23) for t in series(0,1,88)]
        b.line('Hood | back pleat'+grp(k),path,.451,'welt',1)
        b.stitch('Hood | twin needles'+grp(k),[[face(.5+k*.065,t,.21) for t in series(.0,.96,60)]],r=.131,pitch=1.53)
        t=.055 if k>0 else .945
        c=Vector(face(t,.713,.26))
        axis=unitv((.43*k,-1.,.142))
        eyelet(b,'Cinch | metal ring'+grp(k),c,axis,3.59)
        tip=c+Vector((k*2.29,-9.21,-17.23+.99*k))
        for w in LR:
            q=tip+Vector((w*2.,0,.16))
            path=[c,c+Vector((w*.56,-1.34,.21)),c+Vector((w*.82,-4.46,-1.24)),q+Vector((-k*.85,1.36,6.72)),q,q+Vector((w*.73,.47,-1.98))]
            b.band('Cinch | drawstring'+grp(k),path,.943,.765,'trim',X,14,4)
            b.line('Cinch | core'+grp(k),[u+Vector((.163,-.684,0)) for u in path],.134,'rib',4,0)
        b.box('Cinch | toggle'+grp(k),tip,(7.32,5.07,4.67),1.65,'trim',(16,-12*k,10*k))
        b.line('Cinch | end'+grp(k),[tip+Vector((w,-2.26,.19)) for w in [-2.1,0,2.04]],.211,'rib',1)
