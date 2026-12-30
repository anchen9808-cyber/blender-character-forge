"""Cuffed short jeans and moulded wellingtons. One shallow instep on each boot."""
from detail import *
def boot(b,k):
    b.set('18   Wellies • 雨靴底')
    pivot=b.ctrl('Wellington'+grp(k),(-2.32+k*30.91,-4.79,0),(0,0,k*4.016),6.8)
    b.set('18   Wellies • 雨靴底',pivot)
    def contour(a):
        x=24.61*spow(sin(a),.821);y=-43.72*spow(cos(a),.729)
        x*=1.-.163*ga((y-8.16)/15.37)-.073*smooth(5.2,34.7,y)
        x+=k*(2.14*ga((y-5.26)/15.5)-1.*ga((y+34.)/13.26))
        return x,y
    a=np.linspace(0,tau,1081)
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array([contour(t) for t in a]),axis=0),axis=1))]
    d/=d[-1]
    def sole(t,z,h=0):
        x,y=contour(np.interp(t%1.,d,a))
        rise=1.38*smooth(-26.,-42.,y)+.61*smooth(37.,43.7,y)+1.23*ga((y-6.55)/10.46)
        return (x*(1+h/24.61),y*(1+h/43.72),z+rise*.82)
    def layer(name,edges,m):
        A=[[sole(t,z,h) for t in series(0,1,132)[:-1]] for z,h in edges]
        uvcloud(b,name,[A],m)
    layer('Bottom | welt',[(2.11,-.28),(2.34,-.07),(2.65,0),(3.61,.0),(8.47,-.023),(9.66,-.31),(10.,-.69),(10.21,-1.21)],'rubber')
    layer('Bottom | foxing',[(9.77,-1.76),(10.03,-.67),(10.22,-.56),(10.85,-.83),(11.42,-1.26),(11.91,-1.73)],'welt')
    b.line('Bottom | pinstripe',[sole(t,9.41,-.096) for t in series(0,1,194)],.14,'trim',1)
    lugs=[]
    for j in range(22):
        mid=(j+.67)/22
        x,y,z=sole(mid,0)
        if .9<y<10.4:continue
        height=8.21+1.63*cos(j*2.17)
        row=[]
        for z,tuck,shrink in [(0.,.41,.82),(.27,.096,.9),(.64,0,.98),(1.9,-.04,1.),(2.51,.063,1.),(3.32,.214,.91)]:
            p=[]
            for u,v in [(-.99,.044),(-.927,0),(-.513,0),(0,0),(.513,0),(.927,0),(.998,.044),(1,.5),(.962,.973),(.76,1),(0,1),(-.837,1),(-1,.94),(-1,.5)]:
                x0,y0,z0=sole(mid+.0188*u*shrink+.0036*sin(j*.936)*v,z,-(tuck+height*v))
                p.append((x0,y0,max(z,z0-.154)))
            row.append(p)
        lugs.append(row)
    uvcloud(b,'Bottom | bite',lugs,'rubber')
    for j in range(6):
        y=-29+j*11.
        # Central chevrons meet the floor, without holes visible between blocks.
        for h in LR:
            b.box('Bottom | herringbone',(6.73*h,y,1.73),(13.86,7.86,3.46),.61,'rubber',(0,0,h*19.21),3)
    b.set('19   Wellies • 漆红雨靴',pivot)
    def shaft(a,x,y,z):
        amt=.592*sin(2*a+.081*z)*ga((z-37)/8.1)+.267*cos(a*4-.11*z)*ga((z-48)/11.44)
        return x+amt*sin(a),y-amt*cos(a),z+.211*cos(2*a-.32)*ga((z-29)/8.)
    P=b.pr('Wellington | vamp',[
        (9.81,-.13,.1,21.23,40.56,40.77),(11.41,-.19,.16,22.37,41.88,41.86),
        (14.81,-.13,.31,22.41,41.63,41.38),(18.,-.41,.81,22.13,41.63,40.5),
        (22.,-.37,2.16,21.21,40.46,39.14),(25.,-.51,4.53,20.31,39.29,36.3),
        (27.31,-.37,7.81,19.56,38.42,32.47),(28.49,-.3,9.63,19.18,36.12,29.9),
        (29.57,-.25,11.68,18.78,31.42,27.15),(31.84,-.12,12.49,18.33,26.39,25.91),
        (34.21,-.14,12.39,18.07,23.43,25.41),(39.93,-.05,12.71,17.89,21.26,24.83),
        (48.92,-.03,13.,18.74,21.42,25.31),(59.47,0.,13.33,19.95,21.82,25.87),
        (67.,0.,13.33,21.34,22.12,26.34),(73.,0.,13.33,21.4,22.71,26.51),
        (77.,0.,13.45,20.82,22.37,26.)],'cloth',.864,162,105,warp=shaft)
    def at(a,z,h=0.):
        x,y,z=P.at(a,z)
        return (x+h*sin(a),y-h*cos(a),z)
    for h in LR:
        def edge(t):
            return h*(1.491-.314*ga((t-12.)/15.63)+.031*sin(.056*t))
        b.line('Wellington | mould seam',[at(edge(t),t,.021) for t in series(11.53,73.,98)],.241,'welt',1)
        b.line('Wellington | seam edge',[at(edge(t)+.026*h,t,.042) for t in series(11.53,73.,98)],.139,'rib',1)
    def counter(u,v,r=0):
        a=pi+(u-.5)*2.643
        z=mix(11.34,21.63+4.61*cos((u-.5)*pi*1.5),v)
        return at(a,z,.31+r)
    b.panel('Heel | mould',counter,'fold',62,18,thickness=.75)
    b.line('Heel | join',[counter(u,1.) for u in series(.0,1.,76)],.356,'welt',1)
    b.panel('Wellington | band',lambda u,v:at(tau*u,mix(68.,76.,v),.37+.264*sin(pi*v)),'fold',93,15,wrap=True,thickness=1.27)
    b.line('Wellington | rim',[at(a,76.3) for a in series(0,tau,112)],.91,'welt',1,2)
