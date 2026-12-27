"""Shearling jacket. A single open, lined garment from waist to collar, ribbed inner sweater
and shaped sleeves. Dimensions refer to the neutral stance, not the snowball gesture."""
from studioart import *
from pile import nap,unit,wav
from tresses import weave,hermite
def normal_field(P,wrap=False):
    U=np.roll(P,-1,axis=1)-np.roll(P,1,axis=1) if wrap else np.gradient(P,axis=1)
    N=np.cross(U,np.gradient(P,axis=0))
    return unit(N)
def sherpa(b,title,P,seed,wrap,amount=1.,density=1120):
    P=np.asarray(P);z,n=P.shape[:2]
    N=normal_field(P,wrap)
    cushion=nap(b,title,P.reshape(-1,3),N.reshape(-1,3),2.66,seed,.517*amount,density,'cloth',True).reshape(P.shape)
    # Reduce the pile near the bound openings. The low-frequency folds stay intact.
    c=np.minimum(np.arange(n),np.arange(n)[::-1])[None,:]
    r=np.minimum(np.arange(z),np.arange(z)[::-1])[:,None]
    near=np.minimum(1.,.245*(r if wrap else np.minimum(r,c)))
    v=P+(cushion-P)*(.22+.78*near[:,:,None])
    faces=grid_faces(n,z,wrap=wrap)
    if wrap:
        faces.extend((tuple(reversed(range(n))),tuple(range((z-1)*n,z*n))))
        return b.s.mesh(title,v.reshape(-1,3).tolist(),faces,b.mat('cloth'))
    # A separate smooth lining avoids self-intersections from solidifying the high-frequency pile.
    ob=b.s.mesh(title,v.reshape(-1,3).tolist(),faces,b.mat('cloth'))
    L=P[::4,::4,:]-N[::4,::4,:]*2.19
    if len(L)>0:
        # Join outer rim to slightly inset return. The inner shell uses fewer rows except at its boundary.
        Q=P-N*2.36
        idx=np.arange(z*n).reshape(z,n)
        order=np.concatenate([idx[0,:-1],idx[:-1,-1],idx[-1,:0:-1],idx[:0:-1,0]])
        a=Q.reshape(-1,3)[order];h=v.reshape(-1,3)[order]
        ln=np.stack([a,h])
        b.s.mesh(title+' | seam facing',ln.reshape(-1,3).tolist(),grid_faces(len(order),2,wrap=True),b.mat('fold'))
        rows=np.r_[0,1,np.arange(3,z-3,3),z-2,z-1]
        cols=np.r_[0,1,np.arange(3,n-3,3),n-2,n-1]
        lt=Q[rows,:][:,cols]
        b.s.mesh(title+' | inner shell',lt.reshape(-1,3).tolist(),grid_faces(len(cols),len(rows),flip=True),b.mat('rib'))
    return ob
