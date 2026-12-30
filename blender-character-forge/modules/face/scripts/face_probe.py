"""Read evaluated meshes through the saved orthographic front camera, in source pixels."""
import hashlib
from math import dist
from types import SimpleNamespace
from copy import deepcopy
from pathlib import Path
import sys
sys.dont_write_bytecode=True
_script=Path(__file__).resolve()
sys.path[:0]=[str(_script.parents[3]/'scripts'),str(_script.parent)]
import bpy
import numpy as np
import project_io as io
import studio_utils as st
import face_targets as ft

def rounded(v):
    return np.asarray(v,dtype=float).round(4).tolist()

def camera_frame(j,plan):
    m=j.data['measure']
    px=(m['bottom']-m['top'])/j.height
    tx,_,tz=plan['target']
    h=plan['span']*px
    w=h*plan['aspect'][0]/plan['aspect'][1]
    return [m['axis_x']+tx*px-.5*w,m['bottom']-tz*px-.5*h,w,h]

def blockers(scene,cam,m):
    """First visible surface at the projected point and four neighbours, orthographic only."""
    from mathutils import Vector
    from collections import Counter
    if not m.auto or not m.rows:return {}
    mask=m.members.get('Features | proportion')
    if not mask:return {}
    basis=cam.matrix_world.to_quaternion()
    aim=basis@Vector((0.,0.,-1.))
    pos=cam.matrix_world.translation
    dx,dy=(Vector(t) for t in np.linalg.pinv(m.P[:,:3]).T)
    u0,v0=m.P[:,:3]@np.asarray(pos)+m.P[:,3]
    origin=pos-dx*float(u0)-dy*float(v0)
    radius=.0074*m.sep
    external={}
    for ob in m.members.values():
        if ob.type not in ('MESH','CURVE','SURFACE','FONT') or ob.hide_render:continue
        par=ob
        while par and par!=mask:par=par.parent
        if not par:external[ob.name]=True
    covered={}
    for k,row in m.rows.items():
        if row['region']=='jaw':continue
        buckets=Counter()
        u,v=row['actual']
        center=origin+dx*u+dy*v
        for a,b in ((0,0),(-1,0),(1,0),(0,-1),(0,1)):
            hit,_,_,_,ob,_=scene.ray_cast(m.dg,center+radius*(dx*a+dy*b),aim,distance=cam.data.clip_end)
            if hit and ob.name in external:buckets[ob.name]+=1
        if sum(buckets.values())>=3:
            covered[k]=dict(surface=buckets.most_common(1)[0][0],hits=sum(buckets.values()))
    return covered

