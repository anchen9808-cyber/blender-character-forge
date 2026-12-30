"""Fit measured controls to the editable atelier mask. No third party solver required."""
from __future__ import annotations
from math import sin,cos,radians,dist,isfinite,sqrt
from copy import deepcopy
from pathlib import Path
import importlib.util
import re

_PATH=Path(__file__).resolve().parents[1]/'assets'/'face_curves.py'
_SPEC=importlib.util.spec_from_file_location('forge_lid_math',_PATH)
curves=importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(curves)
SIDES=((-1,'l','left'),(1,'r','right'))
AREAS=('eyes','iris','brows','nose','mouth','jaw')
GUIDE=re.compile(r'(upper|lower|brow)_([lr])_([0-9]{1,3})$')
JAW=re.compile(r'jaw_([lr])_([0-9]{1,3})$')

def clamp(x,a,b):
    return max(a,min(b,x))

def names(k):
    return ('left_outer','left_inner') if k<0 else ('right_inner','right_outer')

def unmeasured(anchors,rows):
    """Report partial coverage too. A single failed ray cannot disappear in a populated group."""
    absent=sorted(set(anchors).difference(rows))
    for k,s,_ in SIDES:
        for key in (*names(k),'iris_'+s,'brow_'+s,'corner_'+s):
            if key not in rows and key not in absent:absent.append(key)
        for part in ('upper','lower','jaw'):
            root=part+'_'+s
            if not any(n.startswith(root+'_') for n in anchors):absent.append(root)
    return absent

def canonical(points):
    p=dict(points)
    for _,s,tag in SIDES:
        for a,b in [(f'lip_{s}',f'corner_{s}'),(f'inner_{s}',tag+'_inner'),(f'outer_{s}',tag+'_outer')]:
            if b not in p and a in p:p[b]=p[a]
    return p

def inspect_marks(measure):
    """Fail early on impossible visible openings. Unknown custom landmarks stay intact."""
    p=canonical(measure['points'])
    manual=measure.get('face_mode')=='manual'
    if measure.get('face_mode','auto') not in ('auto','manual'):
        raise ValueError('measure.face_mode must be auto or manual')
    for key,xy in p.items():
        if not isinstance(xy,(list,tuple)) or len(xy)!=2 or not all(isinstance(v,(int,float)) and isfinite(v) for v in xy):
            raise ValueError('Expected a finite [x,y] for '+key)
    if manual:return p
    for k,s,tag in SIDES:
        l,r=names(k)
        if l in p and r in p and p[l][0]>=p[r][0]:
            raise ValueError('Check image directions for '+l+' and '+r)
        for key,xy in p.items():
            m=GUIDE.fullmatch(key)
            if not m or m[2]!=s or m[1]=='brow':continue
            if (l in p and xy[0]<=p[l][0]) or (r in p and xy[0]>=p[r][0]):
                raise ValueError('Mark '+key+' between the visible eye corners')
            mate=key.replace('upper_','lower_',1)
            if m[1]=='upper' and mate in p and abs(xy[0]-p[mate][0])<.35 and p[mate][1]<=xy[1]:
                raise ValueError('Crossed upper/lower lid at '+key+'. Closed or hidden lids need custom geometry.')
    if {'corner_l','corner_r'}<=p.keys() and p['corner_l'][0]>=p['corner_r'][0]:
        raise ValueError('Reverse the two mouth corners to image left/right')
    return p

def approximate(design,measure,unit):
    """Initial orthographic approximation only. Recalculate against the actual rig after sculpting."""
    face=design['face']
    a,b,c=map(radians,face['tilt'])
    pitch=radians(2.3)
    def vector(x,y,z):
        x,y,z=[v*u*w for v,u,w in zip((x,y,z),face['scale'],design['head_scale'])]
        y,z=cos(a)*y-sin(a)*z,sin(a)*y+cos(a)*z
        x,z=cos(b)*x+sin(b)*z,-sin(b)*x+cos(b)*z
        x,y=cos(c)*x-sin(c)*y,sin(c)*x+cos(c)*y
        return x/unit,(sin(pitch)*y-cos(pitch)*z)/unit
    scale=unit*design['head_scale'][0]
    ox,oy,oz=face['org']
    h=(measure['bottom']-measure['top'])*scale
    at=[measure['axis_x']+ox/scale,measure['bottom']-h*.5/scale+
        ((h*.5-oz)*cos(pitch)+oy*sin(pitch))/scale]
    v=[vector(1,0,0),vector(0,1,0),vector(0,0,1)]
    return [[p[i] for p in v]+[at[i]] for i in (0,1)]