class Fleece:
    def __init__(self,b):
        self.b=b
        # Side profile reference: the front projects beyond the sleeve by a little over a palm.
        self.body=Profile([
           (194,1.,1.,49.2,43.4,44.1),(196,1,1,52.4,45.5,45.7),
           (201,1,1,54.27,47.3,48.1),(209,1.3,.84,53.7,47.7,49.02),
           (223,1.8,.57,49.6,46.08,47.71),(242,2.45,.3,44.8,43.9,44.2),
           (258,2.87,.65,41.34,40.61,42.3),(271,3.05,1.72,41.68,39.2,39.42),
           (284,3.29,1.65,43.94,37.94,36.6),(295,3.61,.4,43.09,34.7,33.84),
           (302,3.5,0,37.6,32.23,31.25),(310,3.11,-.7,28.95,28.88,27.98),
           (314,2.42,-.28,26.37,27.6,27.47),(319,1.9,.25,27.1,27.46,27.7),
           (323,1.5,.47,26.4,26.63,26.94),(325,1.43,.67,25.56,25.77,25.91)],exponent=.893)
        self.slit=Track([(194,11.2),(194.5,8.1),(195.8,6.31),(198,4.76),(201.8,3.62),(210,3.52),
                         (260,3.53),(293.0,3.48),(297.8,3.87),(304,5.29),(311,8.63),(317,14.06),(321,19.15),(324,21.77),(325,22.44)])
    def edge(self,z):
        return asin(min(.999,(self.slit(z)[0]/self.body.track(z)[2])**(1/self.body.exp)))
    def panel(self,t,z):
        q=self.edge(z)
        return self.xyz(mix(q,tau-q,t),z)
    def xyz(self,a,z):
        x,y,_=self.body.at(a,z)
        k=sin(a);c=cos(a)
        z1=z-.42+1.67*ga((z-192)/25.)*max(c,0)**5+1.07*sin(a*2.22+.42)*ga((z-195)/22)
        z1+=smooth(288,323,z)*(-4.16*c+.43*k-1.03)
        cap=smooth(314,303,z)*smooth(194,202,z)
        dist=ga((z-221)/21)*(.54*cos(9*a+.362*sin(z*.13))+.35*sin(15*a+z*.07))
        dist+=ga((z-258)/22)*(.58*sin(8*a+z*.054)-1.39*ga((abs(ang(a))-1.16+.006*(z-257))/.133))
        dist+=ga((z-215-3*k)/14)*(-.74*cos(7*a+z*.15)+.49*sin(18*a-.053*z))
        dist+=ga((z-201)/9)*(.93*cos(19*a-.117*z)+.42*sin(31*a+.138*z))
        dist+=1.85*ga((z-237+8*k)/8)*ga((c+.86)/.395)-1.25*ga((z-246+7*k)/5.3)*ga((c+.86)/.34)
        dist+=ga((z-275+3.1*k)/17)*(.89*cos(4*a+z*.24)+.49*sin(11*a+.161*z))
        dist*=cap*smooth(.04,.39,abs(ang(a)))
        # A soft trough under the zip tape.
        dist-=.887*ga((abs(ang(a))-self.edge(z))/.09)
        return (x+k*dist,y-c*dist,z1)
    def atx(self,x,z,m=0):
        x0,y0,w,front,back=self.body.track(z)
        t=asin(spow(min(.997,max(-.997,(x-x0)/w)),1/self.body.exp))
        for _ in range(2):
            dx=x-self.xyz(t,z)[0]
            t+=dx/max(8.,w*cos(t))
        a,b,c=self.xyz(t,z)
        return (a,b-m,c)
    def front(self,x,z):
        return self.atx(x,z)[1]
    def centreline(self,z):
        return self.body.track(z)[0]
    def create(self):
        b=self.b;b.set('12   Shearling coat • 立领绒衣')
        P=[[self.panel(u,z) for u in series(0.,1.,452)] for z in series(194,325,238)]
        sherpa(b,'Sherpa | tailored shell',P,1915,False,1.03,5310)
        # The binding runs around the real cut in the shell, past both stops, and round the entire hem.
        top=series(0,1,92)
        seam=[]
        outline=[];stitches=[]
        for t in series(1,0,185):
            x,y,z=self.panel(t,194)
            a=mix(self.edge(194),tau-self.edge(194),t)
            outline.append((x-.89*sin(a),y+.89*cos(a),z-.69))
            stitches.append((x-.39*sin(a),y+.39*cos(a),z-2.46))
        for side in LR:
            edge=[]
            running=[]
            for z0 in profileheights([(194,196,12),(196,212,14),(212,296,44),(296,320,30),(320,325,14)]):
                x,y,z=self.panel(0 if side>0 else 1,z0)
                edge.append((x-.294*side,y-.27,z))
                running.append((x-.294*side,y-2.023,z))
            if side==1:
                outline=outline[:-1]+edge;stitches=stitches[:-1]+running
            else:back=edge[::-1];bs=running[::-1]
        for t in top[1:-1]:
            x,y,z=self.panel(t,325)
            a=mix(self.edge(325),tau-self.edge(325),t)
            outline.append((x-.77*sin(a),y+.77*cos(a),z+.18))
            stitches.append((x-.77*sin(a),y+.77*cos(a),z+1.93))
        outline[0]=back[-1]
        b.ball('Binding | join',back[-1],1.94,'welt',n=23)
        b.line('Binding | hem to collar',outline+back,1.934,'welt',2,2)
        b.stitch('Binding | top stitch',[stitches+bs],r=.148,pitch=1.746)
        for s in LR:
            arm=[]
            for z in series(196,282,76):
                x,y,z=self.xyz(s*(1.56+.048*sin(z*.054)),z)
                arm.append((x+s*.397,y,z))
            b.line('Side seam'+grp(s),arm,.422,'rib',1)
        self.pockets()
        self.fly()
    def pockets(self):
        b=self.b;b.set('13   Pockets • 胸袋与侧袋')
        for s in LR:
            def welt(t,u):
                t=t+.041*(1-sqrt(max(0,1-u*u)))*(1-2*t)**7
                z=213.6+t*27.96+.82*u
                x=self.centreline(z)+s*(43.74-11.66*t+u*1.84)
                return self.atx(x,z,1.37+.437*sin(pi*t)+.246*(1-u*u))
            b.panel('Welt | slant opening'+grp(s),lambda u,v:welt(v,u*2-1),'welt',12,38,flip=s<0,thickness=2.38,offset=-1,bevel=.287,segments=3)
            paths=[]
            for i in LR:
                path=[welt(t,i) for t in series(0,1,56)]
                b.line('Welt | padded lip'+grp(s),path,.465,'rib',1)
                paths.append([welt(t,i*.663) for t in series(.03,.97,42)])
            for v in (0,1):
                b.line('Welt | rolled ends'+grp(s),[welt(v,i) for i in series(-1,1,22)],.456,'rib',1)
            b.stitch('Welt | edge stitch'+grp(s),paths,r=.147,pitch=1.52)
        # The flap is lower at the outer edge because the pocket wraps around the chest.
        def pocket(x,z):
            return x,z-.167*(x-26.8)
        def surface(x,z):return self.front(x,z)-2.185-.711*ga((x-25)/10.2)*ga((z-268)/11)
        border=[pocket(*p) for p in rect(26.48,270.29,24.64,32.84,3.32,9)]
        slab(b,'Patch pocket | canvas',border,surface,'rib',0,3.86,.38)
        b.line('Patch pocket | edge',[(x,surface(x,z)-.121,z) for x,z in border],.55,'welt',2)
        p1=[pocket(*p) for p in rect(26.48,270.29,21.62,29.67,2.19,8)]
        b.stitch('Patch pocket | running stitch',[[(x,surface(x,z)-.138,z) for x,z in p1]],r=.134,pitch=1.56)
        flap=[pocket(*p) for p in rect(26.57,281.93,25.81,11.41,2.33,9)]
        def cover(x,z):return surface(x,z)-1.71-.059*(288-z)
        slab(b,'Patch pocket | flap',flap,cover,'welt',0,1.82,.21)
        b.line('Flap | piping',[(x,cover(x,z),z) for x,z in flap],.412,'rib',2)
        edge=[pocket(*p) for p in rect(26.57,281.93,23.56,9.18,1.67,8)]
        b.stitch('Flap | hem',[[(x,cover(x,z)-.101,z) for x,z in edge]],r=.144,pitch=1.42)
        x,z=pocket(29.44,281.39)
        n=Vector((.48,-1,.11)).normalized()
        b.snap('Press stud',Vector((x,cover(x,z),z))+n*.59,2.32,n)
    def fly(self):
        b=self.b;b.set('14   Zipper • 拉链与拉片')
        def at(z,sgn=0,reach=0):
            q=self.edge(z)
            x,y,c=self.xyz(q*sgn,z)
            if sgn:
                x-=sgn*reach
            return Vector((x,y-.34,c))
        def key(z):
            return Vector((self.centreline(z),at(z,1).y-.135,at(z,1).z))
        b.panel('Zipper | inner tape',lambda u,v:(*tuple(key(199.4+v*96)+Vector(((u-.5)*9.6,1.44,0))),),'fold',12,74,thickness=1.1)
        b.line('Zipper | meeting line',[key(z)+Vector((0,.28,0)) for z in series(199.4,296,83)],.673,'welt',1)
        teeth=[]
        for s in LR:
            path=[]
            for z in series(199.5,316.25,111):
                p=at(z,s,2.31)
                path.append(p+Vector((0,.64,0)))
            b.line('Tape | cord'+grp(s),path,.675,'welt',1)
            for idx in range(100):
                z=201+idx*1.164+.277*s
                if z>315.9:break
                p=at(z,s,2.12)
                d=(at(z+.29,s,2.12)-at(z-.29,s,2.12)).normalized()
                a=Vector((1,0,0));a=(a-d*d.dot(a)).normalized()
                n=a.cross(d).normalized()
                block=[]
                for along,r in [(-1.48,.11),(-1.27,.276),(-.61,.391),(-.09,.311),(.21,.351),(.4,.204)]:
                    block.append([tuple(p+s*a*along+n*(.289+r*cos(f))+s*d*r*sin(f)) for f in series(0,tau,10)[:-1]])
                teeth.append(block)
        uvcloud(b,'Zipper | interlocking teeth',teeth,'metal')
        x,y,z=key(296.4)
        b.box('Slider | casing',(x,y-1.29,z),(5.24,3.02,6.47),.964,'metal',(-14,0,0))
        b.box('Slider | bridge',(x,y-3.06,z-.05),(2.58,1.39,4.4),.627,'trim',(-9,0,0))
        # Closed loop, open centre and stitched taper to the leather tab.
        p=[(x+u,y-3.23+.232*v,z+v) for u,v in rect(.023,-3.94,5.18,8.14,1.15,8)]
        b.line('Slider | swivel loop',p,.821,'metal',2,2)
        q=key(267)
        def tab(u,z0):
            return x+.113*(z-z0)/3+u*(2.69+.056*(289-z0)),y-5.32-(z-z0)*.223,z0
        b.panel('Pull | leather tab',lambda u,v:tab(u*2-1,267.67+20.66*v),'trim',10,20,thickness=1.75,bevel=.585)
        pts=[tab(u,k) for u,k in [(-.76,287),(-.73,284),(-.76,270),(-.64,269.14),(.65,269.14),(.76,270),(.72,284),(.71,287)]]
        b.stitch('Pull | saddle stitches',[[tuple(Vector(v)+Vector((0,-.057,0))) for v in pts]],r=.166,pitch=1.211)
        b.line('Pull | turnback',[tab(t,288.06) for t in (-1,0,1)],.933,'rib',2)
        x,y,z=key(200.14)
        b.box('Bottom stop',(x,y-.15,z),(2.43,1.36,2.86),.34,'metal')