class Measure:
    def __init__(self,j,scene,asset,cam,plan):
        self.scene=scene
        self.cam=cam
        self.j=j
        self.d=j.data['design']
        self.p=ft.inspect_marks(j.data['measure'])
        self.frame=camera_frame(j,plan)
        self.rows={}
        self.coords={}
        self.parts={}
        self.traces={}
        self.cover={}
        self.avail=[]
        self.sep=max(1.,dist(self.p['eye_l'],self.p['eye_r']))
        self.group={}
        self.detail={}
        self.members={ob.name:ob for ob in asset.all_objects}
        self.auto=(io.face_mode(j.data)=='auto' and cam.data.type=='ORTHO' and
                   'Features | proportion' in self.members and 'Head | tilt' in self.members)
        self.dg=bpy.context.evaluated_depsgraph_get()
        if not self.auto:return
        x,y,w,h=self.frame
        a,b=plan['aspect']
        C=np.array(cam.calc_matrix_camera(self.dg,x=int(800*a),y=int(800*b),scale_x=1.,scale_y=1.) @ cam.matrix_world.normalized().inverted())
        self.P=C[:2,:]*np.array([[w*.5],[-h*.5]])
        self.P[:,3]+=[x+w*.5,y+h*.5]
        self.M=None
        mask=self.members.get("Features | proportion")
        if mask:self.M=self.P@np.array(mask.matrix_world)

    def mesh(self,name,group,*,detail=False):
        if name not in self.members:return None
        ob=self.members[name].evaluated_get(self.dg)
        if ob.hide_render or ob.type not in (('MESH','CURVE') if detail else ('MESH',)):return None
        mesh=ob.to_mesh()
        try:
            co=np.empty((len(mesh.vertices),3),'f')
            mesh.vertices.foreach_get('co',co.ravel())
        finally:
            ob.to_mesh_clear()
        if len(co)<2:return None
        proj=self.P@np.array(ob.matrix_world)
        self.coords[name]=co
        uv=co@proj[:,:3].T+proj[:,3]
        # Local shape and projected outline are separate. A global rescale must not count as new eyelids.
        hashes=self.detail if detail else self.group
        hashes.setdefault(group,[]).append((name,hashlib.sha256(co.tobytes()).hexdigest()))
        self.parts[name]=uv
        return uv

    def mark(self,key,actual,part,*,vertical=False):
        if key not in self.p:return
        xy=self.p[key]
        delta=np.asarray(actual)-xy
        err=float(abs(delta[1]) if vertical else np.linalg.norm(delta))
        threshold=max(1.5,.046*self.sep) if part=='jaw' else max(1.15,.032*self.sep)
        self.rows[key]=dict(region=part,target=xy,actual=rounded(actual),delta=rounded(delta),
                            error=round(err,3),tolerance=round(threshold,3),axis='y' if vertical else 'xy',
                            flag=bool(err>threshold))

    def trace(self,key,points):
        self.traces[key]=rounded(points)

    def sample(self,k,s,tag):
        name='eye_'+s
        suffix='.R' if k<0 else '.L'
        white=self.mesh('Sclera'+suffix,name)
        self.mesh('Upper arc'+suffix,name)
        self.mesh('Lid'+suffix,name)
        self.mesh('Waterline'+suffix,name)
        self.mesh('Outer lashes'+suffix,name,detail=True)
        self.mesh('Brow filaments'+suffix,'brows',detail=True)
        self.mesh('Nostril'+suffix,'mouth',detail=True)
        if white is not None:
            self.mark(name,(white.min(0)+white.max(0))/2,name)
            if len(white)==109*45:
                block=white.reshape(45,109,2)
                a,b=ft.names(k)
                self.mark(a,block[22,0],name)
                self.mark(b,block[22,-1],name)
                lo,hi=block[0],block[-1]
                self.trace('upper_'+s,hi)
                self.trace('lower_'+s,lo)
                self.avail.append(name)
                for key,xy in self.p.items():
                    m=ft.GUIDE.fullmatch(key)
                    if m and m[2]==s and m[1] in ('upper','lower'):
                        tr=hi if m[1]=='upper' else lo
                        self.mark(key,on_line(tr,xy[0],m[1]=='lower'),name)
        pupil=self.mesh('Pupil'+suffix,name)
        if pupil is not None:self.mark('iris_'+s,(pupil.max(0)+pupil.min(0))*.5,name)
        iri=self.mesh('Iris'+suffix,name)
        if iri is not None and len(iri)==114*49:
            iris=iri.reshape(49,114,2)
            self.trace('iris_'+s,np.vstack((iris[0],iris[-1,::-1],iris[0,0])))
            g=self.d.get('face',{}).get('gaze',{}).get(str(k))
            if g and len(g)>=5 and g[4]>0:
                co=self.coords['Iris'+suffix].reshape(49,114,3)
                a=abs(co[0,:,0]-g[2]).argmin()
                visible=float(co[-1,a,2]-co[0,a,2])
                self.cover[s]=round(max(0.,min(1.,visible/(2*g[4]))),4)
        brow=self.mesh('Tilted brow'+suffix,'brows')
        if brow is not None and len(brow)%18==0:
            path=brow.reshape(-1,18,2).mean(axis=1)
            self.trace('brow_'+s,path)
            for key,xy in self.p.items():
                if key=='brow_'+s or (key.startswith('brow_'+s+'_') and ft.GUIDE.fullmatch(key)):
                    self.mark(key,on_line(path,xy[0]),'brows')
            self.avail.append('brow_'+s)

    def mouth(self):
        lip=self.mesh('Lip crease','mouth')
        if lip is None:return
        if len(lip)%12==0 and len(lip)>=36:
            path=lip.reshape(-1,12,2).mean(1)
            self.trace('lip',path)
            if 'mouth' in self.p:self.mark('mouth',on_line(path,self.p['mouth'][0]),'mouth')
        else:
            path=lip
        for name,t in [('corner_l',np.argmin(path[:,0])),('corner_r',np.argmax(path[:,0]))]:
            self.mark(name,path[t],'mouth')
        self.avail.append('mouth')

    def jaw(self):
        name='Face • '+self.j.name
        uv=self.mesh(name,'jaw')
        self.jaw_pairs=[]
        if uv is None:return
        self.avail.append('jaw')
        co=self.coords[name]
        nose=self.d.get('face',{}).get('nose')
        if nose and 'nose' in self.p:
            metric=(co[:,0]-nose[0])**2+(co[:,2]-nose[1])**2
            metric[co[:,1]>0]=np.inf
            i=metric.argmin()
            if metric[i]<1.:self.mark('nose',uv[i],'mouth')
        candidates=(co[:,2]<28.)&(co[:,1]<30)
        if not candidates.any():return
        uv,co=uv[candidates],co[candidates]
        def point(x):
            q=np.nonzero(abs(uv[:,0]-x)<=max(.09,.0035*self.sep))[0]
            if not len(q):return None
            i=q[(uv[q,1]-.3*abs(uv[q,0]-x)).argmax()]
            return uv[i],co[i]
        for key,xy in self.p.items():
            if key!='chin' and not ft.JAW.fullmatch(key):continue
            pair=point(xy[0])
            if pair is not None:
                cur,v=pair
                self.mark(key,cur,'jaw',vertical=True)
                self.jaw_pairs.append((key,v,cur[1]-xy[1]))
        l,r=uv[:,0].min(),uv[:,0].max()
        self.trace('jaw',[q[0] for t in np.linspace(l,r,121) if (q:=point(t)) is not None])

    def summary(self):
        if self.auto:
            for k,s,t in ft.SIDES:self.sample(k,s,t)
            self.mouth()
            self.jaw()
        regions={g:io.fingerprint(parts) for g,parts in self.group.items()}
        anchors={k:v for k,v in self.p.items() if k in ('left_outer','left_inner','right_inner','right_outer',
            'eye_l','eye_r','iris_l','iris_r','brow_l','brow_r','corner_l','corner_r','nose','mouth','chin')
            or ft.GUIDE.fullmatch(k) or ft.JAW.fullmatch(k)}
        projected=bool(self.auto and self.avail)
        signals=ft.unmeasured(anchors,self.rows) if projected else []
        covered=blockers(self.scene,self.cam,self)
        return dict(version=3,method='projected' if projected else 'visual',landmarks=anchors,
                    detail_hashes={g:io.fingerprint(parts) for g,parts in self.detail.items()},
                    occlusion_checked=bool(self.auto and self.rows and 'Features | proportion' in self.members),occluded=covered,
                    frame=self.frame,available=self.avail,rows=self.rows,curves=self.traces,iris_open=self.cover,
                    fingerprints=regions,flags=[k for k,row in self.rows.items() if row['flag']],unmeasured=signals)

    def jaw_proposal(self):
        if len(self.jaw_pairs)<3 or self.M is None:return None
        gain=-self.M[1,2]
        if gain<=0:return None
        old=self.d['face'].get('jaw_lifts')
        prev=ft.curves.ShapeCurve(old) if old else lambda x:0.
        # Solve a smooth section displacement with curvature regularisation. Limit high-frequency noise
        # from teeth, sideburns and the neck behind the visible inferior contour.
        axis=np.arange(-54.,55.,6.)
        xs=np.array([v[0] for _,v,e in self.jaw_pairs])
        beta=np.array([ft.curves.jaw_weight(*v) for _,v,_ in self.jaw_pairs])
        if np.count_nonzero(beta>.15)<3:return None
        y=np.array([e/gain for _,_,e in self.jaw_pairs])
        B=np.maximum(0,1.-abs(xs[:,None]-axis)/6.)*beta[:,None]
        penalty=np.diff(np.eye(len(axis)),axis=0,n=2)*.94
        mat=np.vstack([B,penalty,np.eye(len(axis))*.064])
        delta=np.linalg.lstsq(mat,np.r_[y,np.zeros(len(mat)-len(y))],rcond=None)[0]
        # Dampen extrapolation at the two hidden extremities. Never let a single landmark
        # create a ledge or push the surface across the unmodified mouth plane.
        for ii in (range(1,len(axis)),range(len(axis)-2,-1,-1)):
            for i in ii:
                j=i-ii.step
                if abs(axis[i])>abs(axis[j]) and (axis[i]<xs.min() or axis[i]>xs.max()):
                    delta[i]=np.clip(delta[i],delta[j]-.68,delta[j]+.68)
        return [[float(t),round(float(np.clip(prev(t)+.96*u,-8.85,8.85)),5)] for t,u in zip(axis,delta)]

