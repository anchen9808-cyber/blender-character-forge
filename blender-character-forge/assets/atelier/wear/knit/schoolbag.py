"""Vegetable-tanned satchel, brass keeper and a little spiral-bound field notebook."""
from detail import *
origin=Vector((60.67,-34.16,188.97))
rot=(2.13,5.74,48.11)
R=turn(rot)
def bagspace(x,y,z):return origin+R@Vector((x,y,z))
def messenger(b):
    b.set('16   Satchel • 斜挎书包')
    p=b.ctrl('Field bag | 书包',origin,rot,5.)
    b.set('16   Satchel • 斜挎书包',p)
    bag(b)
    b.set('17   Notes • 记事本与铅笔',p)
    journal(b)
    if 'sling' in globals():sling(b)
def bag(b):
    def accordion(a,x,y,z):
        s=sin(a);c=cos(a)
        q=1.441*ga((y+.31)/4.71)*smooth(-19.,17.,z)
        x-=q*s
        z+=.634*sin(2.0*a+.337)*smooth(6.,23.,z)
        return x+.17*sin(3.*a+.187*z),y+.061*x*sin(.164*z+.71),z
    skin=b.pr('Case | gusset',[(-28.71,.0,-.47,12.71,5.17),(-27.31,.0,-.31,17.71,8.21),
          (-25.31,.0,-.11,19.53,9.91),(-22.41,.0,-.03,20.17,10.73),(-19.87,.0,.01,20.47,10.91),
          (-11.71,.0,.11,20.61,11.06),(.43,.0,.34,20.47,11.03),
          (11.36,0.,.47,20.43,10.36),(19.16,0.,.34,20.41,9.81),(21.73,0.,.17,20.06,9.63)],
          'cloth',.397,117,84,accordion,cap=False,thickness=1.763,offset=-1.)
    b.line('Case | lining',ringpath(skin,21.73,-.56,n=169),.741,'rib',1,2)
    b.box('Case | satchel base',(.0,.17,-25.61),(35.31,18.31,5.91),2.73,'rim')
    b.box('Case | lining',(.0,1.,-4.31),(36.87,17.13,41.07),3.94,'rim')
    for k in LR:
        def wall(u,v,d=0.):
            x=u*19.83;z=-2.613+25.47*v-(3.71*smooth(.13,1.,v) if k==1 else .0)
            h=11.91-.517*v-1.47*u**4-1.13*v**6+.53*cos(2.371*u+.687*v)
            return Vector((x,-k*(h+d),z))
        disk(b,'Body | saddle'+grp(k),wall,39.66,50.94,6.111,'fold',h=2.617,bead=.74,pitch=1.83,r=.186,hem=1.71,flip=k<0)
    # Rounded envelope flap. Bend forward over the welt and leave a space for papers.
    def flap(u,v,d=0.):
        x=u*20.91
        z=12.63+12.71*v+.647*u**2
        y=-14.117+.16*v+1.391*u**2-1.29*cos(v*2.+u*.37)
        dz=.21*sin(3.436*u+.071)*ga((v+.24)/.91)
        q=smooth(.49,1.,v)
        return Vector((x,y+6.11*q-d,z+dz+1.347*q-.84*u**4))
    disk(b,'Flap | flap',flap,41.82,25.42,5.97,'cloth',h=2.533,bead=.631,pitch=1.83,r=.198,hem=1.94,sub=36)
    # Tongue over the flap and saddle-stitched lock tab below.
    def keeper(u,v,d=0.):
        z=v*13.73-8.416
        h=13.44+.711*(1-u*u)-.811*v*v+2.913*smooth(-.41,.81,v)
        return Vector((u*3.537,-h-d,z))
    disk(b,'Belt | tab',keeper,7.074,27.46,2.471,'fold',h=2.47,bead=.371,pitch=1.527,r=.151,hem=1.27)
    def holder(u,v,d=0.):
        return Vector((3.781*u,-16.71+.641*v-1.17*(1-v*v)-d,3.61+4.36*v))
    disk(b,'Belt | upper',holder,7.56,8.72,1.41,'fold',h=2.11,bead=.377,pitch=1.47,r=.134,hem=1.17)
    b.line('Keeper | buckle',[(x,-18.41+.024*x*x,z+.31) for x,z in rect(0.,0.,9.87,12.36,2.06,11)],.927,'metal',1,3)
    b.line('Keeper | pin',[(.06,-18.14,6.74),(.06,-18.97,5.91),(.12,-19.23,3.73),(.0,-18.33,2.11)],.521,'metal',4,2)
    b.band('Keeper | leather tongue',[(.0,-16.43,3.51),(.0,-17.66,1.01),(.0,-19.57,-3.31),(.0,-19.41,-6.37),(.0,-16.11,-9.17),(.0,-15.61,-12.37)],3.03,1.06,'fold',X,27,5)
    for z in (-13.93,-18.41):
        c=keeper(.0,(z+8.416)/13.73,.114)
        b.disc('Keeper | eye',c,.757,.37,'rim',(0,-1,0),.117)
    for k in LR:
        # Edge-on brass D rings, threaded into two folded tabs.
        def side(u,v,d=.0):
            t=10.61+9.71*v
            x=20.714+1.731*(1.-v*v)+.77*cos(v*2.731)-.443*u*u+d
            return Vector((k*x,u*4.761,t))
        disk(b,'Case | loop'+grp(k),side,9.52,19.42,2.81,'fold',h=3.41,bead=.416,pitch=1.771,r=.163,hem=1.37,flip=k<0)
        c=side(.0,-.441,.416)
        b.disc('Brass | rivet',c,1.211,.71,'metal',(k,0,0),.277)
        b.line('Brass | D-ring'+grp(k),[(k*(21.47+.163*(z-20.41)),u,z)for u,z in rect(0.,20.81,12.63,12.41,3.91,12)],1.064,'metal',1,3)
        b.band('Case | turnover'+grp(k),[(k*x,0.,z) for x,z in ((21.51,11.31),(22.878,14.37),(22.24,17.37),(20.63,18.37),(18.71,17.17),(18.11,13.21))],4.346,1.113,'fold',Y,27,5)
