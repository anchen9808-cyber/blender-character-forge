"""Adjustable over-ear cups. Attach in the same head space as the groom."""
from studioart import *
def pads(b):
    b.set('29   Monitors • 头梁与耳垫',b.head)
    w=b.d.get('band_width',77.)
    h=b.d.get('band_top',151.)
    row=[]
    for i in range(85):
        t=-pi/2+pi*i/84
        row.append((w*sin(t),-5.-6.*cos(t),45.+(h-45.)*cos(t),3.05+1.55*cos(t),1.53))
    b.tube('Bridge | spring arc',row,'trim',Y,16,2)
    b.tube('Bridge | soft liner',[(x*.965,y,z-1.87,a*.91,r*.87)for x,y,z,a,r in row],'rubber',Y,16,2)
    for k in LR:
        n=(k,0,0)
        c=Vector((k*(w-1.52),-7.5,37.))
        b.disc('Monitor | cushion'+grp(k),c-Vector(n)*5.64,22.,11.,'rubber',n,4.85,72)
        b.disc('Monitor | housing'+grp(k),c+Vector(n)*1.65,21.2,10.,'trim',n,4.51,80)
        b.disc('Monitor | bezel'+grp(k),c+Vector(n)*6.51,15.3,1.29,'metal',n,.48,72)
        b.disc('Monitor | dial'+grp(k),c+Vector(n)*7.25,14.42,1.85,'trim',n,.86,64)
        b.line('Monitor | ring'+grp(k),circ(c+Vector(n)*8.26,8.2,normal=n,count=56),.22,'metal',1,1)
        for dy in (-1,1):
            b.disc('Monitor | hinge'+grp(k),c+Vector((0,dy*20.,3.)),2.35,2.84,'metal',(0,dy,0),.61,24)
