from detail import *
from textile import scuff,washout,coords,unit
def wood(x,z,d=0):
    # Pressed deck. Shallow scoop along both rails, rising nose and tail.
    s=abs(z-121.5)
    h=.0062*max(0.,s-76.)**2+1.94*(x/31.)**2
    return Vector((x,h-d,z))
def panel(t,v,d=0.,inset=0.):
    w=31.-inset
    a=(pi-.00014)*(v-.5)
    z=121.5+(121.5-inset)*sin(a)
    x=(2.*t-1.)*sqrt(max(.0001,w*w-max(0.,abs(z-121.5)-90.5)**2))
    return wood(x,z,d)
def board(b):
    b.set('41   Maple • 七层压板')
    def edge(h,s):return [wood(x,z,h) for x,z in rect(0.,121.5,62.-2*s,243.-2*s,30.987-s,93)]
    # Radius carried over both lips of the 7-layer maple rail
    for j in range(7):
        d=-2.31+j*.66
        low=.46 if j==0 else .0
        high=.46 if j==6 else .0
        key='skin' if j in (0,6) else ('fold' if j in (1,3,5) else 'welt')
        lo=edge(d-.027,low);hi=edge(d+.662,high)
        mid=edge(d+.333,0.)
        def at(u,v):
            t=u*(len(lo)-1)
            i=min(len(lo)-2,int(t));f=t-i
            q=lo if v<.5 else hi
            m=f*mid[i+1]+(1-f)*mid[i]
            p=f*q[i+1]+(1-f)*q[i]
            return mix(m,p,(2*abs(v-.5))**(1.4 if j in (0,6) else 1.))
        b.panel('Laminate %02d'%(j+1),at,key,len(mid)-1,4,flip=False,thickness=.341)
    b.panel('Deck | maple',lambda u,v:panel(u,v,2.318,.367),'cloth',105,291,thickness=2.18)
    b.panel('Deck | back',lambda u,v:panel(u,v,-2.318,.367),'skin',83,173,flip=True,thickness=2.33)
    b.panel('Grip | tape',lambda u,v:panel(u,v,-2.681,.813),'rubber',101,201,thickness=.546,flip=True)
    for k in LR:
        for x in LR:
            for t in (0,1):
                z=121.5+(62.21+13.58*t)*k
                p=wood(x*6.52,z,-2.743)
                b.disc('Bolt | drive',p,1.108,.416,'metal',Y,.124,24)
                for a in (0,pi/2):
                    v=Vector((cos(a),0.,sin(a)))
                    b.line('Bolt | recess',[p+s*.675*v+Vector((0,.207,0)) for s in LR],.117,'welt',1)
    # A chipped purple lightning bolt and long wood fibres follow the bent surface.
    b.set('42   Flash • 闪电印记')
    corners=[(-3.67,147.82),(13.76,147.82),(-1.46,126.77),(12.13,128.91),(-15.27,94.89),(-4.51,117.98),(-14.87,116.13)]
    pts=[(x*1.21,z*1.189-22.7) for x,z in corners]
    from mathutils.geometry import tessellate_polygon
    arr=[Vector((x,z,.0)) for x,z in pts]
    faces=tessellate_polygon([arr])
    verts=[];fs=[];count=21
    for tri in faces:
        a,c,d=[arr[i] if isinstance(i,int) else i for i in tri]
        # Barycentric grid, point spacing small enough for deck concavity
        if (c-a).cross(d-a).z<0:c,d=d,c
        lookup={}
        for i in range(count+1):
            for j in range(count+1-i):
                x,z,_=a+(c-a)*(i/count)+(d-a)*(j/count)
                lookup[i,j]=len(verts)
                verts.append(wood(x,z,2.391))
        for i in range(count):
            for j in range(count-i):
                fs.append((lookup[i,j],lookup[i+1,j],lookup[i,j+1]))
                if i+j<count-1:fs.append((lookup[i+1,j],lookup[i+1,j+1],lookup[i,j+1]))
    b.s.mesh('Lightning | lacquer',verts,fs,b.mat('rib'))
    rng=random.Random(7522);U=rng.uniform
    paths=[[],[],[],[]]
    for j in range(2981):
        x=U(-30.,30.)
        e=90.5+sqrt(max(0.,30.31**2-x*x))
        z=U(121.5-e,121.5+e)
        w=U(.16,1.)**3
        length=U(.47,5.6)
        m=rng.randrange(4)
        # Angular scratches gather at the two kicks
        if j<630:
            length=U(.4,10.2)
            z=121.5+rng.choice(LR)*(e-U(1.4,16.3))
            sl=U(-.77,.83);w*=1.54
        elif j<2581:
            length=U(.8,10.56);sl=U(-.075,.073);w*=.694
        else:
            x=U(-21.,21.);z=U(85.,160.);sl=U(-.78,1.23)
        path=[]
        for t in series(-.5,.5,6):
            a=x+sl*length*t+.216*sin(.078*z+1.78*t)
            h=z+length*t
            if a*a+max(0.,abs(h-121.5)-90.5)**2>=30.47**2:continue
            d=2.331 if j<2581 else 2.415
            path.append((*wood(a,h,d),w*(1.-abs(t)*1.78)))
        if len(path)>1:paths[m].append(path)
    for j,m in enumerate(('fold','trim','skin','welt')):
        b.lines('Mark | abrasion',paths[j],.142,m,1,0)
