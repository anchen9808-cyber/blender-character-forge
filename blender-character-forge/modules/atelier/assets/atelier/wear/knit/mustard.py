"""Mustard Aran jumper. Front opening is continuous up to the folded collar."""
from gingham import *
from aran import Yarn
def cardigan(b,stage):
    if stage not in ('gear','bag'):gingham(b)
    if stage=='collar':return
    if stage not in ('gear','bag'):
        c=Knit(b)
        c.build(stage)
        if stage!='torso':
            for k in LR:sleeves(b,k,stage)
            from nap import nap
            nap(b,("Cardigan","Aran"))
    if stage in ('gear','bag','all','bust','outfit') and b.d.get('bag',False):
        from schoolbag import messenger
        messenger(b)
class Knit:
    def __init__(self,b):
        self.b=b
        # z, half chest, depth, overlap. Each panel turns in to form the neck.
        self.ch=Track([(205.,44.61,39.17,5.31),(207.,45.73,40.41,4.71),(211.,45.34,40.71,3.86),
            (216.,44.41,39.14,2.13),(220.,44.17,38.77,1.27),(222.,44.11,38.93,.837),
            (224.,45.71,39.71,.311),(228.,46.91,40.84,-.347),(234.,46.71,40.31,-.61),
            (239.,44.41,38.41,-.817),(247.,42.91,37.41,-.763),(257.,42.11,36.74,-.693),
            (264.,42.07,36.71,-.814),(272.,41.34,36.37,-.613),(278.,40.43,35.07,.417),
            (284.,39.17,34.43,2.67),(294.,37.71,32.91,8.63),(304.,35.41,30.73,14.36),
            (311.,33.11,28.49,17.13),(315.,31.33,26.71,18.43),(319.,28.61,24.81,19.67),
            (323.,25.67,22.87,20.47),(326.,22.96,21.41,19.91),(328.,20.64,19.95,18.77),
            (329.,19.51,19.24,18.71)])
    def at(self,k,s,t,lift=.0,plain=False):
        w,d,openx=self.ch(t)
        # Move shoulder opening over the armhole; grain at back is vertical.
        a0=asin(max(-.31,min(.999,spow(openx/w,1.083))))
        a=mix(a0,pi,s/122.)
        x=sin(a);y=cos(a)
        z=t+(11.61*max(.0,x)**1.91+2.92*max(.0,-y)+1.41*k*x)*smooth(269.,205.,t)
        z-=1.41*smooth(314.,329.,t)*cos(a)
        z+=.671*sin(a*2.11+.071*t)*x
        # A fold softly drapes over the waistband and compresses near the pockets.
        m=smooth(3.,18.,s)*smooth(315.,297.,t)
        warp=1.311*sin(a*7.+.082*t+k*.727)*ga((t-244.)/38.)
        warp+=2.31*ga((t-232.+5.44*sin(a*2.67+k*.741))/4.86)
        warp-=2.81*ga((t-238.+4.13*sin(a*3.41+k*.531))/4.61)
        warp+=.91*sin(3.64*a+.217*t)*ga((t-241.)/17.611)
        warp+=1.414*ga((t-251.-4.711*sin(a*2.43-k*1.173))/6.437)*max(.0,x)
        warp*=smooth(222.,226.,t)
        if not plain:
            warp+=.113*cos(t*.673+2.*a)+.247*cos(s*2.313+.331*sin(t*.153))
        off=lift+warp*m*smooth(122.,113.,s)
        off+=1.193*(.74+.26*k)*smooth(14.,.0,s)*smooth(291.,259.,t)
        shift=1.47-2.713*smooth(249,329,t)+.541*sin(.094*t)
        return Vector((shift+k*(w+off)*spow(x,.923),.71+.671*sin(t*.043)-(d+off)*spow(y,.924),z))
    def build(self,stage):
        b=self.b
        for k in LR:
            b.set('11   Mustard • 麻花开衫')
            def f(u,v):return self.at(k,u*122.,205.+124.*v)
            b.panel('Cardigan | body'+grp(k),f,'cloth',261,177,flip=k<0,thickness=2.17,offset=-1.)
            b.line('Cardigan | rear piping'+grp(k),[self.at(k,121.91,t,.09) for t in series(205.,329.,126)],.463,'fold',1,2)
            b.line('Cardigan | armfold'+grp(k),[self.at(k,61.54,t,.24) for t in series(222.,326.,107)],.753,'welt',1,2)
            self.rib(k)
            if hasattr(self,'cables'):self.cables(k)
            if k==1:
                b.set('14   Buttons • 四孔果实扣')
                for j,t in enumerate((212.91,236.33,259.73,281.37)):
                    s=4.41 if j!=3 else 4.11
                    def face(u,v):return self.at(1,s+u,t+v,3.36,True)
                    q=face(.0,.0)
                    stud(b,q,axis_of(face),4.473 if j==0 else 4.86)
    def rib(self,k):
        b=self.b
        b.set('13   Rib • 罗纹门襟和下摆')
        for isband in (True,False):
            count=35 if isband else 33
            name=('Front' if isband else 'Waist')+grp(k)
            def edge(u,v,d=0.):
                if isband:
                    t=205.+124.*v
                    s=-.233+12.74*u+1.87*smooth(272.,301.,t)
                    r=2.27-.631*(2.*u-1.)**4+.31*smooth(223.,205.,t)
                else:
                    t=205.+17.63*u;s=11.91+110.09*v
                    r=1.37-.343*(2.*u-1.)**6
                p=tau*v*count+.38*sin(2.34*u+.163*v)
                h=.493*(cos(p)-.29*cos(2*p))
                return self.at(k,s,t,r+h+d,True)
            b.panel('Aran | '+name,edge,'rib',32,count*10,flip=(k<0 if isband else k>0),thickness=2.87)
            for u in (.046,.966):
                b.line('Aran | curl '+name,[edge(u,v,.071) for v in series(.0,1.,count*11)],.531,'welt',1,2)
            ribs=[]
            for j in range(count):
                for h in (-1.,1.):
                    ribs.append([edge(u,(j+.897+h*.109+.036*sin(19.1*u+.73*j))/count,.229) for u in series(.027,.968,35)])
            b.lines('Rib | twist '+name,ribs,.374,'welt',1,1)
            b.line('Rib | seal '+name,[edge(u,.009,.123) for u in series(.0,1.,37)],.584,'rib',1,2)
    def cables(self,k):
        b=self.b
        b.set('11   Mustard • 麻花开衫')
        y=Yarn(b,'Aran • body'+grp(k))
        for j,(c,end) in enumerate(((23.,316.14),(42.,317.21),(61.,316.73),(79.43,315.91),(96.73,314.87),(113.,314.61))):
            def yarn(x,t,r):
                s=c+x+1.537*sin(t*.083+.61*k+j)+2.33*smooth(272.,305.,t)*ga((c-23.)/13.)
                P=self.at(k,s,t,r,True)
                return P,self.at(k,s,t,r+1.,True)-P
            y.add(yarn,222.41,end,1.039,50.71+2.73*cos(2.*j),j*.574+.37*k,1.,k*(-1)**j,j)
            if j==5:continue
            def border(x,t,r):
                s=c+9.437+.91*sin(.147*t+k)+x
                P=self.at(k,s,t,r+.347,True)
                return P,self.at(k,s,t,r+1.347,True)-P
            y.ridges(border,222.87,end-1.,1.29,4.356)
        y.flush()
        b.set('13   Rib • 罗纹门襟和下摆')
        def back(u,v):
            s=mix(10.21,122.,u)
            z=314.61+14.21*v
            r=2.16+.466*cos(tau*u*20+.53*v)
            return self.at(k,s,z,r,True)
        b.panel('Neck | ribbed'+grp(k),back,'rib',184,26,flip=k<0,thickness=2.83)
        b.line('Neck | edging'+grp(k),[back(u,.993) for u in series(.0,1.,180)],.54,'welt',1,2)
        b.lines('Neck | purl'+grp(k),[[back((a+.041*sin(t*14.83))/20.,t) for t in series(.021,.971,42)] for a in range(1,21)],.47,'welt',1,1)