def coat(b,stage='all'):
    shell=Fleece(b)
    shell.create()
    sweater(b)
    for k in LR:
        sleeve(b,k);mitten(b,k)

def sweater(b):
    b.set('15   Knit collar • 罗纹领')
    b.pr('Inner pullover',[(246,1,0,31,27),(285,1,0,34,33),(295,1,-.5,30.6,32),(302,.7,-1.,27.,29.2),(308,.3,-2,21.5,23),(314,0,-2,15,15)],'rib',.926,80,28)
    def knit(a,x,y,z):
        r=(.487*sin(a*37+.5*sin(3*a+z*.26))+.091*sin(a*74))*(.44+.56*ga((z-311)/8))
        return (x+sin(a)*r,y-cos(a)*r,z+.72*sin(3*a+.66)+.72*sin(a+.38)-.69*cos(a))
    p=b.pr('Turtleneck | rib',[(296,1,-2,20.,20),(302,1,-3,20.,20),(308,.73,-3,18.,19.5),(315,.37,-2.41,18.91,19.82),(317.3,.17,-1.93,18.37,19.01),(318.3,.11,-1.4,17.4,17.86),(318.9,0,-1.,14.,14.3),(319,0,-1,11,11.6)],'trim',.967,304,36,warp=knit)
    threads=[]
    for i in range(37):
        a=(i+.22)*tau/37
        for s in LR:
            row=[]
            for z in series(297,318.61,28):
                t=a+s*.024+.011*sin(z*.26+3*a)
                x,y,u=p.at(t,z)
                row.append((x+.173*sin(t),y-.173*cos(t),u))
            threads.append(row)
    b.lines('Turtleneck | yarn',threads,.164,'cloth',1,0)
    # Soft inner down to waistband behind the front opening.
    b.pr('Layer under hem',[(192.42,0,1,42,32),(195,0,2,43,36),(212,.45,1,46,40),(235,1,2,36,35),(252,1.,1.,32.4,31.7)],'fold',.903,64,32)