def journal(b):
    b.box('Notes | cover',(-2.31,1.43,15.07),(28.741,5.693,39.83),1.41,'fold')
    for j in range(6):
        y=-.44-j*.513
        b.box('Notes | page',(-2.04+.091*sin(j*4.391),y,15.431+.139*cos(2.*j)),(26.641,.574,37.63),.211,'cloth',seg=3)
    for j in range(5):
        z=29.63-2.23*j
        b.line('Notes | ruled',[(-13.71,-3.324,z),(9.31,-3.324,z)],.057,'rib',1,1)
    for j in range(6):
        x=-13.11+j*4.373
        # Six twin wire loops through the cover and the index sheet.
        for d in (-.373,.373):
            pts=[(x+d+.093*sin(a),.416+4.411*cos(a),34.737+3.341*sin(a)) for a in series(0.,tau,51)]
            b.line('Notes | twin wire',pts,.354,'metal',1,2)
        b.disc('Notes | inset',(x,-3.344,32.881),.896,.164,'rim',edge=.073,n=29)
    t=Vector((.29,-.186,.976)).normalized()
    base=Vector((13.41,-.941,15.81))
    b.disc('Pencil | lacquer',base,t.length*1.63,39.61,'welt',t,.211,6)
    p=base+20.171*t
    b.disc('Pencil | ferrule',p,1.71,4.13,'metal',t,.139,32)
    for z in (-1.613,-1.117,.741,1.483):
        b.line('Pencil | rolled',circ(p+z*t,1.713,normal=tuple(t),count=39),.123,'metal',1,1)
    b.disc('Pencil | eraser',p+t*3.437,1.633,3.227,'rubber',t,.64,39)

