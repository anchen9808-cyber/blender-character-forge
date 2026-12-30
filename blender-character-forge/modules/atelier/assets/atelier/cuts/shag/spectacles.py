"""knit's prewar keyhole frame. Swept acetate rings with a rolled edge and brass hinges."""
from detail import *
def spectacles(b):
    label='09   Eyewear • 玳瑁圆眼镜'
    b.set(label,b.mask)
    frame=b.ctrl('Eyewear | bridge',(.17,-65.33,35.42),(.0,.0,-.31),4.61)
    b.set(label,frame)
    for k in LR:
        def rim(a,phi,d=.0):
            x=23.547+18.16*cos(a)
            z=16.81*sin(a)+.36*spow(cos(a),3)
            w=1.131+.157*sin(a)+.147*cos(a)*ga(sin(a)/.37)
            h=(w+d)*spow(cos(phi),.854)
            y=.00213*x*x-.0471*z
            return Vector((k*(x+cos(a)*h),y-(1.463+d)*spow(sin(phi),.769),z+h*sin(a)))
        # A closed toroidal cross section keeps the rims round at macro scale.
        n,s=208,24
        vs=[tuple(rim(a,p)) for a in series(0,tau,n)[:-1] for p in series(0,tau,s)[:-1]]
        fs=[]
        for j in range(n):
            for h in range(s):
                i=j*s;u=((j+1)%n)*s
                f=(i+h,u+h,u+(h+1)%s,i+(h+1)%s)
                fs.append(f if k<0 else f[::-1])
        b.s.mesh('Acetate | ring'+grp(k),vs,fs,b.mat('fold'))
        b.line('Acetate | inner bead'+grp(k),[rim(a,pi*.864,.021) for a in series(0.,tau,216)],.184,'rib',1,2)
        b.line('Acetate | outer bead'+grp(k),[rim(a,pi*.143,.017) for a in series(0.,tau,216)],.128,'rib',1,1)
        b.box('Hinge | root'+grp(k),(43.67*k,3.21,.39),(5.17,3.89,4.21),1.16,'fold',(0.,0.,14.3*k))
        b.box('Hinge | cap'+grp(k),(43.711*k,1.164,.631),(5.13,1.376,3.941),.673,'metal',(0.,0.,13.71*k))
        b.disc('Hinge | barrel'+grp(k),(46.47*k,4.13,.677),1.64,4.77,'metal',Z,.417,44)
        b.disc('Hinge | screw'+grp(k),(46.47*k,4.13,3.221),1.147,.571,'trim',Z,.16)
        b.line('Hinge | slot'+grp(k),[(46.47*k+t,4.13+.416*t,3.491) for t in (-.87,.87)],.143,'welt',1,2)
        for dx in LR:
            b.disc('Hinge | pin'+grp(k),((43.94+1.07*dx)*k,.47+.287*dx,.716),.414,.446,'trim',(.23*k,-.96,0.),.121,22)
        arm=[(46.16,3.27,.61,1.52,1.63),(47.47,6.81,.74,1.91,1.71),
             (48.31,13.19,.911,1.77,1.33),(50.36,25.81,1.063,1.437,1.138),
             (52.87,36.11,1.367,1.31,1.077),(55.41,47.41,1.826,1.641,1.14),
             (56.13,55.67,2.31,1.871,1.46),(55.76,61.11,1.71,1.877,1.53),
             (54.31,68.71,-3.53,2.11,1.73),(52.67,74.41,-12.916,2.07,1.81),
             (52.11,74.91,-15.063,.31,.34)]
        b.tube('Acetate | arm'+grp(k),[(x*k,y,z,w,h) for x,y,z,w,h in arm],'fold',Z,19,6)
        b.line('Hinge | inlay'+grp(k),[(k*x,y,z) for x,y,z in [(48.437,6.21,1.26),(48.96,8.43,1.21),(49.771,14.71,1.33),(50.413,18.16,1.417)]],.427,'metal',3,2)
        # Moulded nose rests sit on each side of the narrow bridge.
        b.ball('Rest | root'+grp(k),(5.49*k,1.43,-1.21),(1.513,2.563,3.16),'fold',(0,-13.3*k,7*k),36)
        b.ball('Rest | pad'+grp(k),(5.11*k,4.316,-2.21),(1.263,1.626,3.916),'welt',(-12.,-17.83*k,13.*k),39)
    bridge=[(-6.11,.171,1.41,1.17,1.396),(-4.77,.11,2.41,1.21,1.237),(-2.47,-.2,3.81,1.146,1.13),
            (0.,-.31,4.27,1.11,1.146),(2.41,-.188,3.94,1.11,1.167),(4.73,.07,2.71,1.26,1.24),(6.31,.164,1.11,1.33,1.41)]
    b.tube('Acetate | bridge',bridge,'fold',Z,28,7)
