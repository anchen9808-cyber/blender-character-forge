"""Canvas shoes. Graduated lasts and instep heights, individual eyelets,
woven flat lacing, raised foxing with a diamond lattice at the toe."""
from detail import *
class Court:
    def __init__(self,b,k,pivot=(0.,36.4,-1.5),yaw=(4.,11.),sz=(1.,1.,1.),type='deck'):
        self.b=b;self.k=k;self.type=type
        b.set('18   Sole • 包边和鞋底')
        x,w,y=pivot
        self.pivot=b.ctrl('Shoe'+grp(k),(x+w*k,y,0),(0,0,k*yaw[int(k>0)]),6.)
        self.pivot.scale=sz
        b.set('18   Sole • 包边和鞋底',self.pivot)
        self.angle=np.linspace(0,tau,1601)
        q=np.array([self.outline(v) for v in self.angle])
        self.travel=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
        self.length=self.travel[-1];self.travel/=self.length
        # y, smooth half-width, highest point
        self.limit=Track([(-54.51,.32,11.3),(-54.08,4.41,15.86),(-52.5,10.26,18.83),(-49.,15.17,21.94),
                (-43.,19.84,24.48),(-35.,22.47,26.04),(-31.,23.13,26.74),(-24.,24.41,30.92),(-15.,25.06,36.68),
                (-5.,24.48,42.88),(6.,23.99,47.99),(14.6,23.85,49.8),(26.,22.8,48.),(36.,20.53,42.06),
                (44.,17.84,31.18),(49.,14.37,24.03),(52.,11.19,20.06),(54.,5.68,16.11),(54.64,.08,11.87)])
        self.foundation()
        b.set('19   Canvas • 帆布与鞋带',self.pivot)
        self.build()
        self.lace()
    def outline(self,a):
        x,y=27.33*spow(sin(a),.806),-56.11*spow(cos(a),.716)
        x*=1.-.054*ga((y-8.)/16.)-.071*smooth(17,47,y)
        return x+self.shift(y),y
    def shift(self,y):
        return self.k*(2.15*ga((y-9.)/16.41)-1.43*ga((y+45.)/17.))
    def sole(self,t,h,d=0):
        a=np.interp(t%1.,self.travel,self.angle)
        x,y=self.outline(a)
        z=h+(1.68*smooth(-32,-56,y)**1.52+.34*smooth(38,56,y)+.576*ga((y-8.)/11.3))*(1.-.024*h)
        return x+d*sin(a),y-d*cos(a),z
    def foundation(self):
        b=self.b
        for name,m,arr in [('Sole | gum','rubber',[(.33,-.98),(.49,-.45),(1.48,-.134),(2.28,-.05),(3.41,-.16),(4.22,-.48)]),
                    ('Foxing | pale','rib',[(2.57,-.88),(2.83,.0),(3.41,.174),(9.78,.188),(10.64,.24),(11.36,.47),(12.43,.34),(12.97,-.15),(13.11,-2.14)]),
                    ('Foxing | stripe','welt',[(9.49,.0),(9.67,.39),(10.31,.356),(10.46,.021)])]:
            uvcloud(b,name,[[[self.sole(t,z,d) for t in series(0,1,183)[:-1]] for z,d in arr]],m)
        for z,h in [(4.11,.08),(11.86,.44),(12.87,-.27)]:
            b.line('Foxing | bead',[self.sole(t,z,h) for t in series(0,1,187)],.204,'rib',1)
        # Shallow chevrons. The rubber tread is separate from the side wall.
        pads=[]
        for ix,y in enumerate(series(-47.,47.,18)):
            for s in LR:
                rings=[];size=9.84-2.84*ga((y+47.)/7.44)-2.67*ga((y-46.)/7.31)
                for z,d in [(0.,.536),(.263,.11),(1.06,0),(2.9,.3)]:
                    row=[]
                    for a in series(0,tau,24)[:-1]:
                        x=(size-d)*spow(cos(a),.369)
                        v=y+spow(sin(a),.36)*(2.11-d)+s*.245*x
                        row.append((s*(size+.44)+x+self.shift(v),v,z+1.54*smooth(-32,-56,v)**1.63+.31*smooth(40,55,v)))
                    rings.append(row)
                pads.append(rings)
        uvcloud(b,'Sole | tread',pads,'rubber')
        def toe(u,z,d):
            return self.sole(u/self.length,z,d)
        b.panel('Bumper | toe',lambda u,v:toe(82.*u-41.,mix(2.94,12.58,v),.87+.19*sin(pi*v)),'rib',99,15,thickness=.91)
        for z in (3.16,12.41):
            b.line('Bumper | lip',[toe(u,z,.826) for u in series(-41,41,93)],.39,'rib',1)
        cells=[]
        for k in LR:
            for j in range(-19,20):
                cells.append([toe(2.00*j+k*3.61*t,7.69+t*3.78,1.12) for t in series(-1,1,12)])
        b.lines('Bumper | diamonds',cells,.147,'trim',1,1)
        b.panel('Foxing | heel tab',lambda u,v:self.sole(.5+(u-.5)*.044,3.1+9.97*v,.667),'rib',17,11,thickness=1.04)
        for h in LR:b.line('Foxing | heel join',[self.sole(.5+h*.021,3.22+8.93*t,.667) for t in series(0,1,13)],.198,'rib',1)
    def eval(self,a,y):
        w,h=self.limit(y)
        h+=.237*sin(3.*a+.3167*y)*ga((y+1.)/23.)+.228*ga((y+12.)/13.)*sin(.315*y-2.183*a)
        if self.type=='hi':h+=10.46*smooth(-27,8,y)*smooth(50,34,y)
        if self.type=='retro':h+=2.13*smooth(-33,-11,y)
        return Vector((self.shift(y)+spow(sin(a),.916)*w,y,9.71+(h-9.71)*spow(cos(a),.811)))
    def normal(self,a,y):
        p=self.eval(a,y)
        return (self.eval(a+.0004,y)-p).cross(self.eval(a,y+.011)-p).normalized()
    def on(self,a,y,d=0):
        return self.eval(a,y)+self.normal(a,y)*d if d else self.eval(a,y)
    def build(self):
        b=self.b;k=self.k
        b.panel('Upper | canvas',lambda u,v:self.eval(pi*(u-.5),54.499*sin((v-.5)*3.134)),'cloth',77,119,thickness=2.62)
        # The toe is rubber on the deck shoes and a stitched panel on the retro pair.
        def tip(u,v,d=.0):
            a=mix(-pi/2.,pi/2.,u)
            y1=-34.69-2.95*abs(sin(a))**2
            y=mix(-54.49,y1,v)
            return self.on(a,y,.872+d+.26*sin(pi*v))
        b.panel('Toe | shell',tip,'rib',81,48,thickness=1.23)
        b.line('Toe | lip',[tip(u,1.,-.04) for u in series(0,1,91)],.461,'rib',1,2)
        if self.type=='retro':
            b.stitch('Toe | needle',[[tip(u,v,.144) for u in series(.012,.988,81)] for v in (.838,.925)],r=.183,pitch=1.776)
        for s in LR:
            def quarter(u,v,d=0.):
                a=s*mix(.334,1.567,u)
                y=mix(-33.1+13.18*(u**1.32)-1.46*ga((u-.157)/.211),46.+7.8*u,v)
                return self.on(a,y,.818+.385*sin(pi*v)*sin(pi*u)+d)
            b.panel('Quarter | cloth'+grp(s),quarter,'cloth',46,71,flip=s<0,thickness=1.23)
            b.line('Quarter | piping'+grp(s),[quarter(u,0.) for u in series(1,0,52)]+[quarter(0.,v) for v in series(.02,1,53)],.428,'welt',1,2)
            paths=[]
            for j in (.017,.035):
                paths.append([quarter(t,j,.092) for t in series(1.,j,46)]+[quarter(j,t,.123) for t in series(j+.015,.949,68)])
                paths.append([quarter(.467,v,.116) for v in series(.043,.802,52)])
            b.stitch('Quarter | needle',paths,r=.149,pitch=1.42)
            if s==-k:
                for t in (.364,.473):
                    c=quarter(.704,t,.32);N=axis_of(quarter,.704,t,s<0)
                    b.disc('Vent | hollow',c,1.124,.374,'welt',N,.121,32)
                    b.line('Vent | steel',circ(c+N*.126,1.31,normal=tuple(N),count=24),.37,'metal',1,1)
        b.panel('Heel | overlay',lambda u,v:self.on(mix(-1.569,1.569,u),mix(35.16+5.78*cos(u*pi),54.594,v),1.13),'fold',52,39,thickness=1.77)
        for h in (.16,1.53):
            b.stitch('Heel | thread',[[self.on(mix(-1.52,1.52,u),35.26+5.78*cos(u*pi)+h,1.284) for u in series(0,1,71)]],r=.187,pitch=1.31)
        b.panel('Heel | centre',lambda u,v:(mix(-5.19,5.19,u),55.19-.48*(u-.5)**2-.13*v-3.81*(v**6),12.86+11.21*v),'fold',19,24,thickness=1.59,flip=True)
        for k in LR:
            b.stitch('Heel | needle', [[(k*4.31,55.29-.13*v-3.81*v**6,12.86+11.21*v) for v in series(.02,.83,18)]],r=.158,pitch=1.727)
        b.line('Heel | binding',[self.on(1.47-2.94*u,49.8,1.487) for u in series(0,1,55)],.74,'welt',1,2)
    def lace(self):
        b=self.b
        b.panel('Tongue | twill',lambda u,v:self.on(mix(-.469,.469,u),mix(-33.79,19.31,v),.45+.37*sin(pi*u)),'fold',43,57,thickness=1.42)
        def eye(s,i):return s*(.554+.008*i),-29.13+i*7.43
        for s in LR:
            for j in range(6):
                a,y=eye(s,j)
                c=self.on(a,y,1.33);n=self.normal(a,y)
                b.disc('Grommet | metal',c,2.436,.69,'metal',n,.23,28)
                b.line('Grommet | rim',circ(c+n*.29,2.087,normal=tuple(n),count=27),.366,'metal',1,2)
                b.disc('Grommet | well',c+n*.343,1.363,.212,'rim',n,.087,26)
        def across(s,i,level):
            a,y=eye(-s,max(0,i-1));f,h=eye(s,i);seq=[]
            for t in series(0,1,33):
                arch=sin(pi*t)
                x=mix(a,f,t)
                q=mix(y,h,t)+.381*sin(pi*t*2.21+s*.382)-.29*arch
                d=1.573+arch**.721*(1.354+level*1.669)
                v=self.on(x,q,d)
                seq.append((*v,.716+1.12*arch**.27,.716))
            b.tube('Lace | flat twill',seq,'trim',(0,1,.46),14,1)
        across(1,0,0)
        for j in range(1,6):
            for s in LR:across(s,j,(s+1)*.5)
