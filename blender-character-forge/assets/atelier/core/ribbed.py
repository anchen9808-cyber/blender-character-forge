"""Ribbed trim. Raised wales follow the cut on a turned wrist or at the neck."""
from detail import *
def striped(b,title,f,count,flip=False,depth=2.3,periods=((.23,.415),(.59,.775)),height=.177,continuous=False):
    def surf(u,v,d=0.):
        a=cos(tau*(u*count+.043*sin(8.7*v)))
        h=(a-.184*(2*a*a-1))*height
        return f(u,v,d+h)
    b.panel(title+' | rib knit',surf,'rib',count*5,26,thickness=depth,flip=flip,wrap=continuous,offset=-1)
    if periods:
        for start,end in periods:
            b.panel(title+' | stripe',lambda u,v:surf(u,mix(start,end,v),.126),'trim',count*5,6,flip=flip,wrap=continuous,thickness=.321,offset=-1.)
    for v in (.01,.99):
        b.line(title+' | binding',[surf(u,v,-.432) for u in series(0,1,count*3)],.844,'rib',1,2)
    if not continuous:
        for u in (0.,1.):
            b.line(title+' | hem',[surf(u,v,-.19) for v in series(0,1,29)],.736,'rib',1,2)