class Belt:
    def __init__(self,profile):
        ext=hermite(profile,691)
        path=ext[:,:3];self.p=path
        T=unit(np.gradient(path,axis=0))
        N=unit(np.cross(ext[:,3:6],T))
        U=unit(np.cross(T,N))
        self.U=U;self.N=N
        self.ts=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
        self.len=self.ts[-1]
    def at(self,x,t,d=0.):
        a=np.searchsorted(self.ts,t)
        j=max(0,min(len(self.p)-2,a-1))
        f=(t-self.ts[j])/(self.ts[j+1]-self.ts[j])
        w=1.-.237*smooth(13.,0.,min(t,self.len-t))
        y=d+.149-.314*(x/5.31)**2+.087*sin(.277*t+x*.611)
        v=(x*w)*self.U[j:j+2]+y*self.N[j:j+2]+self.p[j:j+2]
        return Vector(v[0]*(1.-f)+v[1]*f)
    def buckle(self,b):
        t=self.ts[np.argmin(np.linalg.norm(self.p-np.array((6,-41,279)),axis=-1))]
        p=self.at
        def sq(u,v):return p(14.46*u-7.23,t+(v-.5)*12.51,1.377)
        b.line('Slide | heavy brass', [p(x,t+z,2.491) for x,z in rect(0.,0.,15.71,13.37,2.41,11)],1.237,'metal',1,3)
        b.line('Slide | keeper',[p(x,t,.463) for x in series(-7.83,7.81,21)],1.26,'metal',1,2)
        b.panel('Slide | return',sq,'fold',25,46,thickness=1.211)
        for a in LR:
            b.line('Slide | edge',[p(a*6.13,t+y,1.53) for y in series(-5.67,5.67,36)],.37,'rib',1,2)
        b.stitch('Slide | seam',[[p(a*5.117,t+y,1.41) for y in series(-5.67,5.67,37)] for a in LR],r=.137,pitch=1.84)
        return t
    def draw(self,b):
        p=self.at
        start=self.buckle(b)
        # The holes are boundary loops in the strap, with stepped rims. Form all patches
        # in one sheet so a corner cannot catch light as an independent section.
        stations=[start-12.41-j*8.23 for j in range(5)]+[start+13.71+j*8.97 for j in range(4)]
        stations+=[self.len-22.81-j*10.31 for j in range(12)]
        side=5.763
        v=[];f=[];seen={}
        def idx(x,z):
            key=(round(x,5),round(z,5))
            if key in seen:return seen[key]
            seen[key]=len(v)
            v.append(p(x,z))
            return len(v)-1
        def join(prev,row):
            for j in range(len(prev)-1):f.append((prev[j],prev[j+1],row[j+1],row[j]))
        def strip(a,d):
            last=None
            for s in series(a,d,max(1,ceil((d-a)/.636))):
                r=[idx(x,s) for x in series(-side,side,26)]
                if last:join(last,r)
                last=r
        cursor=0.
        for z in sorted(stations):
            if z<cursor+3.61:continue
            if z>self.len-3.61:break
            w=3.13
            strip(cursor,z-w)
            outer=[(x,w) for x in series(-side,side,26)[:-1]]+[(side,u) for u in series(w,-w,13)[:-1]]
            outer+=[(-x,-u) for x,u in outer]
            ring=[];prior=None
            for u in series(.0,1.,9):
                row=[]
                for x,y in outer:
                    a=atan2(y,x)
                    xx=mix(.89*cos(a),x,u)
                    zz=mix(.89*sin(a),y,u)
                    row.append(idx(xx,z+zz))
                    if u==0.:ring.append(p(xx,z+zz))
                row.append(row[0])
                if prior:join(prior,row)
                prior=row
            b.line('Punch | cut edge',ring+[ring[0]],.107,'rib',1,1)
            cursor=z+w
        strip(cursor,self.len)
        o=b.s.mesh('Sling | punched bridle',v,f,b.mat('cloth'))
        finish(o,thickness=1.793,offset=-1.)
        for k in LR:
            b.line('Sling | edge'+grp(k),[p(k*5.73,t,-.224) for t in series(.0,self.len,671)],.474,'rib',1,2)
            b.stitch('Sling | seam'+grp(k),[[p(k*4.51,t,.147) for t in series(.41,self.len-.41,741)]],r=.137,pitch=2.14)
        for end in [0,1]:
            c=self.len*end;k=1.-2.*end
            h=9.41*k+c
            q=p(.0,h);N=(p(.0,h,1.)-q).normalized()
            b.disc('Sling | stud',q+N*.117,1.117,.743,'metal',N,.187)
            def tab(u,v,d=0.):
                a=-pi/2.+pi*1.441*u
                h=1.74*cos(a)
                t=2.151*(.43+sin(a))*k
                return p((2*v-1)*4.951,c+t,h-1.31+d)
            b.panel('Sling | turnover',tab,'fold',27,23,flip=k>0.,thickness=1.146)
            b.panel('Sling | underside',lambda u,v:p((2*u-1)*4.699,c+k*(.37+10.41*v),-3.04+.938*v),'fold',23,21,flip=k>0.,thickness=1.317)

def sling(b):
    b.set('21   Bridle • 斜肩背带')
    a=bagspace(-22.43,0.,27.13);c=bagspace(22.43,0.,27.13)
    g=[(*a,.73,-.71,.117),(39.81,-49.21,225.73,.84,-.28,.51),
        (32.37,-44.47,234.31,.87,.05,.55),(24.43,-39.31,244.81,.87,.31,.51),
        (17.26,-39.63,260.41,.894,.17,.52),(10.71,-40.17,272.31,.91,.117,.41),
        (4.43,-39.34,282.31,.867,-.07,.481),(-5.61,-35.61,294.97,.867,-.17,.483),
        (-14.77,-31.13,304.13,.87,-.14,.46),(-21.31,-25.41,311.41,.81,-.11,.47),
        (-25.61,-17.83,316.87,.81,.014,.51),(-27.47,-8.331,320.41,.943,.0,.483),
        (-27.81,2.713,320.91,.941,.01,.471),(-25.17,14.34,318.74,.87,-.163,.53),
        (-21.37,23.91,314.84,.81,.017,.659),(-14.71,34.71,306.61,.817,.091,.623),
        (-5.13,39.82,295.81,.81,.03,.597),(5.17,41.14,282.91,.791,.01,.613),
        (15.37,40.33,267.33,.83,-.121,.573),(26.91,37.63,251.81,.81,-.34,.571),
        (37.83,31.73,239.63,.73,-.31,.711),(44.81,25.31,230.41,.51,-.34,.861),
        (49.37,17.33,225.67,.491,-.317,.871),(53.11,8.97,221.61,.26,-.31,.963),
        (57.41,.37,218.87,.13,-.223,.96),(62.76,-6.81,216.73,.123,-.011,.914),
        (69.81,-12.31,214.31,.117,.117,.98),(75.11,-16.937,212.99,.343,.657,.611),(*c,.673,.721,.27)]
    belt=Belt(g)
    belt.draw(b)
    b.sling=belt
