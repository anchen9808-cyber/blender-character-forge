"""Small editable residual curves in head space. No rendering or host dependencies."""
from bisect import bisect_right
from math import asin, isfinite, sqrt


class ShapeCurve:
    """C1 Hermite interpolation with monotonicity-limited slopes and flat extrapolation."""
    def __init__(self, samples):
        self.x, self.y = map(tuple, zip(*samples))
        if len(self.x) < 2 or not all(map(isfinite,self.x+self.y)):
            raise ValueError("Expected finite curve samples")
        h = [b-a for a,b in zip(self.x,self.x[1:])]
        if min(h) < 1e-5:
            raise ValueError("Separate coincident face landmarks")
        d = [(b-a)/dx for a,b,dx in zip(self.y,self.y[1:],h)]
        self.slopes = [d[0]]
        for i in range(1,len(d)):
            a,b = d[i-1],d[i]
            w1,w2 = 2*h[i]+h[i-1],h[i]+2*h[i-1]
            self.slopes.append(0. if a*b<=0 else (w1+w2)/(w1/a+w2/b))
        self.slopes.append(d[-1])

    def __call__(self, x):
        if x<=self.x[0]:return self.y[0]
        if x>=self.x[-1]:return self.y[-1]
        i = bisect_right(self.x,x)-1
        dx = self.x[i+1]-self.x[i]
        t = (x-self.x[i])/dx
        return ((1-t)**2*((1+2*t)*self.y[i]+t*dx*self.slopes[i])+
                t*t*((3-2*t)*self.y[i+1]-(1-t)*dx*self.slopes[i+1]))


def bounds(u,k,top,tilt,high,low):
    """u goes from screen left to right in the head plane, k selects anatomy."""
    q=u*k
    f=max(.0000001,1-q*q)
    mid=top+tilt*q
    return mid+f**.817*(high+.109*q),mid-f**.498*(low-.344*q-.811*q*q)


class Eyelids:
    """An angular parameter resolves close samples at the rounded canthi."""
    def __init__(self, values, k, guides):
        self.k=k
        self.base=values[5:]
        self.curves=[]
        for name in ('upper','lower'):
            rows=guides.get(name,[])
            if not rows:
                self.curves.append(None)
                continue
            if not all(-1<u<1 and isfinite(d) for u,d in rows):
                raise ValueError("Keep eyelid guides between the two corners")
            self.curves.append(ShapeCurve([(asin(u),d) for u,d in [(-1,0),*rows,(1,0)]]))
        for j in range(1,200):
            a,b=self.at(j*.01-1)
            if a<=b+.005:
                raise ValueError("Crossed eyelid guides. Check upper/lower labels or use a custom closed lid.")

    def at(self,u):
        h,l=bounds(u,self.k,*self.base)
        a,b=self.curves
        if a or b:
            t=asin(max(-1.,min(1.,u)))
            if a:h+=a(t)
            if b:l+=b(t)
        # The iris is clipped to this same aperture, including subpixel end samples.
        return h,min(l,h-.00001)


def shaded_edges(data,side,xx,hi,lo):
    """Put socket blush and sclera occlusion on the actual mask, including residuals."""
    if not data.get('eye_knots',{}).get(str(side)):return hi,lo
    import numpy as np
    f=Eyelids(data['eyes'][side],side,data['eye_knots'][str(side)])
    u=np.linspace(-1.,1.,801)
    h,l=np.array([f.at(t) for t in u]).T
    a=xx*side
    return (np.where(abs(a)<=1.,np.interp(a,u,h),hi),np.where(abs(a)<=1.,np.interp(a,u,l),lo))


def jaw_weight(x,y,z):
    """Longer falloff near the ramus, shorter around the lower lip."""
    import numpy as np
    def ease(u):
        t=np.clip(u,0.,1.)
        return t*t*(3.-2.*t)
    lateral=ease((abs(x)-12.)/27.)
    start=1.45+8.9*lateral
    stop=16.45+17.15*lateral
    return ease((stop-z)/(stop-start))*ease((50.-y)/41.)


def lift_jaw(positions, guides):
    """Move whole inferior sections smoothly. Keep the lip and the back of the skull fixed."""
    if not guides:return positions
    import numpy as np
    path=ShapeCurve(guides)
    x,y,z=positions.T
    if max(abs(v) for _,v in guides)>9:
        raise ValueError("Jaw correction exceeds the small-deformation range. Check head proportion.")
    def ease(u):
        t=np.clip(u,0.,1.)
        return t*t*(3.-2.*t)
    active=(z<34.)&(y<50.)
    axis=np.linspace(-60,60,961)
    offset=np.interp(x[active],axis,[path(t) for t in axis])
    w=jaw_weight(x[active],y[active],z[active])
    x[active]-=.1*offset*w*np.sign(x[active])*ease((abs(x[active])-14.)/28.)
    z[active]+=offset*w
    return positions