def project(M,x,y,z):
    return [a*x+b*y+c*z+d for a,b,c,d in M]

def local(M,point,depth):
    """Inverse camera ray against a continuous surface, retaining head tilt and foreshortening."""
    (a,b,c,d),(e,f,g,h)=M
    det=a*g-c*e
    if abs(det)<1.e-10:
        raise ValueError('Choose a near-frontal reference before fitting')
    y=-53.
    for _ in range(14):
        u,v=point[0]-d-b*y,point[1]-h-f*y
        x,z=(g*u-c*v)/det,(a*v-e*u)/det
        value=depth(x,z)
        if abs(value-y)<.0001:break
        y+=.86*(value-y)
    if not all(isfinite(q) for q in (x,z)):
        raise ValueError('Non-finite facial projection')
    return x,z

def draft_depth(x,z):
    return -60.+17.*(min(abs(x),51.)/45.)**3+3.7*max(0.,1.-((abs(x)-25)/18)**2-((z-36)/14)**2)

def _ordered(rows,key):
    rows=sorted(rows)
    if any(b[0]-a[0]<.004 for a,b in zip(rows,rows[1:])):
        raise ValueError('Overlapping or repeated '+key+' controls. Use one mark per sample.')
    return rows

def _offset(samples,cosine):
    if not samples:return 0.
    near=min(samples,key=lambda s:abs(s[0]))
    if abs(near[0])<.21:
        return near[1]/max(.2,(1.-near[0]**2)**cosine)
    return 0.