def sleeve(b,k):
    b.set('16   Sleeves • 袖子与袖口')
    def arc(q,t):
        a=q+(.093 if k<0 else -.109)
        f=sin(a)*k;g=cos(a)
        return f,g
    def warp(a,x,y,z):
        f,g=arc(a,z);u=f;v=g
        bend=ga((z-229.)/25)
        drift=.83+.16*cos(3*a+k)
        # At each compressed turn in the sleeve there is a valley, a ridge, and a broader hanging fold.
        d=0.
        for high,width,depth,slant,back,swing in [
            (220.34,2.95,2.39,-4.18,3.92,.55),(233.2+k*1.4,3.4,2.74,4.43,3.28,.62),
            (245.6-k*1.18,3.2,1.97,4.32,-4.92,.73),(256.6,4.33,1.47,-4.12,-5.13,.41),
            (265.5,5.64,.87,7.21,4.56,.89)]:
            h=high+slant*u+back*v+1.53*sin(a*2.+high*.195+k)
            w=(z-h)/width
            d+=depth*(-ga(w)+.65*ga((w-1.44)/1.613)+.443*ga((w+1.34)/1.916))*(.72+.368*sin(a+high*.561+k*.534))
        d+=ga((z-240)/40)*(.38*sin(a*4+z*.154)+.5*cos(a*5-z*.085+k))
        d+=ga((z-215)/8)*(.53*sin(a*11.+z*.096)+.544*sin(a*8-z*.143))
        z+=smooth(256,214,z)*(2.41*f-1.15*g)+.93*sin(3*a+1.034*k)*bend
        return x+sin(a)*d,y-cos(a)*d,z
    # Curved arm posture; the shoulders are set in under the raised collar.
    rows=[(206.18,66,-4,12.65,13.17),(207.15,66.3,-4.25,15.86,17.48),
          (211,66.58,-4.8,18.66,21.47),(216.,66.52,-4.95,19.07,21.93),
          (223,65.,-4.2,18.46,21.2),(232,62.6,-3.7,18.33,19.98),
          (241.,59.45,-2.,17.94,20.66),(252.,54.66,-.71,17.2,20.09),
          (262,50.2,0.,16.83,20.71),(275,45.56,.56,16.21,21.29),
          (285.,40.76,1.,16.54,22.92),(294.1,36.4,1.71,15.36,20.82),
          (300.,32.13,1.38,14.62,17.7),(304.,29.7,1.54,11.26,14.67),(308.,24.8,1.53,8.,10.),(310.,21,1.5,4.,6.)]
    arm=Profile([(z,k*x+.52+k*.33*sin(z*.113),y+k*.91,w,d) for z,x,y,w,d in rows],exponent=.93,warp=warp)
    P=[[arm.at(a,z) for a in series(0,tau,192)[:-1]] for z in series(206.18,310,176)]
    sherpa(b,'Sleeve | gathered'+grp(k),P,1177+k,True,1.,2180)
    def rib(a,x,y,z):
        f=.52*sin(31*a+.09*sin(z*1.22+a))+.141*sin(62*a+.12)
        return x+sin(a)*f,y-cos(a)*f,z+2.01*k*sin(a)-1.18*cos(a)
    cuff=b.pr('Cuff | rib'+grp(k),[(196.8,67.56*k,-6.35,12.98,14.32),(197.7,67.7*k,-6.2,14.25,16.04),(200.3,67.87*k,-5.9,14.39,16.14),(205,67.42*k,-5.1,14.13,15.88),(210,66.76*k,-4.3,14.23,16.2),(212,66.76*k,-4.25,14.39,15.3)],'rib',.947,217,28,warp=rib)
    b.line('Cuff | turnback'+grp(k),ringpath(cuff,197.71,.164,n=128),.551,'welt',1)
    strands=[]
    for i in range(31):
        a=(i+.224)*tau/31
        for d in LR:
            strands.append([cuff.at(a+.021*d+.0057*sin(z*1.36),z) for z in series(197.98,211,25)])
    b.lines('Cuff | yarn'+grp(k),strands,.183,'cloth',1,0)