def trucks(b):
    for k in LR:
        z=121.5+69.*k
        b.set('43   Trucks • 铝合金桥')
        b.box('Base | bushing',(0,-2.67,z),(17.53,1.03,18.92),.54,'rubber')
        b.box('Base | plate',(0,-3.81,z),(17.11,2.17,18.63),.951,'metal')
        b.box('Base | block',(0,-5.1,z), (9.36,3.09,16.37),1.13,'metal')
        for s in LR:
            for t in LR:
                p=Vector((s*6.52,-5.07,z+t*6.79))
                b.disc('Stud | washer',p,1.566,.635,'trim',(0,-1,0),.213,36)
                b.disc('Stud | nut',p+Vector((0,-.727,0)),1.377,1.33,'metal',(0,-1,0),.191,6)
                b.disc('Stud | pin',p+Vector((0,-1.53,0)),.639,.48,'welt',(0,-1,0),.073,22)
        normal=Vector((0,-.927,-k*.375)).normalized()
        org=Vector((0,-6.,z-3.61*k))
        for name,t,r,h,m in [('Washer',1.21,4.18,1.33,'metal'),('Rubber',3.42,3.97,3.39,'rib'),('Gimbal',5.87,4.71,2.41,'metal'),('Cushion',8.39,3.64,2.97,'rib'),('Washer',10.02,3.93,.741,'metal'),('Kingpin',11.47,2.35,2.33,'trim'),('Stud',12.66,1.138,1.1,'welt')]:
            b.disc('Link | '+name,org+t*normal,r,h,m,normal,.369,6 if name=='Kingpin' else 36)
        # A tapered cast yoke around a continuous axle
        guide=[(-26.31,-15.21,z+1.39*k,1.29,1.29),(-17.88,-15.21,z+1.39*k,1.82,1.75),
            (-16.11,-15.21,z+1.39*k,2.48,2.35),(-9.76,-15.21,z+1.39*k,2.71,2.49),
            (-5.31,-15.06,z+.83*k,3.71,3.193),(0,-14.72,z+.36*k,4.44,3.84)]
        g=guide+[(-x,y,z0,r,w) for x,y,z0,r,w in guide[-2::-1]]
        b.tube('Hanger | beam',g,'metal',Z,36,7)
        b.tube('Hanger | pivot',[(0,-5.74,z+5.14*k,2.23,2.23),(0,-9.,z+5.32*k,2.93,2.94),(0,-14.72,z+1.08*k,4.83,3.11)],'metal',X,32,8)
        b.tube('Hanger | ring',[(0,-14.7,z+.81*k,4.91,2.59),(0,-14.31,z-2.26*k,4.87,1.86),(0,-11.51,z-6.41*k,3.46,1.37)],'metal',X,32,8)
        for s in LR:
            b.set('44   Wheels • 梅紫轮与轴承')
            c=Vector((s*23.24,-15.21,z+1.39*k))
            axis=Vector((s,0.,0.))
            def circle(x,r):
                return [tuple(c+x*axis+Vector((0,r*cos(a),s*r*sin(a)))) for a in series(0,tau,79)[:-1]]
            rings=[]
            for x,r in [(-4.14,3.21),(-4.62,3.67),(-4.73,5.71),(-4.53,7.52),(-4.15,8.27),
                        (-3.7,8.83),(-2.73,9.14),(-1.79,9.29),(1.71,9.29),(2.96,9.17),(3.77,8.93),(4.33,8.37),(4.61,7.57),(4.73,6.64),(4.72,5.17),(4.58,4.52),(3.98,3.97),(3.26,3.47)]:
                rings.append(circle(x,r))
            uvcloud(b,'Wheel | plum',[rings],'cloth')
            for x in (-4.64,4.68):
                for r in (5.41,6.91):b.line('Wheel | concentric',circ(c+x*axis,r,normal=tuple(axis),count=74),.101,'rib',1)
            for x,r,h,m in [(-5.14,3.12,1.04,'metal'),(3.69,3.71,.893,'metal'),(4.14,2.78,.57,'rubber'),(4.41,2.22,.343,'trim'),(5.36,2.006,1.68,'metal'),(6.18,1.29,.678,'welt')]:
                b.disc('Bearing | roller',c+x*axis,r,h,m,axis,.194,6 if x==5.36 else 37)