def _eye(face,M,p,k,s,skin,lens,areas,exact,notes):
    key=str(k)
    values=list(face['gaze'][key])
    cx,w,ix,iz,ir,top,tilt,hi,lo=values
    l,r=names(k)
    guide_names=[q for q in p if GUIDE.fullmatch(q) and q.startswith(('upper_'+s+'_','lower_'+s+'_'))]
    use='eyes' in areas and (l in p or r in p or guide_names)
    updated=False
    if use:
        ends=[]
        for i,label in enumerate((l,r)):
            sign=2*i-1
            if label in p:
                ends.append(local(M,p[label],lambda x,z:skin(x,z)-.12))
            else:
                ends.append((cx+sign*w,top+sign*k*tilt))
        (x0,z0),(x1,z1)=ends
        cx=(x0+x1)/2
        w=(x1-x0)/2
        if not 4.0<w<26 or abs(cx)+w>=52 or k*cx-w<.5:
            if exact:raise ValueError('Eye corners fall outside the mask. Align the head and check '+l+' / '+r)
            notes.append(s+' eye outside initial mask. Align the head and run facefit.')
            cx=k*clamp(cx*k,15.,31.)
            w=clamp(w,6.,min(abs(cx)-2.,49.-abs(cx),22.))
        top=(z0+z1)/2
        tilt=(z1-z0)*.5*k
        if not guide_names:
            # Estimate opening from measured centre, preserving the measured corners.
            if 'eye_'+s in p:
                _,mid=local(M,p['eye_'+s],lambda x,z:skin(x,z)-4.)
                drop=2.*(top-mid)+hi
                lo=clamp(.62*lo+.38*drop,3.2,18.)
            face.get('eye_knots',{}).pop(key,None)
        values=[cx,w,ix,iz,ir,top,tilt,hi,lo]
        if guide_names:
            # Heights are sampled at the actual x positions, not at assumed quarter points.
            rows={'upper':[],'lower':[]}
            for q in guide_names:
                name=q.split('_')[0]
                def depth(x,z):
                    u=clamp((x-cx)/w,-1,1)
                    bulge=max(0.,1-u*u)**.721
                    return skin(x,z)-.118-bulge*(3.85 if name=='upper' else 2.89)
                x,z=local(M,p[q],depth)
                u=(x-cx)/w
                if abs(u)>=.999:
                    if exact:raise ValueError(q+' projects beyond the canthus. Check the reference and head angle.')
                    u=clamp(u,-.97,.97)
                    notes.append('Check '+q+' on the first render')
                rows[name].append((u,z))
            for n,name in enumerate(('upper','lower')):
                if not rows[name]:continue
                if not exact:
                    # The coarse depth estimate may project two near-canthus samples to the same end.
                    distinct=[]
                    for u,z in sorted(rows[name]):
                        if distinct and u-distinct[-1][0]<.004:
                            notes.append('Resolve '+name+' samples with the actual mask before signoff')
                            continue
                        distinct.append((u,z))
                    rows[name]=distinct
                rows[name]=_ordered(rows[name],name)
                gaps=[]
                for u,z in rows[name]:
                    v=k*u
                    f=max(0.,1-u*u)
                    linear=top+tilt*v
                    gaps.append((u,(z-linear-.109*v*f**.817) if not n else
                                   (linear-z+(.344*v+.811*v*v)*f**.498)))
                if min(abs(u) for u,_ in gaps)<.21:
                    values[7+n]=clamp(_offset(gaps,(.817,.498)[n]),-4. if not n else .5,22.)
            knots={}
            for n,name in enumerate(('upper','lower')):
                if rows[name]:
                    knots[name]=[[round(u,7),round(z-curves.bounds(u,k,*values[5:])[n],7)] for u,z in rows[name]]
            try:
                curves.Eyelids(values,k,knots)
            except ValueError:
                if exact:raise
                notes.append(s+' lid requires a calibrated fit. Check the point order.')
                knots={}
                values[7:]=face['gaze'][key][7:]
            face.setdefault('eye_knots',{})[key]=knots
        updated=True
    if 'iris' in areas and ('iris_'+s in p or 'iris_'+s+'_full' in p):
        centre=p.get('iris_'+s+'_full',p.get('iris_'+s))
        if lens:
            depth=lambda x,z:lens(k,x,z)-.56
        else:
            depth=lambda x,z:skin(x,z)-3.5
        ix,iz=local(M,centre,depth)
        edge=p.get('iris_'+s+'_edge')
        if edge:
            ex,ez=local(M,edge,lambda x,z:depth(x,z)+.45)
            ir=clamp(dist((ix,iz),(ex,ez)),1.2,w*.94)
        ix=clamp(ix,cx-w+.11*ir,cx+w-.11*ir)
        profile=curves.Eyelids(values,k,face.get('eye_knots',{}).get(key,{}))
        a,b=profile.at((ix-cx)/w)
        # Keep the pupil centre inside the visible window. Do not synthesize closed eyes.
        iz=clamp(iz,b+.025,a-.025)
        values[2:5]=[ix,iz,ir]
        updated=True
    if updated:
        face['gaze'][key]=[round(v,7) for v in values]