def on_line(points,x,lower=False):
    a,b=points[:-1],points[1:]
    ids=np.nonzero((a[:,0]-x)*(b[:,0]-x)<=0)[0]
    if len(ids):
        den=b[ids,0]-a[ids,0]
        t=np.divide(x-a[ids,0],den,out=np.zeros_like(den),where=abs(den)>1e-8)
        yy=a[ids,1]+t*(b[ids,1]-a[ids,1])
        return np.array([x,yy.max() if lower else yy.min()])
    return points[abs(points[:,0]-x).argmin()]

def portrait_window(pts):
    a,b=pts['eye_l'],pts['eye_r']
    d=dist(a,b)
    mid=.5*(a[1]+b[1])
    cx=(a[0]+b[0])*.5
    bottom=pts.get('chin',[cx,mid+.88*d])[1]
    span=max(2.75*d,2.42*(bottom-mid),2.)
    return [cx-.5*span,mid-.54*span,span,span]

def strong_views(ctx,plan):
    """Frame the measured areas using the front camera axes. Do not synthesize facial geometry."""
    from math import sin,cos,radians
    from mathutils import Vector
    m=ctx.measure
    pts=m["points"]
    a,b=pts["eye_l"],pts["eye_r"]
    d=dist(a,b)
    st.need(d>0,"Mark two distinct visible eye centres or choose a custom close-up.")
    px=ctx.height/(m["bottom"]-m["top"])
    f=plan["front"]
    az,el=radians(f["az"]),radians(f["el"])
    basis=Vector((-sin(az)*cos(el),cos(az)*cos(el),-sin(el))).to_track_quat("-Z","Y")
    target=Vector(f["target"])
    taken={name.casefold() for name in plan}
    def crop(key,cx,cy,height,aspect):
        if key in taken:return
        x=(cx-m["axis_x"])*px-target.x
        z=(m["bottom"]-cy)*px-target.z
        aim=target+basis@Vector((x,z,0.))
        plan[key]=dict(f,target=list(aim),span=height*px,aspect=aspect,stand_off=f["span"]*5)
    x,y,w,h=portrait_window(pts)
    crop("portrait",x+w*.5,y+h*.5,h*1.16,[1,1])
    crop("eyes",(a[0]+b[0])*.5,(a[1]+b[1])*.5,max(1.2*d,abs(b[1]-a[1])+.85*d,2.),[2,1])