def mitten(b,k):
    b.set('17   Mittens • 连指手套')
    def pos(x,y,z):
        return k*x+.865,y+k*1.38,z+.37*k
    def roundness(a,x,y,z):
        r=.29*sin(a*6+.079*z)+.17*cos(3*a+.17*z)
        return x+r*sin(a),y-r*cos(a),z+(1.31*k*sin(a)-1.82*cos(a))*smooth(176,201,z)
    rows=[(153.64,66.15,-11.23,.61,.72),(154.34,66.2,-11.3,4.78,5.28),(155.51,66.32,-11.16,7.01,8.41),(158.9,66.74,-11.1,10.,12.85),
          (164.57,68.1,-10.81,11.77,15.69),(171.48,69.48,-10.45,13.,17.55),
          (179.,70.33,-10.,13.32,17.31),(186.,70.28,-9.41,12.98,16.47),
          (193.,69.12,-7.69,12.81,15.34),(198.,67.73,-6.37,11.66,14.44),(203,67.11,-5.33,11.1,13.66)]
    # A folded, opposable thumb in front of the palm, turned in toward the trouser leg.
    thumb=[(167.56,60.68,-22.26,.72,.94),(168.12,60.72,-22.12,2.55,2.83),
           (169.68,60.89,-21.86,4.1,4.16),(173.28,61.07,-21.77,5.57,5.15),
           (178.7,60.44,-20.63,6.34,5.88),(185.1,60.37,-18.26,6.46,6.33),
           (190.4,61.84,-15.87,5.73,6.9),(195.3,65.3,-11.66,3.35,4.54),(197.34,66.9,-9.92,.66,1.)]
    for i,st in enumerate([rows,thumb]):
        warp=roundness if not i else None
        def shape(a,x,y,z):
            h=sin(a);c=cos(a)
            h0=(39 if not i else 18)*a
            zr=z*3.12
            bias=.117*sin(2*h0+1.466*sin(zr))+.105*cos(h0+1.97*cos(zr))
            x+=h*bias;y-=c*bias
            return warp(a,x,y,z) if warp else (x,y,z)
        p=b.pr(('Palm' if not i else 'Thumb')+grp(k),[(z+.37*k,k*x+.865,y+k*1.38,w,d) for z,x,y,w,d in st],'cloth',.948,193 if not i else 119,103 if not i else 71,warp=shape)
        # Loop columns get closer as they turn around the tips.
        m=39 if not i else 18;paths=[]
        for j in range(m):
            a=tau*j/m
            for sign in LR:
                points=[]
                for z in series(p.low+.73,p.high-.31,144 if not i else 78):
                    v=z*3.12
                    u=a+sign*(.253+.14*sin(v))*tau/m
                    x,y,f=p.at(u,z)
                    h=.126+.091*cos(v+.69*sign)
                    points.append((x+sin(u)*h,y-cos(u)*h,f,.942+.26*sin(v+.3)))
                paths.append(points)
        b.lines(('Palm' if not i else 'Thumb')+' | stitches'+grp(k),paths,.137,'rib',1,0)
        if not i:
            lines=[]
            for a in [k*1.56,-k*1.79]:
                lines.append([p.at(a+.041*sin(z*.172),z) for z in series(p.low+.17,199,66)])
            b.lines('Mitten | joined sides'+grp(k),lines,.455,'welt',1)
        # Irregular crystals caught in the raised loops of the mitten.
        gen=random.Random(1453+i*19+k)
        snow=[]
        for _ in range(91 if i==0 else 29):
            a=gen.uniform(-2.42,2.52)
            z=gen.uniform(p.low+2,p.high-4.5)
            pt=Vector(p.at(a,z))+Vector((sin(a),-cos(a),0))*.17
            r=gen.uniform(.109,.317)*(1.35 if gen.random()<.095 else .89)
            snow.append([[tuple(pt+Vector((cos(e)*cos(d),cos(e)*sin(d),sin(e)))*r*gen.uniform(.815,1.2)) for d in series(0,tau,5)[:-1]] for e in (-1.252,-.33,.46,1.332)])
        uvcloud(b,'Sleet'+grp(k),snow,'trim')
