"""A continuous meridian for both sides of the chin, retaining the original expression and face key.
The analytic lower envelope is tangent to the chin. Smooth the depth in sqrt-height,
so the horizontal sections never inherit breaks in the slope from a short table of widths."""
import numpy as np
def softstep(u):
    t=np.clip(u,0.,1.)
    return t**3*(10.-15.*t+6.*t*t)
def softened(stack):
    # Reflect the depth through the chin as an odd radial and an even centre.
    T=np.arange(-128,417,dtype=float)*.01953125
    w,f,r,e=np.asarray([stack(t*t) for t in T]).T
    radius=.5*(r-f)*np.sign(T)
    centre=.5*(f+r)
    b=.278
    mask=np.exp(-.5*(np.arange(-51,52)*.01953125/b)**2);mask/=mask.sum()
    smooth=lambda v:np.convolve(v,mask,mode='same')
    return T,np.c_[w,f,r,e],np.c_[smooth(centre),smooth(radius),smooth(e)]
def new_curve(co,stack,target=(53.125,.07133,.000642,.0000143)):
    p=co.copy()
    x,y,z=p.T
    ids=(z<29.8)
    xx=x[ids];yy=y[ids];zz=z[ids];t=np.sqrt(np.maximum(.0,zz))
    T,data,soft=softened(stack)
    w,f,r,e=np.array([np.interp(t,T,col) for col in data.T])
    C,R,B=np.array([np.interp(t,T,col) for col in soft.T])
    pace=1.-softstep((zz-22.45)/7.35)
    a,q,v,j=target
    radius=a*np.sqrt(-np.expm1(-(zz+.0046)*(q+zz*(v+j*zz))))
    u=np.clip(xx/w,-1,1)
    # Ring-wide resampling, fading softly at the identity anchors on the lips.
    u0=u*(.046+.954*softstep((np.abs(u)-.323)/.562))
    mod=pace
    x[ids]=xx+u0*(radius-w)*mod
    c=np.sign(.5*(f+r)-yy)*np.sqrt(np.maximum(0.,1.-np.minimum(1,u*u)))
    delta=C-(f+r)*.5-c*(R*(1+B*u*u)-.5*(r-f)*(1+e*u*u))
    y[ids]=yy+mod*delta*softstep(zz/.8)*(1-softstep((zz-7.)/5.)*(1-softstep((np.abs(u)-.37)/.446)))
    return p