def analyze(j,scene,asset,cam,plan):
    pts=j.data['measure']['points']
    if not {'eye_l','eye_r'}<=pts.keys():return None
    r=Measure(j,scene,asset,cam,plan).summary()
    r['window']=portrait_window(pts)
    return r

def render_preview(scene,cams,plan,folder,stem,keys,size,samples,evidence):
    # The same front rays at higher pixel density. Never modify the saved master or camera plan.
    if not evidence or cams['front'].data.type!='ORTHO' or 'facecrop' in cams:
        return st.render_views(scene,cams,plan,folder,stem,keys,size=size,samples=samples)
    from mathutils import Vector
    x,y,w,h=evidence['frame']
    a,b,width,height=evidence['window']
    q=plan['front'].copy()
    basis=cams['front'].matrix_world.to_quaternion()
    offset=Vector((a+width*.5-x-w*.5,y+h*.5-b-height*.5,0))*float(q['span']/h)
    q.update(aspect=[1,1],target=list(Vector(q['target'])+basis@offset),span=q['span']*height/h)
    tmp=st.camera(scene.collection,'facecrop',q)
    try:
        return st.render_views(scene,{**cams,'facecrop':tmp},{**plan,'facecrop':q},folder,stem,
                               [*keys,'facecrop'],size=size,samples=samples)
    finally:
        scene.camera=cams['front']
        bpy.data.objects.remove(tmp,do_unlink=True)

def head_adjustment(measure,evidence):
    """A shared offset from the hair envelope belongs to the silhouette, not to the jaw."""
    rows=evidence['rows']
    core=[rows[key]['delta'][1] for key in ('eye_l','eye_r','iris_l','iris_r','nose','corner_l','corner_r','chin') if key in rows]
    if len(core)<4:return 1.
    dy=float(np.median(core))
    if abs(dy)<max(2.,measure.sep*.085) or sum(v*dy>0 for v in core)<.75*len(core):return 1.
    head=measure.members.get('Head | tilt')
    if not head:return 1.
    m=measure.j.data['measure']
    t=float(head.matrix_world.translation.z)/measure.j.height
    if not .25<t<.935:return 1.
    # When crown and soles define total height, the head's apparent height is 1-t.
    # Use bounded, uniform rescaling. A second build measures rather than assumes the result.
    goal=ft.clamp(t+dy/(m['bottom']-m['top']),.25,.94)
    return ft.clamp(t*(1.-goal)/(goal*(1.-t)),.88,1.12)