def paint(p,o,slot,i,n,m,j):
    if i not in (41,42,43,44):return False
    i-=40
    if i==1 and n.startswith('Bolt'):
        if m=='metal':return ('04   螺丝  ·  头','9a958a','steel')
        return ('04   螺丝  ·  螺口','352927','leather')
    if i==1 and 'Grip' in n:
        return scuff(p.mat('02   砂纸','242128','suede',role='fabric',sheen=.051),.611,'6c665f',4.117)
    if i==1 and 'Deck | maple' in n:
        x,y,z=coords(o).T
        r=np.hypot(x,np.maximum(0.,abs(z-121.5)-90.5))
        grain=np.sin(2.4*x+1.451*np.sin(z*.046+x*.176)+np.cos(z*.032+x*.941))
        weather=(.23+.622*unit((r-21.)/10.))*(.64+.276*grain+.09*np.cos(.5*x+z*.341))
        weather+=.211*unit((abs(z-121.5)-95.)/23.)
        return scuff(washout(p,o,'01   枫木  ·  板底','ebc08a','9a6947',weather,'leather',rough=.64),.81,'76553e',1.88)
    if i in (1,2):
        if m=='rib':return scuff(p.mat('03   闪电  ·  旧漆','764361','gum',role='fabric',rough=.597),.843,'d8ae80',2.71)
        return ('01   木纹  ·  '+m,{'trim':'efd1ab','welt':'845034','skin':'d6a266','fold':'b98455'}[m],'leather')
    if m in ('metal','trim','welt'):
        return ('05   轮架  ·  '+m,{'metal':'b8ae9d','trim':'7e776e','welt':'504842'}[m],'steel',dict(rough=.39))
    if m=='rubber':return ('05   避震  ·  黑胶','382c28','gum')
    if i==3:return ('05   避震  ·  紫红','6d3545','gum')
    if m=='rib':return ('06   轮胎  ·  侧纹','874d59','gum')
    return scuff(p.mat('06   轮胎  ·  梅子紫','743f53','gum',role='fabric',rough=.59),.49,'c38d71',2.07)

def attach(b):
    cfg=b.d['board']
    b.set('00   Controls')
    anchor=b.ctrl('Deck | position',cfg['at'],cfg['tilt'],size=12)
    anchor.scale=[cfg['scale']]*3
    before=set(b.s.asset.all_objects)
    board(b)
    trucks(b)
    for part in b.s.asset.all_objects:
        if part not in before and part.parent==b.s.root:part.parent=anchor