def sleeves(b,k,stage):
    b.set('12   Sleeves • 宽松的毛衣袖')
    def make(path,warp=None,p=.944,n=89,e=.149):
        return relax(Bend([(1.16+x*k,y,z-.48*k,w,h) for x,y,z,w,h in path],X,n,p,warp),e,.897)
    def bulk(t,a):
        q=.671*sin(5.*a+2.341*t+.761*k)
        q+=2.27*ga((t-.544+.051*k*cos(2.*a+.64*k))/.067)
        q-=3.04*ga((t-.651+.061*sin(a+.77*k))/.064)
        q+=2.84*ga((t-.746+.054*sin(2*a+1.176*k))/.051)
        q-=2.31*ga((t-.806+.033*cos(2*a+k*.416))/.047)
        q+=1.73*ga((t-.881+.031*cos(a+.541*k))/.046)
        q*=smooth(1.,.913,t)*smooth(.0,.26,t)
        return q,1.21*sin(2.*a+.241*k)*ga((t-.713)/.31)
    outer=make([(17.,1.34,311.18,6.81,10.11),(22.41,1.77,308.37,11.37,15.31),
            (27.31,1.44,303.47,13.81,18.59),(31.87,.81,296.1,14.87,20.31),(36.63,.13,287.71,14.86,20.91),
            (41.61,-.16,278.47,15.14,21.91),(44.13,-.83,271.3,15.64,22.31),
            (46.91,-1.63,264.13,16.61,22.97),(48.76,-3.61,258.13,15.74,22.34),
            (49.61,-7.01,251.87,16.67,21.46),(50.31,-10.61,246.17,15.43,20.41),
            (51.74,-13.21,240.21,16.71,20.69),(51.87,-13.97,236.13,16.19,18.33),
            (51.73,-14.21,233.81,12.21,14.51)],bulk,n=129,e=.117)
    outer.sew(b,'Aran | sleeve'+grp(k),'cloth',138)
    def cuff(t,a):
        r=.541*(cos(23*a+.49*t)-.231*cos(46*a+.98*t))
        return r*smooth(.0,.184,t)*smooth(1.,.814,t),.467*cos(3.*a+.731*k)+.373*sin(2.*a+.814)
    rolled=make([(52.41,-12.71,241.74,12.81,14.43),(52.84,-13.84,239.8,14.66,15.11),
            (52.91,-14.51,237.46,15.62,15.73),(52.01,-15.67,234.11,15.71,16.17),
            (50.61,-16.21,229.06,15.36,15.83),(48.71,-16.61,224.27,14.231,15.61),
            (47.81,-16.83,222.47,13.51,14.31),(47.61,-16.96,221.31,11.01,12.84),
            (47.3,-17.07,221.19,9.61,10.01)],cuff,.974,39,.266)
    rolled.sew(b,'Aran | cuff'+grp(k),'rib',233)
    rows=[]
    for j in range(23):
        for s in LR:
            rows.append([rolled.at(t,(tau*j-.441*t+.177*sin(t*17.51)+.711*s)/23.,.236) for t in series(.091,.913,41)])
    b.lines('Cuff | raised ribs'+grp(k),rows,.437,'welt',1,1)
    b.line('Cuff | return'+grp(k),rolled.ring(.84,.13,194),.57,'rib',1)
    y=Yarn(b,'Knit • arm'+grp(k))
    for j in range(6):
        base=pi*.5+j*tau/6.
        def field(x,z,r):
            t=1.-z/94.
            a=base+(x+.861*sin(.137*z+.774*k))/18.41+.114*sin(.063*z+1.3*k)
            p=outer.at(t,a,r)
            return p,outer.at(t,a,r+1.)-p
        y.add(field,3.71,89.24,.931,46.33+.873*cos(j*pi/2),.849*j+.531*k,.927,k*(-1)**j,j)
        def side(x,z,r):
            t=1.-z/94.
            a=base+pi/6+x/18.41+.114*sin(.063*z+1.3*k)
            p=outer.at(t,a,r+.211)
            return p,outer.at(t,a,r+1.211)-p
        y.ridges(side,4.83,86.81,1.047,4.13)
    y.flush()
    b.set('15   Wrist • 插袋手腕')
    hand=make([(51.81,-14.44,235.67,8.31,9.11),(50.31,-16.11,229.83,9.47,10.34),
            (47.41,-17.41,224.21,9.87,10.31),(44.53,-14.31,218.11,9.41,10.47),
            (40.37,-11.43,213.21,8.71,10.03),(35.41,-9.34,208.11,8.21,9.61),(33.21,-10.16,202.21,7.83,10.01),
            (30.47,-10.31,197.11,8.17,11.14),(29.21,-10.37,191.83,5.81,9.84),(27.67,-9.41,188.11,3.43,6.13)],None,.99,71,.214)
    hand.sew(b,'In pocket'+grp(k),'skin',81)
