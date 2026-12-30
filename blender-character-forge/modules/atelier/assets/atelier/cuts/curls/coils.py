"""Ringlets drawn on an ellipsoid, with a varying spiral, opening, axis and tip.
Lengths are independent of the global character scale. A cap or strap can indent the curls."""
from fibres import *
def capframe(c,r,a,h,bump=0):
    x,y,z=c;w,d,l=r
    V=Vector((sin(a)*sin(h),-cos(a)*sin(h),cos(h)))
    P=Vector((x+w*V[0],y+d*V[1],z+l*V[2]))
    N=Vector((V.x/w,V.y/d,V.z/l)).normalized()
    U=Vector((w*cos(a),d*sin(a),0)).normalized()
    return P+bump*N,U,N.cross(U),N
def skin_cap(b,name,c,r,rim,swirl=.8,fit=None):
    def at(u,v):
        a=tau*u;end=rim(ang(a));h=(1-.998*v)*end
        t=-8.42*smooth(.131,0,v)+swirl*(.84*sin(8*a+h*5.3)+1.33*sin(7*h-14*a)+.53*cos(5*a+4.75*h))*sin(h)
        p=capframe(c,r,a,h,t)[0]
        if fit:
            f=np.array(p)[None,:]
            fit(f);p=f[0]
        return p
    return b.panel(name,at,'hair',148,72,wrap=True,thickness=1.2)
def ringlet(comb,frame,rg,w=5.,r=8.,lift=12.,travel=5.,rot=0,sense=1,loops=1.58,fil=15,twist=None,part=1,fuzz=1.,res=.62):
    P,U,V,N=frame;R=rg.uniform
    ecc=R(.731,1.14);shift=R(-.62,.62)
    vib=R(.3,.95);p=R(0,6.28)
    a0=rot;bend=R(-.84,.86)
    spiral=R(.22,.54);roll=R(.57,1.31)
    depth=R(1.31,3.84)
    if twist is None:twist=R(-1.55,1.86)
    theta=R(-1.21,1.22)
    T=U*cos(a0)+V*sin(a0);B=(V*cos(a0)-U*sin(a0))*cos(theta)+N*sin(theta)
    pts=[]
    for t in series(0,1,max(12,round(loops*12))):
        f=sin(pi*t);a=sense*t*loops*tau+shift+.32*sin(t*4.13+p)
        m=r*(.844+.183*f-spiral*t**1.66)*(1.+vib*.096*sin(2.28*a+p))
        x=m*cos(a)+travel*(t-.54)
        y=m*ecc*sin(a)+bend*r*f
        z=lift*(.25+.83*t+.069*f)-10.28*smooth(.306,0,t)+depth*cos(a*roll+p)+1.28*f*sin(2*a+p)
        q=P+T*x+B*y+N*z
        fac=.153+.91*smooth(0,.183,t)
        fac*=1-.45*smooth(.29,1,t)-.623*smooth(.721,1.,t)
        fac*=.943+.107*sin(a*1.16+p)
        pts.append((*q,max(.014,fac)))
    comb.lock(pts,w,w*R(.62,.933),tuple(N),twist,fil,part,fuzz,'loose',res)
def cluster(b,title,num,seed,c,r,rim,density,variation=0,wind=1.,outer=False):
    rg=random.Random(seed);R=rg.uniform
    comb=Comb(b,num,title)
    # Golden rotation gives even spacing around the cap without lining up the ringlets.
    for j in range(density):
        a=ang(2.3999632*j+R(-.118,.118))
        h=acos(1.-1.91*(j+R(.06,.93))/density)
        if h>rim(a)+.029:continue
        frame=capframe(c,r,a,h)
        v=variation(a,h,outer) if callable(variation) else (1.,0)
        if not v:continue
        mult,diff=v
        w=(R(.66,2.03) if outer else R(3.46,6.09))*mult
        radius=R(5.44,11.43)*mult
        lift=(R(13.11,21.41) if outer else R(9.54,14.81))*mult+diff
        rot=R(-pi,pi)
        loops=R(1.07,1.651) if outer else R(.91,1.74)
        ringlet(comb,frame,rg,w,radius,lift,R(1.26,11.22),rot,rg.choice(LR),loops,rg.randint(5,9) if outer else rg.randint(12,18),None,1,wind,.871 if outer else .784)
    comb.flush()
