"""Transient unit fixtures for doctor. No original images or reference models."""
import math
import numpy as np
import bpy
from geometry import Profile,Track,relief_field,local_detail
from materials import tint,painted,weave,grade,fibers
from facial_system import eye,brow,lips,marks
from clothing import panel,folds,binding,stitches,fastener,along
from hair_system import Groom,Scalp
from studio_utils import need,inventory


def exercise(s,mat):
    s.layer("Tests")
    # Verify actual mesh storage, not just the order of a temporary Python list.
    for sides in (9,24,51):
        control=None
        for i in range(2):
            shape=s.ellipsoid("Ring test",(0,0,0),(.2,.6,.9),mat,sides=sides)
            me=shape.data
            steps=max(6,sides//2)
            need(len(me.vertices)==2+sides*(steps-1) and len(me.polygons)==sides*steps,"Pole count")
            check=(tuple(tuple(v.co) for v in me.vertices),tuple(tuple(f.vertices) for f in me.polygons))
            need(control is None or control==check,"Unstable vertex or face order across builds")
            need(all(p.center.dot(p.normal)>0 for p in me.polygons),"Inverted UV rings")
            control=check
    from form_utils import check_envelope
    check_envelope(s,[(.3,1.),(1.,1.5),(1.75,2.)])
    try:
        check_envelope(s,[(0.,1.),(0.,2.),(0.,.5)])
    except ValueError as error:
        need("extremes" in str(error),"Wrong extent diagnostic")
    else:
        raise AssertionError("Unexpected oversized geometry")

    pivot=s.pivot("Field",(0.,0.,0.))
    surface=Profile([(-1,0,0,.7,.9),(0,0,0,1,1),(.1,0,0,1,1),(.8,0,0,.68,.6)],
                    relief=relief_field([(0,0,.1,.12,.04)]))
    need(abs(surface.front(0,0)+1.04)<1.e-6,"Relief sign")
    need(abs(surface.at(.15,.3)[1]-surface.front(surface.at(.15,.3)[0],.3))<1.e-6,"Surface depth")
    raw=painted(s,"probe")
    col=tint("808080",[(0.,0.,.1,.12,"999999",.7)])
    m=surface.mesh(s,"Field",raw,paint=col,around=28,levels=22,parent=pivot)
    need(len(m.data.color_attributes)==1,"Vertex field missing")
    false=painted(s,"probe",kind="iris")
    mats=dict(white=mat,iris=false,pupil=mat,skin=mat,rim=mat,glint=mat,crease=mat)
    result=eye(s,"Opening",surface.front,mats,center=(0.,0.),half_width=.34,upper=.11,lower=.14,
               iris=(.15,.02,.20),pupil_ratio=.45,bulge=.05,lip=.01,iris_color="777777",
               lashes=[(.75,.05,.04,.03)],glints=[(-.035,.03,.019)],steps=32,parent=pivot)
    for v in result["objects"][1].data.vertices:
        x,y,z=v.co
        low,high=result["boundary"](x/.34)
        need(low-.000001<=z<=high+.000001 and (x-.15)**2+(z-.02)**2<=.040001,f"Unclipped iris at {x}, {z} outside ({low}, {high}), r2={(x-.15)**2+(z-.02)**2}")
    brow(s,"Raised",surface.front,[(-.18,.3,.006),(0,.36,.035),(.23,.3,.004)],mat,lift=.009,fibers=11)
    lips(s,"Edge",surface.front,[(-.1,-.35,.003,.005,.005),(0.,-.33,.006,.025,.032),(.1,-.34,.003,.005,.005)],
         mat,mat,mat,volume=.012)
    marks(s,"Spots",surface.front,[(0.,.22,.003,.004)],mat,lift=.001)
    rr=Profile([(-.5,0,0,.6,.4),(.5,0,0,.4,.5)],warp=folds([(0,0,.6,.05,.08,.012)]))
    rr.mesh(s,"Fold",mat,around=32,levels=40)
    need(rr.at(0.,0.)[1]<-.45,"Fold missing")
    pts=along(rr,[(0.,-.2),(.15,.1),(.3,.2)],lift=.002)
    stitches(s,"Thread",pts,mat,pitch=.016,width=.001)
    cloth=grade(weave(s.material("probe","knit"),pitch=.003),gain=1.1)
    obj,coords=panel(s,"Panel",surface.front,[(-.25,-.3,.3),(.25,-.26,.27)],cloth,lift=.02,thickness=.01)
    binding(s,"Trim",coords,[(.1,.8),(.9,.8)],mat,radius=.003)
    fastener(s,"Turned",(0,-.6,.3),(0,-1,0),mat,radius=.05,depth=.02,thread=mat,eyelets=2)
    dome=Scalp((0,0,0),(.5,.6,.7),lambda a:math.pi*.5)
    need(dome.sample(0,1)[0].y<0,"Scalp orientation")
    lockset=Groom(s,"Sample",fibers(s,"probe"),batch=5,radius=.0003)
    dome.shell(s,"Liner",mat,around=32,levels=20,inset=.003)
    dome.comb(lockset,start=.07,end=.29,count=8,span=.65,half_width=.07,half_depth=.03,sub=2,fibers=5)
    need(lockset.finish()==dict(primary=8,secondary=16,fibers=40),"Wrong lock count")
    need(local_detail(pivot,(0,0,0),1.,0.,0.)[0]==(0.,0.,0.),"Local pivot")
    bpy.context.view_layer.update()
    info=inventory(s.asset)
    need(info["triangles"]>1000 and np.isfinite(info["height"]),"Empty probe")