def propose(j,areas,target,align=False):
    from render_job import load_build
    st.no_gui()
    old=io.reviewed(j)
    build=load_build(j.entry)
    ctx=io.context(j)
    original=deepcopy(ctx.design['face'])
    sc,asset,cams,rec=st.stage_character(build,ctx,'clay',locked=old[0][1] if old else None,device='cpu',samples=4)
    measure=Measure(j,sc,asset,cams['front'],rec['plan']['front'])
    evidence=measure.summary()
    first=evidence
    scale0=list(ctx.design['head_scale'])
    suggested=head_adjustment(measure,evidence)
    factor=suggested if align else 1.
    if abs(factor-1.)>.0001:
        ctx=io.context(j)
        ctx.design=deepcopy(ctx.design)
        ctx.design['head_scale']=[round(v*factor,7) for v in scale0]
        sc,asset,cams,rec=st.stage_character(build,ctx,'clay',locked=old[0][1] if old else None,device='cpu',samples=4)
        measure=Measure(j,sc,asset,cams['front'],rec['plan']['front'])
        evidence=measure.summary()
    io.need(measure.auto and measure.M is not None and len(measure.avail)>=4,
            'Face fitting needs an atelier mask and open eyes. Use visual review for custom or occluded geometry.')
    f=sys.modules.get('features')
    io.need(f and hasattr(f,'Glance') and hasattr(f,'Cheeks') and
            Path(f.__file__).resolve().parent==j.entry.parent,'Use the trusted project-local atelier face module')
    options=deepcopy(original)
    options['gaze']={int(a):b for a,b in options['gaze'].items()}
    skin=f.Cheeks(SimpleNamespace(user=options))
    eyes={k:f.Glance(skin,k) for k in (-1,1)}
    face,notes=ft.fit(ctx.design,j.data['measure'],measure.M,areas,skin=skin.skin,
                       lens=lambda k,x,z:eyes[k].lens(x,z),exact=True,jaw=measure.jaw_proposal() if 'jaw' in areas else None)
    io.need(all(abs(v[0])+v[1]<52.5 and 3.0<v[1]<27 for v in face['gaze'].values()),
            'The eye opening would leave the mask. Adjust head orientation before fitting.')
    for k in (-1,1):
        g=face['gaze'][str(k)]
        model=ft.curves.Eyelids(g,k,face.get('eye_knots',{}).get(str(k),{}))
        a,b=model.at(ft.clamp((g[2]-g[0])/g[1],-1.,1.))
        io.need(a>g[3]>b and 0<g[4]<g[1],'A pupil would leave the new opening. Fit eyes and iris together.')
    if abs(suggested-1.)>.0001 and not align:
        notes.append('Common vertical offset. Inspect framing and crown/ground heights before changing local features. If the full head is editable, compare a new --align-head proposal.')
    if first['unmeasured']:
        notes.append('Check missing marks visually: '+', '.join(first['unmeasured']))
    if first.get('occluded'):
        notes.append('Potential occlusion, compare the visible contour: '+', '.join(sorted(first['occluded'])))
    data=dict(original=original,face=face,notes=notes,before=first,original_head_scale=scale0,estimated_head_factor=suggested,
              head_scale=ctx.design['head_scale'],
              fields=[k for k in face.keys()|original.keys() if face.get(k)!=original.get(k)])
    if scale0!=data['head_scale']:
        data['fields'].append('head_scale')
        data['aligned']=evidence
    if 'jaw_lifts' in face and max(abs(dz) for _,dz in face['jaw_lifts'])>=8.84:
        notes.append('Jaw travel limit reached. Check whole head registration and lower facial curvature.')
    data['fields'].sort()
    io.write(target,data)
    for note in notes:print("FACEFIT NOTE",note)
    print("FACEFIT",j.name,data['fields'],len(evidence['rows']),'samples before fitting',flush=True)

if __name__=='__main__':
    path,areas,dst,align=sys.argv[sys.argv.index('--')+1:]
    propose(io.resolve_job(Path(path),check=True),areas.split(','),Path(dst),align=='align')