def _brow(face,M,p,k,s,skin):
    key=str(k)
    title='brow_'+s
    selected=[q for q in p if q==title or (GUIDE.fullmatch(q) and q.startswith(title+'_'))]
    if not selected:return
    path=deepcopy(face['eyebrow'][key])
    pts=[local(M,p[q],lambda x,z:skin(x,z)-.34) for q in selected]
    pts=_ordered(pts,title)
    if len(pts)>=3:
        a,b=pts[0][0],pts[-1][0]
        if b-a<2.:raise ValueError('Spread the brow arc over the complete visible eyebrow')
        # Include short tapers while preserving all measured control points.
        path=[]
        for j,(x,z) in enumerate(pts):
            t=(x-a)/(b-a) if k<0 else (b-x)/(b-a)
            height=.042 if j in (0,len(pts)-1) else (.39+1.44*sqrt(t))*face.get('brow_scale',1.)
            path.append([x,z,height])
        if len(path)==3:
            for j in (1,0):
                a,b=path[j],path[j+1]
                path.insert(j+1,[(a[0]+b[0])/2,(a[1]+b[1])/2,1.12])
    else:
        if len(pts)==1:
            a=max(path,key=lambda q:q[1])
            dx,dz=pts[0][0]-a[0],pts[0][1]-a[1]
            path=[[x+dx,z+dz,w] for x,z,w in path]
        else:
            x0,z0,_=path[0];x1,z1,_=path[-1]
            (u,v),(w,t)=pts
            path=[[u+(x-x0)/(x1-x0)*(w-u),z+(v-z0)+(x-x0)/(x1-x0)*(t-z1-v+z0),r] for x,z,r in path]
    face['eyebrow'][key]=[[round(v,6) for v in row] for row in path]

def _mouth(face,M,p,skin):
    a,b,w,r,t,d=face['lip']
    def pos(name):return local(M,p[name],lambda x,z:skin(x,z)-.21)
    x0,z0=pos('corner_l') if 'corner_l' in p else (a-w,b+r-t-d)
    x1,z1=pos('corner_r') if 'corner_r' in p else (a+w,b+r+t+d)
    w=(x1-x0)*.5
    if w<=.1:raise ValueError('Verify lip corner order')
    a=(x0+x1)*.5
    t=(z1-z0)*.5-d
    if 'mouth' in p:
        mx,mz=pos('mouth')
        u=clamp((mx-a)/w,-.87,.87)
        r=clamp(((z1+z0)*.5+t*u+d*u**3-mz)/(1.-u*u),-9.,9.)
    b=(z1+z0)*.5-r
    face['lip']=[round(v,6) for v in (a,b,w,r,t,d)]

def fit(design,measure,M,areas=AREAS,*,skin=draft_depth,lens=None,exact=False,jaw=None):
    p=inspect_marks(measure)
    face=deepcopy(design['face'])
    notes=[]
    if measure.get('face_mode')=='manual':return face,['Manual facial sculpture']
    for k,s,tag in SIDES:
        _eye(face,M,p,k,s,skin,lens,areas,exact,notes)
        if 'brows' in areas:_brow(face,M,p,k,s,skin)
    if 'nose' in areas and 'nose' in p:
        nx,nz=local(M,p['nose'],skin if exact else lambda x,z:-68.)
        face['nose'][:2]=[round(clamp(nx,-12.,12.),6),round(clamp(nz,15.,41.),6)]
    if 'mouth' in areas and any(q in p for q in ('corner_l','corner_r')):
        _mouth(face,M,p,skin)
    if 'jaw' in areas and jaw:
        face['jaw_lifts']=jaw
    return face,notes

def initial(design,measure,unit):
    p=inspect_marks(measure)
    if measure.get('face_mode')=='manual':return design
    # Older projects with just eye centres continue using the original scaffold.
    if not any(k in p for k in ('left_outer','left_inner','right_outer','right_inner','brow_l','brow_r',
               'corner_l','corner_r','iris_l_edge','iris_r_edge','iris_l_full','iris_r_full')) and not any(GUIDE.fullmatch(q) for q in p):
        return design
    M=approximate(design,measure,unit)
    # A tilted chin is not the horizontal origin of the eye plane. Register the two
    # measured eye centres together before measuring widths. No facial symmetry is imposed.
    face=design['face']
    height=sum(v[5]-(v[8]-v[7])*.48 for v in face['gaze'].values())*.5
    target=(p['eye_l'][0]+p['eye_r'][0])*.5
    shift=clamp((target-project(M,0.,-54.,height)[0])*unit*design['head_scale'][0],-10.,10.)
    face['org'][0]+=shift
    face['neck_x']+=shift*.67
    M=approximate(design,measure,unit)
    face,notes=fit(design,measure,M)
    design['face']=face
    if notes:design['fit_notes']=notes
    return design
