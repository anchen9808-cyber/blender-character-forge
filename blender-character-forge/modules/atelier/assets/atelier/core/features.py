"""Face surfaces defined in head space. The centre plane and lid edges are evaluated at each sample,
so that gaze, iris occlusion, nostrils, brow angle and lip profile can be set independently."""
from studioart import *
from face_curves import Eyelids, lift_jaw
def bell(x,z,w,h):
    q=(x/w)**2+(z/h)**2
    return exp(-q) if q<23 else 0.
class Cheeks:
    def __init__(self,b):
        self.b=b;self.tear=[]
        self.opt=b.user
        self.q=self.opt['jaw']
        self.vol=self.opt.get('volume',1.)
        self.nx,self.nz,self.nw,self.nh,self.np=self.opt['nose']
        self.mx,self.mz,self.mw,self.mr,self.ma,self.md=self.opt['lip']
        self.angry=self.opt.get('glower',0.)
        stk=[(0,1.12,-32.65,-30,0),(.32,7.52,-40.87,-26.3,.03),(1,14.59,-46.63,-18.32,.104),
            (2.76,23.44,-52.75,-6.23,.143),(5,29.88,-55.69,5,.178),(8,35.56,-57.87,16.24,.214),
            (12,40.57,-59.19,24.3,.256),(16,44.23,-59.75,31.3,.276),(21,47.9,-60.11,39.6,.287),
            (28,51.16,-60.57,47.1,.26),(36,52.72,-60.8,52.3,.254),(45,53.94,-61.96,57.3,.215),
            (56,54.63,-62.3,60.3,.174),(68,54.5,-61.1,60.8,.133),(80,52.5,-57.6,57.3,.109),
            (90,47.9,-51.1,52.65,.097),(100,39.1,-42,44.2,.062),(109,27.8,-30.7,31.7,.01),
            (114,17.3,-18.27,19.1,0),(116,8.5,-9.4,9.5,0),(116.6,.42,-.4,.5,0)]
        self.stack=Track([(z,w+self.q*ga((z-11)/13.7)*smooth(0,6,z),f,b,e) for z,w,f,b,e in stk])
    def lip(self,x):
        u=max(-1.62,min(1.62,(x-self.mx)/self.mw))
        return self.mz+self.mr*u*u+self.ma*u+self.md*u**3
    def relief(self,x,z):
        if z>78 or z<.1:return 0
        a=abs(x)
        r=self.vol*3.18*bell(a-30,z-21.12,16.62,10.6)+.86*bell(a-17,z-16,15,9.5)
        r-=5.1*bell(a-26,z-36.28,17.3,12.1)+2.105*bell(a-39,z-39,8.36,10.22)
        r-=.286*bell(a-26,z-25.14,16.22,2.61)
        r+=1.11*bell(a-22,z-53-.138*(a-25),19.13,6.4)
        r+=.35*bell(a-8,z-49,3.6,6.)-.199*bell(a-4,z-51,1.78,4.98)
        if self.angry and a<25 and z>36:
            f=a-4.37-.227*(z-44.66)
            r+=self.angry*(.69*bell(f-2.3,z-46.4,2.2,4.51)-.58*bell(f,z-48.2,.736,5.15)-.242*bell(f-4-.166*(z-46),z-50,.65,4.91))
        u=(x-self.nx)/self.nw;v=(z-self.nz)/self.nh
        r+=self.np*2.39*bell(u,v-6.26,5.69,11.47)
        g=(u/5.78)**2+(v/4.67)**2
        r+=self.np*(3.37*exp(-g)+3.76*exp(-1.09*g*g))
        r+=1.75*bell(abs(u)-4.4,v+1.04,2.32,2.18)
        r-=.92*bell(abs(u)-3.22,v+2.51-.221*(abs(u)-3.1),.866,.721)
        r-=.51*bell(u,v+4.13,5.62,1.1)+.48*bell(abs(u)-5.5,v+1.41,.81,1.79)
        r+=.149*bell(abs(u)-1.68,v+6.37,1.47,2.75)-.132*bell(u,v+6.65,1.33,2.7)
        if abs(x-self.mx)<self.mw+10:
            v=z-self.lip(x);f=(x-self.mx)/self.mw
            r+=.88*bell(f,v+1.34,.74,2.13)+.365*bell(f,v-.9,.99,1.63)
            r-=.83*bell(f,v,1.038,.536)+.374*bell(f,v+3.87,.633,1.286)
            r-=(.345-.167*smooth(0,3,self.ma))*bell(x-self.mx-self.mw,v-.28,1.72,.94)+.43*bell(x-self.mx+self.mw,v,1.42,.71)
            if self.mr>0:r+=.19*bell(x-self.mx-self.mw+.6,v-2.41,3.2,1.732)
        return r*smooth(0,9,z)*smooth(78,63,z)
    def skin(self,x,z):
        w,f,b,e=self.stack(z)
        s=min(.999999,abs(x)/w); c=sqrt(1-s*s)
        return .5*(f+b+(f-b)*c*(1+e*s*s))-self.relief(x,z)*smooth(.015,.47,c)
    def pt(self,x,z,h=0):
        return (x,self.skin(x,z)-h,z)
    def carve(self):
        b=self.b;b.set('01   Face  •  脸颊与鼻尖',b.mask)
        zs=[.51*t*t for t in series(0,1,18)[:-1]]+profileheights([(.51,6,32),(6,10,18),(10,20,68),(20,31,74),(31,56,88),(56,87,35),(87,107,24),(107,116,21),(116,116.6,8)])
        aa=profileheights([(-pi*.5,-.167*pi,114),(-.167*pi,.167*pi,269),(.167*pi,pi*.5,114),(pi*.5,pi*1.5,96)])[:-1]
        t=[(sin(a),cos(a)) for a in aa]
        verts=[]
        for z in zs:
            w,front,rear,e=self.stack(z)
            for s,c in t:
                x=w*s
                y=(front+rear+(front-rear)*c*(1+e*s*s))*.5
                if c>0:y-=smooth(.015,.47,c)*self.relief(x,z)
                verts.append((x,y,z))
        fs=ring_faces(len(zs),len(t),False)
        for row in [0,len(zs)-1]:
            k=len(verts);a=row*len(t)
            verts.append((0,sum(self.stack(zs[row])[1:3])/2,zs[row]))
            for j in range(len(t)):
                p,q=a+j,a+(j+1)%len(t)
                fs.append((k,p,q) if row else (k,q,p))
        # Single relative shape key. The flecks ride the same mesh and the eye corners stay anchored.
        for block in self.tear:
            k=len(verts);verts+=block
            fs.extend(tuple(n+k for n in f) for f in grid_faces(107,38,flip=True))
        outer,tri=self.spots();vi=len(verts);fi=len(fs)
        verts.extend(outer)
        fs.extend(tuple(j+vi for j in f) for f in tri)
        ob=b.s.mesh('Face • '+self.b.idname,verts,fs,b.mat('skin'))
        ob.data.materials.append(b.mat('rib'))
        for idx in range(fi,len(fs)):ob.data.polygons[idx].material_index=1
        ob.shape_key_add(name='原脸型',from_mix=False)
        key=ob.shape_key_add(name='下颌柔弧',from_mix=False)
        xyz=np.array(verts,dtype=float)
        from roundjaw import new_curve
        half=53.03+.168*self.q
        speed=.07165+.00408*self.q
        cup=.00068-.000037*self.q
        edge=self.stack(28.)[0]
        last=(-log1p(-(edge/half)**2)/28.-speed-28.*cup)/784.
        xyz=new_curve(xyz,self.stack,(half,speed,cup,last))
        xyz=lift_jaw(xyz,self.opt.get('jaw_lifts'))
        key.data.foreach_set('co',np.asarray(xyz,dtype='f').ravel())
        key.value=float(self.opt.get('jaw_blend',1.))
        key.slider_min=0.;key.slider_max=1.
        ob.active_shape_key_index=1
        ob['脸型说明']='1 为连续的下颌弧度，0 为最初的草图截面。'
    def mouth(self):
        b=self.b
        rows=[]
        for u in series(-1,1,91):
            x=self.mx+self.mw*u;z=self.lip(x);a=.031+self.opt.get('lip_width',.338)*(1-u*u)**.617
            rows.append((*self.pt(x,z,.212),a,a*.811))
        b.tube('Lip crease',rows,'rim',Z,12,1)
        for k in LR:
            path=[]
            for t in series(-1,1,29):
                x=self.nx+k*(3.22+1.02*t)*self.nw;z=self.nz+(-2.51+.194*t-.42*t*t)*self.nh
                a=.048+.437*(1-t*t)**.65
                path.append((*self.pt(x,z,.19),a,a*.85))
            b.tube("Nostril"+grp(k),path,'rim',Z,12,1)
    def spots(self):
        # Minute relief only, no baked cheek colour.
        b=self.b;rg=random.Random(b.d["seed"]);dots=[]
        for k in LR:
            for j in range(self.opt.get('dots',140)):
                x=k*rg.uniform(4.54,43.6)
                z=21.47+.082*abs(x)-1.58*sin(abs(x)*.05)+rg.gauss(0,2.15)
                if z>25 or z<16.4 or abs(x)<7 or abs(x)>self.stack(z)[0]-2:continue
                rad=rg.uniform(.068,.191)+(j%6==1)*.094
                if any(hypot(x-ox,z-oz)<rad+rr+.26 for ox,oz,rr in dots):continue
                dots.append((x,z,rad))
            for j in range(min(21,self.opt.get('dots',140)//3)):
                x=k*rg.uniform(1.8,9.5);z=rg.uniform(27.5,33.5)
                if ((x-1)/5)**2+((z-25)/5)**2>1:dots.append((x,z,rg.uniform(.071,.142)))
        verts=[];faces=[]
        for x,z,r in dots:
            j=len(verts)
            verts.append(self.pt(x,z,.049))
            for a in series(0,tau,8)[:-1]:
                verts.append(self.pt(x+r*cos(a),z+.88*r*sin(a),.032))
            for n in range(8):faces.append((j,j+n+1,j+(n+1)%8+1))
        return verts,faces
    def brow(self,k):
        b=self.b
        b.set('03   Brows • 眉峰',b.mask)
        arcs=self.opt['eyebrow']
        path=interpolate(arcs[k],11);rings=[]
        def at(x,z,w,t):
            a=z+w*cos(t);e=min(.94,.92*w)
            return self.pt(x,a,.228*e+e*.71*sin(t))
        for x,z,w in path:rings.append([at(x,z,w,t) for t in series(0,tau,18)[:-1]])
        uvcloud(b,'Tilted brow'+grp(k),[rings], 'brow')
        strands=[];rg=random.Random(k+12)
        for j in range(42):
            l=rg.randint(0,len(path)-10);h=rg.randint(7,17);v=rg.uniform(.51,2.57);d=rg.uniform(-.68,.39)
            strands.append([(*at(x,z+.037,w,ut),sin(pi*t)**.6+.04) for t,(x,z,w) in zip(series(0,1,h-1),path[l:l+h]) for ut in [v+d*t]])
        b.lines('Brow filaments'+grp(k),strands,.076,'hair',1,0)
class Glance:
    def __init__(self,sc,k):
        self.sc=sc;self.b=sc.b;self.k=k
        self.cx,self.w,self.ix,self.iz,self.ir,self.top,self.tilt,self.hi,self.lo=sc.opt['gaze'][k]
        self.profile=Eyelids(sc.opt['gaze'][k],k,sc.opt.get("eye_knots",{}).get(str(k),{}))
    def edges(self,x):
        return self.profile.at(max(-1,min(1,(x-self.cx)/self.w)))
    def xy(self,u):return self.cx+self.w*u
    def lens(self,x,z):
        h,l=self.edges(x);t=sat((h-z)/(h-l));q=(x-self.cx)/self.w
        return self.sc.skin(x,z)-.118-(max(0,1-q*q)**.721)*(3.85-.96*t+1.44*sin(pi*t))
    def sclera(self,u,v):
        x=self.xy(-.99998*cos(pi*u));hi,lo=self.edges(x)
        z=mix(lo,hi,v)
        return x,self.lens(x,z),z
    def iris(self):
        b=self.b;tag=grp(self.k)
        def lens(x,z,d=0):
            r=hypot(x-self.ix,z-self.iz)/self.ir
            return self.lens(x,z)-.113-.535*(1-r*r)-.08*ga((r-.9)*14)+.15*ga(r/.46)-d
        def coords(x,rad):
            h,l=self.edges(x);u=sqrt(max(0.,rad*rad-(x-self.ix)**2))
            return min(h-.01,self.iz+u),max(l+.025,self.iz-u)
        ratio=self.sc.opt.get('pupil_ratio',.732)
        if not 0.<ratio<1.:raise ValueError('Choose a pupil_ratio between zero and one')
        for scale,m,layer in [(1,'iris',0),(ratio,'pupil',.092)]:
            r=scale*self.ir
            angles=[]
            for k in LR:
                a,d=0,r
                for _ in range(29):
                    x=self.ix+k*(a+d)/2;h,l=coords(x,r)
                    if h-l>1.e-4 and abs(x-self.cx)<self.w-.001:a=(a+d)/2
                    else:d=(a+d)/2
                angles.append(k*asin(.999998*a/r))
            def shell(u,v):
                x=self.ix+r*sin(mix(*angles,u));h,l=coords(x,r)
                z=mix(l,h,v)
                return x,lens(x,z,layer),z
            b.panel(m.title()+tag,shell,m,113,48)
            lines=[];segment=[]
            for t in series(-pi,pi,211):
                x=self.ix+r*.985*sin(t);z=self.iz-r*.985*cos(t)
                h,l=self.edges(x)
                if h-.08>z>l+.07:
                    segment.append((x,lens(x,z,layer+.027),z))
                elif segment:
                    if len(segment)>1:lines.append(segment)
                    segment=[]
            b.lines("Limbal line"+tag,lines,.114 if m=='iris' else .062,'pupil',1)
        # A shared light stays on the same side as the character looks left or right.
        for dx,dz,size in self.sc.opt.get('glints',[(-.31,.166,.071),(-.458,.093,.027)]):
            if not 0.<size<1.:raise ValueError('Glint size is a positive fraction of iris radius')
            x=self.ix+self.ir*dx
            r=self.ir*size
            if abs(x-self.cx)+r+.22>=self.w:continue
            z=min(self.iz+self.ir*dz,self.edges(x)[0]-self.sc.opt.get('lid_width',.734)-.17-r)
            if z<self.edges(x)[1]+r or hypot(x-self.ix,z-self.iz)>self.ir-r:continue
            b.ball('Pin glint'+tag,(x,lens(x,z,.19),z),(r,r*.42,r*.77),'shine',n=18)
    def shape(self):
        b=self.b;k=self.k
        b.set('02   Glance • 半垂眼',b.mask)
        b.panel("Sclera"+grp(k),self.sclera,'white',108,44)
        self.iris()
        for upper in [True,False]:
            def tissue(a,t):
                u=-.999981*cos(pi*a);x=self.xy(u);z=self.edges(x)[0 if upper else 1]
                c=sqrt(max(0,1-u*u))
                gap=self.sc.skin(x,z)-self.lens(x,z)
                x+=u*(.026+t*(1.95 if upper else 1.47))
                z+=(1 if upper else -1)*(.04+t*(1.24+(10.38 if upper else 8.42)*c))
                if upper:lift=(gap+.62)*(1-t)**2.44+.742*ga((t-.15)/.133)*c-.286*ga((t-.407)/.072)*c+.322*ga((t-.54)/.157)*c
                else:lift=(gap+.15)*(1-t)**2.86+.235*ga((t-.13)/.093)*c-.126*ga((t-.24)/.076)*c+.204*ga((t-.38)/.193)*c
                lift*=smooth(.91,.49,t)*(.22+.78*smooth(0,.072,1-abs(u)))
                lift+=.034-.095*smooth(.63,1,t)-.05*(abs(u)**13)
                return self.sc.pt(x,z,lift)
            if upper:b.panel('Lid'+grp(k),tissue,'skin',106,37)
            else:self.sc.tear.append([tissue(i/106,j/37) for j in range(38) for i in range(107)])
            path=[]
            for t in series(0,1,99):
                x,y,z=self.sclera(t,int(upper));z+=.103 if upper else -.05
                fac=.026+sin(t*pi)**.61
                v=t if k>0 else 1.-t
                flick=self.sc.opt.get('outer_liner',.0)*ga((v-.84)/.147)
                z0=(.14+self.sc.opt.get('lid_width',.734)*fac+.106*smooth(.32,1,v)+flick) if upper else (.045+.117*fac)
                path.append((x,y-(.42 if upper else .14)*fac,z,z0,z0*1.11))
            b.tube(('Upper arc' if upper else 'Waterline')+grp(k),path,'rim' if upper else 'brow',Z,14,1)
        rg=random.Random(720+k);paths=[]
        count=int(self.sc.opt.get('lash_count',42))
        lift=self.sc.opt.get('lash_lift',0.)
        if not 0<=count<=256 or not 0.<=lift<=3.:
            raise ValueError('Check lash_count (0 to 256) and lash_lift (0 to 3)')
        for j in range(count):
            v=(j+rg.uniform(.15,.85))/count
            x,y,z=self.sclera(v if k>0 else 1-v,1)
            q=smooth(.47,.87,v);rad=rg.uniform(.69,1.34)
            if lift:
                h=lift*(.31+q*2.72)*rg.uniform(.54,1.34)
                d=.38+q*1.57+.42*h
                z+=.121+.441*max(0,sin(v*pi))**.61
                paths.append([(x,y-.362,z,rad),(x+k*d*.25,y-1.22,z+.21*h,rad*.97),
                              (x+k*d*.66,y-1.76,z+.32+.48*h,rad*.61),
                              (x+k*d,y-2.12,z+.137+.88*q+h,.027)])
                continue
            paths.append([(x,y-.27,z,rad),(x+k*.24,y-.89,z+.06,rad*.98),(x+k*(.26+q*.71),y-1.46,z+.19+.35*q,rad*.47),(x+k*(.41+1.58*q),y-1.92,z+.16+q*.83,.072)])
        b.lines('Outer lashes'+grp(k),paths,.124,'rim',3,0)

def auricle(b,s):
    cfg=b.user.get('ear',(53.,-2.,28.,12.42,14.23,38.))
    x,y,z,rw,rh,yaw=cfg
    C=Vector((s*x,y,z));R=turn((7.,12.*s,s*yaw))
    U=R.col[0];N=-R.col[1];V=R.col[2]
    def depth(x,z):
        f=6.77*sqrt(max(0,1-x*x-z*z))
        q=hypot(x,z)
        d=f+3.46*ga((q-.79)/.144)*smooth(-1.18,.28,z)
        d-=4.2*bell(x+.04,z+.08,.431,.493)
        d+=1.87*bell(x+.41,z+.158,.21,.264)+.93*bell(x-.11,z+.64,.47,.34)
        d+=1.44*ga((hypot(x+.072,(z+.068)*.883)-.442)/.087)*smooth(-.447,.125,z+.34*x)
        d-=1.96*bell(x+.18,z+.184,.195,.176)
        return d
    def coord(x,z,d):
        return C+U*(s*rw*(x*(1.+.096*z)+.07*z))+V*(rh*z)+N*d
    rings=[]
    for t in series(.006,pi-.012,85):
        ring=[]
        for a in series(0,-s*tau,112)[:-1]:
            q=sin(t);x=q*cos(a);z=q*sin(a)
            d=depth(x,z) if t<=pi/2 else 7.16*cos(t)
            ring.append(tuple(coord(x,z,d)))
        rings.append(ring)
    uvcloud(b,'Ear | shell'+grp(s),[rings],'skin')
    line=[]
    for x,z,r in [(-.436,.47,.07),(-.427,.295,.55),(-.31,.166,.75),(-.118,.098,.67),(.067,.089,.28),(.204,.141,.05)]:
        line.append((*coord(x,z,depth(x,z)-.112),r))
    b.line('Ear | inner fold'+grp(s),line,1.51,'skin',7,2)
def face(b):
    b.set('00   Controls',b.head)
    b.mask=b.ctrl('Features | proportion',(0,0,0),size=6)
    b.mask.scale=b.user.get('scale',(1,1,1))
    cake=Cheeks(b);b.face=cake
    b.set('01   Face  •  脸颊与鼻尖',b.mask)
    cake.mouth()
    for k in LR:
        cake.brow(k);Glance(cake,k).shape()
    cake.carve()
    b.set('04   Ears  •  耳廓',b.mask)
    for s in LR:auricle(b,s)
    b.set('01   Face  •  脸颊与鼻尖')
    z=b.chin
    x=b.user.get('neck_x',0)
    d=b.user.get('neck',1.)
    b.pr('Neck',[(z-54,0,1,21,22),(z-36,0,.79,16*d,17*d),(z-22,.33*x,.7,12.44*d,13*d),
        (z-5,.72*x,0,11.6*d,12.62*d),(z+12,x,.13,15.3*d,16.7*d),(z+24,x,1.,23,22)],'skin',1,56,42)