def trouser(b,k):
    b.set('20   Jeans • 宽腿牛仔')
    def at(a,z,amt=0):
        c,y,w,d=shape(z)
        f=sin(a);t=cos(a)
        u=z-88.64+4.4*sin(2.*a-.41*k)
        v=z-106.31+8.1*cos(a-.947*k)
        bulge=(1.75*ga(u/4.7)-1.48*ga((u+5.)/4.07)-1.7*ga((v-7)/5.1)+1.9*ga(v/7.4))
        bulge+=.754*cos(5*a+.071*z)+.754*sin(6*a-.026*z)+.492*cos(8*a-.1*z)
        bulge*=smooth(69,84,z)*smooth(142,129,z)
        bulge+=.77*sin(4*a-.061*z)*ga((z-136.)/18.)
        dz=1.141*cos(2*a+z*.021)+.41*k*f
        x=c+(w+bulge+amt)*spow(f,.852)
        x=.071+log1p(exp((x-.114)*1.1))/1.1
        return (-2.07+k*x,y-(d+bulge+amt)*spow(t,.912),z+dz)
    shape=Track([(65.,32.51,6.46,27.12,34.02),(72.,32.9,5.81,28.4,36.09),
           (80.,33.2,3.47,30.28,37.08),(93.,33.79,1.37,33.67,39.56),(103.,33.32,1.18,33.21,40.36),
           (111.,32.47,2.15,31.64,39.19),(123.,31.82,3.67,30.63,37.78),(135.,30.72,4.3,30.88,37.63),
           (147.,27.33,4.11,27.64,35.43),(161.,26.14,3.71,26.7,32.82)])
    layers=[[at(a*k,z) for a in series(0,tau,128)[:-1]] for z in series(65,161,82)]
    uvcloud(b,'Jeans | leg'+grp(k),[layers],'cloth')
    def side(z):return pi*.59-.14*cos(z*.153)+.071*sin(.056*z+.371)
    for q in [0.,pi]:
        path=[at(side(z)+q,z,.16) for z in series(67.,150.,76)]
        b.line('Jeans | rolled seam'+grp(k),path,.521,'welt',1)
        b.stitch('Jeans | stitching'+grp(k),[[at(side(z)+q+w*.044,z,.131) for z in series(68.,150.,76)] for w in LR],r=.187,pitch=1.83)
    b.set('21   Rolled cuff • 翻折裤脚')
    def roll(u,v,d=0):
        a=tau*u
        h=sin(pi*v)**.368
        width=29.7+3.368*h+.371*sin(a*4.-2.41*v)+.41*cos(a*7.41+.67)
        depth=37.54+4.27*h+.573*sin(a*3+v*1.64)
        x=34.27+(width+d)*spow(sin(a),.818)
        z=62.36+17.61*v-.76*sin(a+.31)+1.29*sin(2*a-.85*k)+.21*cos(a*6.41+v)
        return (k*x-1.91,5.04-(depth+d)*spow(cos(a),.868),z)
    b.panel('Turnup | denim reverse'+grp(k),roll,'fold',142,44,wrap=True,thickness=3.46,flip=k<0)
    for j in (0.,1.):
        b.line('Turnup | selvedge'+grp(k),[roll(t,j) for t in series(0,1,161)],.514,'welt',1,2)
    def tab(u,v,d=0):
        return roll(.235+.0147*u+.004*v,v,.62+.34*(1.-u*u)+d)
    b.panel('Turnup | seam allowance'+grp(k),lambda u,v:tab(2*u-1,v),'rib',18,43,flip=k<0,thickness=1.37)
    for side in LR:
        b.line('Turnup | edge'+grp(k),[tab(side,t) for t in series(0,1,44)],.392,'welt',1)
        b.stitch('Turnup | needle'+grp(k),[[tab(.615*side,t,.213) for t in series(0,1,44)]],r=.211,pitch=1.77)
def jeans(b,stage):
    if stage not in ('boot','shoe'):
        b.set('20   Jeans • 宽腿牛仔')
        b.pr('Jeans | seat',[(106.,-1.98,3.11,3.16,6.16),(114.,-2.1,2.73,16.14,18.71),(124.,-2.11,1.93,38.1,27.6),(144.,-.93,1.01,47.68,35.11),(158.,-.91,1.,43.54,30.12)],'cloth',.857,74,44)
    for k in LR:
        boot(b,k)
        if stage not in ('boot','shoe'):trouser(b,k)
