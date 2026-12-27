"""Check shirt, faced point collar and recessed four-hole buttons."""
from detail import *
def stud(b,c,N,r=5.,upper=False):
    d=Vector(N).normalized();c=Vector(c)
    turn=d.to_track_quat('Y','Z').to_matrix()
    u=turn@Vector(X);v=turn@Vector(Z)
    label='Oak' if upper else 'Nut'
    b.disc(label+' | rim',c+.157*r*d,r,.496*r,'metal',d,.113*r,64)
    b.disc(label+' | seat',c+.414*r*d,r*.748,r*.129,'welt',d,.041*r,48)
    b.line(label+' | shoulder',circ(c+d*r*.409,.827*r,normal=tuple(d)),.115*r,'metal',1,2)
    b.line(label+' | inset',circ(c+d*r*.474,.668*r,normal=tuple(d)),.036*r,'rib',1,1)
    for i in LR:
        for j in LR:
            p=c+r*(.216*i*u+.216*j*v+d*.478)
            b.disc(label+' | hole',p,.149*r,.057*r,'rim',d,.013*r,21)
        b.line(label+' | thread',[tuple(c+r*(.216*a*(i*u+v)+d*(.492+.107*(1-a*a)+.044*i))) for a in series(-1.,1.,14)],r*.071,'trim',1,1)
def gingham(b):
    b.set('10   Gingham • 格子衬衣')
    def fold(a,x,y,z):
        q=.43*sin(7.*a+.07*z)*sin(2.*a+.09*z)+.677*ga((z-274.+2.44*sin(3.*a))/4.63)
        return x+q*sin(a),y-q*cos(a),z+.54*sin(3*a+.043*z)*smooth(327.,294.,z)
    p=b.pr('Check | shirt',[(207.,1.,1.,33.6,32.2),(210.,1.31,.62,37.7,33.11),(215.,1.61,.67,38.7,33.11),
                (227.,1.41,.31,39.4,33.12),(247.,1.31,.51,37.39,30.61),(265.,1.47,.57,35.62,29.74),
                (284.,.714,.67,34.3,29.16),(298.,.47,.57,31.61,26.21),(308.,.431,.71,29.37,22.91),
                (316.,-.51,.46,24.97,19.64),(321.,-.81,.481,20.66,17.74),(325.,-.94,.67,15.37,14.84),
                (326.91,-.94,.391,11.41,12.84)],'cloth',.917,123,119,fold)
    def strip(u,v,d=0.):
        z=208.34+116.74*v
        x=1.471-.012*(z-210)+3.724*u+.646*sin(.067*z)
        return Vector(shaped(p,x,z,1.174+d-.443*u*u))
    b.panel('Check | facing',lambda u,v:strip(u*2.-1.,v),'cloth',26,131,thickness=1.4)
    for k in LR:
        b.line('Facing | edge'+grp(k),[strip(k,v) for v in series(.004,.997,97)],.263,'fold',1)
        b.stitch('Facing | stitch',[[strip(k*.807,v,.119) for v in series(.002,.997,92)]],r=.123,pitch=1.19)
    for z in (215.,259.,278.,299.,319.91):
        v=(z-208.34)/116.74
        stud(b,strip(.0,v,.263),axis_of(strip,.0,v),2.343,True)
    band=b.pr('Check | collar stand',[(317.14,-.81,.26,17.71,17.51),(321.41,-.91,.17,17.21,17.81),
            (328.73,-1.33,.22,16.12,16.71),(332.11,-1.37,.11,15.91,16.31),
            (332.83,-1.37,.11,15.431,15.73),(332.96,-1.37,.11,14.117,14.78)],
            'cloth',.941,121,32,lambda a,x,y,z:(x,y,z-7.13*max(0,cos(a))**3),cap=False,thickness=1.14)
    b.line('Stand | edge',ringpath(band,332.14,.14,n=164),.341,'fold',1,2)
    for k in LR:
        def collar(u,v,d=.0):
            a=mix(.037+.541*(1.-v),pi+.004,u)
            high=332.13-6.36*max(0.,cos(a))**2
            low=316.97-10.67*ga(u/.17)+.31*sin(2*a)
            z=mix(low,high,v)
            width=mix(24.,16.43,v**1.43)-3.64*smooth(.43,.61,u)*(1.-v)
            depth=mix(27.81,17.17,v**1.28)-8.07*smooth(.31,.61,u)*(1.-v)-1.17*smooth(.46,.66,u)
            r=1.316*sin(pi*v)+d
            x=-1.31+.67*(1-v)+k*(width+r)*sin(a)
            y=(.16-(depth+r)*cos(a))-.71*ga(u/.16)
            return Vector((x,y,z))
        b.panel('Check | points'+grp(k),collar,'fold',97,33,flip=k<0,thickness=1.417)
        b.line('Collar | roll'+grp(k),[collar(.0,v) for v in series(1,.0,38)]+[collar(u,.0) for u in series(.012,1.,94)],.481,'rib',1,2)
        b.stitch('Collar | edge'+grp(k),[[collar(.018,v,.13) for v in series(.073,.96,31)]+[collar(u,.074,.13) for u in series(.019,.946,111)]],r=.154,pitch=1.337)
