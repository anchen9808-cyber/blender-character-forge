"""An editable local pattern in its own coordinate frame. The root attaches to the job layout."""
from math import *
import bpy,bmesh,random,numpy as np,math,hashlib,struct
from mathutils import Vector as V, Matrix as Mat, Quaternion as Quat, Euler
from pattern_color import guide_pigment,pattern_swatch

def assemble(piece,stage='all'):
    U=1./460
    scene=bpy.context.scene
    clothmats=[];darkmats=[];hardmats=[];hairmats=[]
    groom=rng=R=None
    def report(*values):pass
    def group(label,parent=None):
        c=bpy.data.collections.new(label)
        (parent or scene.collection).children.link(c)
        return c
    asset=piece.s.asset
    ct=base=group('00   Pattern • spikes',asset)
    unit=V((0,0,1));X=V((1,0,0));Y=V((0,1,0));Z=unit
    def co(p):return V((p[0],-p[1],p[2]))
    def norm(p):return V(p).normalized()
    def clamp(t,a=0.,b=1.):return a if t<a else b if t>b else t
    def blend(a,b,f):return (1-f)*a+f*b
    def cmix(a,b,f):return tuple(blend(c,d,f) for c,d in zip(a,b))
    def smooth(t):
        x=clamp(t);return x*x*(3-2*x)
    def step(a,b,t):return smooth((t-a)/(b-a))
    def g(t):return exp(-t*t)
    def bell(x,y,dx,dy):return exp(-(x/dx)**2-(y/dy)**2)
    def sp(t,e):return copysign(abs(t)**e,t)
    def ad(t):return (t+pi)%tau-pi
    def radians3(angles):return Euler(tuple(map(radians,angles)),'XYZ')
    def sign(x):return -1 if x<0 else 1
    def to_color(s):
        if isinstance(s,str):
            s=s.strip('#')
            def lin(k):return k/12.92 if k<=.04045 else ((k+.055)/1.055)**2.4
            return tuple(lin(c/255) for c in bytes.fromhex(s))
        if isinstance(s,(int,float)):return (s,s,s)
        return tuple(s[:3])
    def material(label,c,rough=.56,metal=0.,coat=0.,colors=False,spec=.35,sheen=0.0):
        c=pattern_swatch(piece,label,c)
        m=bpy.data.materials.new(label)
        if not m.use_nodes:m.use_nodes=True
        m['forge_painted']=True
        m['clay_role']=('hair' if label.startswith(('发根','发束','发丝')) else 'body' if label.startswith(('手臂','手指','耳机','衬衫')) else 'satin' if metal>.1 else 'fabric')
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.location=(45,120)
        next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL').location=(375,120)
        col=(*to_color(c),1.)
        for k,v in [('Base Color',col),('Roughness',rough),('Metallic',metal),('Coat Weight',coat),('Coat Roughness',.22),('Specular IOR Level',spec),('Sheen Weight',sheen)]:
            p.inputs[k].default_value=v
        m.diffuse_color=col;m.roughness=rough;m.metallic=metal
        if colors:
            nd=m.node_tree.nodes.new('ShaderNodeVertexColor');nd.layer_name='Tint';nd.location=(-415,290)
            m.node_tree.links.new(nd.outputs[0],p.inputs['Base Color'])
        return m
    def obj(name,data=None,par=None,pos=(0,0,0),q=None):
        o=bpy.data.objects.new(name,data)
        ct.objects.link(o)
        if par is not None:o.parent=par
        o.location=co(pos)*U
        if q is not None:o.rotation_euler=q.to_euler() if hasattr(q,'to_euler') else radians3(q)
        return o
    def node(name,par=None,pos=(0,0,0),q=None,size=10):
        o=obj(name,None,par,pos,q)
        o.empty_display_size=size*U;o.empty_display_type='PLAIN_AXES'
        return o
    root=node('Pattern | spikes',piece.s.root,size=18)
    head=node('Groom | mount',root,(-9.48,.38,367.24),(8.14,-18.56,-2.45),32)
    def paint(o,col):
        me=o.data
        ca=me.color_attributes.new('Tint','FLOAT_COLOR','POINT')
        a=np.ones((len(col),4),dtype='f')
        a[:,:3]=np.asarray(col,dtype='f')[:,:3]
        assert len(ca.data)==len(a)
        ca.data.foreach_set('color',a.ravel())
        me.color_attributes.active_color=ca
        me.color_attributes.render_color_index=0
        me.update()
    def roundover(o,b,seg=3,threshold=28):
        m=o.modifiers.new('圆角    /    Edge roll','BEVEL')
        m.width=b*U;m.segments=seg;m.limit_method='ANGLE';m.angle_limit=radians(threshold);m.harden_normals=True
        m=o.modifiers.new('加权法线    /    Weighted normals','WEIGHTED_NORMAL');m.keep_sharp=True
        return o
    def shell(o,t,offs=-1):
        md=o.modifiers.new('厚度    /    Lining','SOLIDIFY')
        md.thickness=t*U;md.offset=offs;md.use_even_offset=True
        return o
    def subd(o,lv=1):
        md=o.modifiers.new('曲面    /    Catmull-Clark','SUBSURF')
        md.levels=lv;md.render_levels=lv
        return o
    def mesh(name,verts,faces,mat,par=None,pos=(0,0,0),q=None,col=None,calc=True,sub=0,bev=0,flat=False):
        me=bpy.data.meshes.new(name)
        me.from_pydata([(U*x,-U*y,U*z) for x,y,z in verts],[],faces)
        if calc:
            bm=bmesh.new();bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            bm.to_mesh(me);bm.free()
        o=obj(name,me,par or root,pos,q)
        me.materials.append(mat)
        if not flat:me.shade_smooth()
        if col is not None:paint(o,col)
        if sub:subd(o,sub)
        if bev:roundover(o,bev)
        me.update()
        return o
    def grid(n,m,cx=False,cy=False,end=False):
        fac=[]
        for j in range(m if cy else m-1):
            a,b=n*j,n*((j+1)%m)
            fac.extend((a+i,a+(i+1)%n,b+(i+1)%n,b+i) for i in range(n if cx else n-1))
        if end and cx and not cy:fac.extend((tuple(range(n-1,-1,-1)),tuple(range((m-1)*n,m*n))))
        return fac
    def flatten(rows):return [p for row in rows for p in row]
    def rings(name,rows,mat,par=None,caps=True,cy=False,**kw):
        return mesh(name,flatten(rows),grid(len(rows[0]),len(rows),True,cy,caps),mat,par,**kw)
    def loop(n,func):return [func(i*tau/n) for i in range(n)]
    def rgbScale(c,k):return (c[0]*k,c[1]*k,c[2]*k)
    def orb(name,pos,rad,mat,par=None,q=None,n=24,m=14,e=1.,d=1.,**kw):
        a,b,c=rad if hasattr(rad,'__len__') else (rad,rad,rad)
        verts=[(0,0,-c)]
        for j in range(1,m):
            u=pi*(j/m-.5);f=sp(cos(u),e)
            verts+=loop(n,lambda t:(a*f*sp(sin(t),d),b*f*sp(cos(t),d),c*sp(sin(u),e)))
        top=len(verts);verts.append((0,0,c))
        faces=[tuple(k+1 for k in face) for face in grid(n,m-1,True)]
        faces.extend((0,1+(j+1)%n,1+j) for j in range(n))
        faces.extend((top,top-n+j,top-n+(j+1)%n) for j in range(n))
        return mesh(name,verts,faces,mat,par,pos,q,**kw)
    def box(name,pos,dims,r,mat,par=None,q=None):
        a,b,c=(x*.5 for x in dims)
        return mesh(name,[(x,y,z) for z in (-c,c) for x,y in [(-a,-b),(a,-b),(a,b),(-a,b)]],grid(4,2,True,False,True),mat,par,pos,q,bev=r)
    def spl(pts,t,closed=False):
        count=len(pts)
        x=(t%1)*count if closed else clamp(t)*(count-1)
        i=min(int(x),count-1 if closed else count-2);u=x-i
        a=pts[(i-1)%count if closed else max(i-1,0)]
        b=pts[i];c=pts[(i+1)%count]
        d=pts[(i+2)%count if closed else min(i+2,count-1)]
        return b+.5*u*((c-a)+u*((2*a-5*b+4*c-d)+u*(3*(b-c)+d-a)))
    def track(points,k=6,closed=False):
        pts=[V(p) for p in points];nn=(len(pts) if closed else len(pts)-1)*k
        return [spl(pts,i/nn,closed) for i in range(nn+(not closed))]
    def basis(direction,up=None):
        t=V(direction).normalized()
        if up is None or abs(norm(up).dot(t))>.9999:
            up=Z if abs(t.z)<.85 else Y
        u=(V(up)-t*t.dot(V(up))).normalized()
        return u,t.cross(u).normalized()
    def tube(name,points,r,mat,par=None,n=10,k=5,closed=False,up=None,stretch=1.,**kw):
        path=track(points,k,closed) if k else [V(p) for p in points]
        rows=[];prev=None
        for i,p in enumerate(path):
            t=i/(len(path)-int(not closed))
            tangent=(path[(i+1)%len(path) if closed else min(i+1,len(path)-1)]-path[i-1 if i or closed else 0]).normalized()
            a,b=basis(tangent,up if up is not None else prev)
            prev=a
            w=r(t) if callable(r) else spl(r,t,closed) if isinstance(r,(tuple,list)) else r
            rows.append(loop(n,lambda z:p+a*(w*stretch*cos(z))+b*(w*sin(z))))
        return rings(name,rows,mat,par,cy=closed,**kw)
    def ribbon(name,points,hw,ht,mat,par=None,up=(0,1,0),k=5,n=16,expo=.55,closed=False,**kw):
        path=track(points,k,closed) if k else [V(p) for p in points]
        rows=[]
        for i,p in enumerate(path):
            t=i/(len(path)-int(not closed))
            a,b=basis(path[(i+1)%len(path) if closed else min(i+1,len(path)-1)]-path[i-1 if i or closed else 0],up(t) if callable(up) else up)
            u=hw(t) if callable(hw) else hw
            v=ht(t) if callable(ht) else ht
            rows.append(loop(n,lambda z:p+a*(v*sp(cos(z),expo))+b*(u*sp(sin(z),expo))))
        return rings(name,rows,mat,par,cy=closed,**kw)
    def cycle(name,pos,normal,r,th,mat,par=None,n=32,m=9):
        a,b=basis(normal)
        if not hasattr(r,'__len__'):r=(r,r)
        p=V(pos)
        return tube(name,loop(n,lambda t:p+a*r[0]*sin(t)+b*r[1]*cos(t)),th,mat,par,m,0,True,up=normal)
    def peg(name,pos,normal,r,h,mat,par=None,bev=0,n=32):
        q=unit.rotation_difference(co(normal).normalized())
        return rings(name,[loop(n,lambda t:(r*cos(t),r*sin(t),z)) for z in (-h/2,h/2)],mat,par,pos=pos,q=q,bev=bev)
    class Profile:
        def __init__(self,points):
            self.rows=points;self.cs=[]
            for j in range(len(points)-1):
                a,b,c,d=(points[k] for k in (max(0,j-1),j,j+1,min(len(points)-1,j+2)))
                delta=c[0]-b[0]
                assert delta>0
                ks=[]
                for k in range(1,len(b)):
                    m=(c[k]-a[k])*delta/(c[0]-a[0]);n=(d[k]-b[k])*delta/(d[0]-b[0])
                    if (b[k]-a[k])*(c[k]-b[k])<=0 and a!=b:m=0
                    if (c[k]-b[k])*(d[k]-c[k])<=0 and c!=d:n=0
                    ks.append((b[k],m,3*(c[k]-b[k])-2*m-n,2*(b[k]-c[k])+m+n))
                self.cs.append((b[0],c[0],ks))
        def __call__(self,t):
            for a,b,ks in self.cs:
                if t<=b:break
            u=clamp((t-a)/(b-a))
            return tuple(A+u*(B+u*(C+D*u)) for A,B,C,D in ks)

    def dye(label,c,r=.7,**kw):return material(label,c,r,**kw)

    ct=hairgroup=group('03    深棕黑乱发    /    TOUSLED HAIR',asset)
    capmat=material('发根    /    Charcoal','150f10',.641,spec=.083)
    locks=material('发束    /    Sable','201417',.494,colors=True,spec=.197)
    fibrils=[dye('发丝    /    Fibre '+str(i+1),c,r,spec=k) for i,(c,r,k) in enumerate([
        ('170e10',.528,.177),('28191a',.492,.241),('472d28',.456,.259),('120c0b',.58,.164),('33211e',.49,.222)])]
    for ma in [locks,*fibrils]:
        ma.node_tree.nodes.get('Principled BSDF').inputs['Specular Tint'].default_value=(1.,.857,.792,1.)
    hairroot=node('发旋与发际    /    HAIR',head,size=24)
    def skullp(t,h,l=0):
        a=sin(t);b=cos(t)
        return V(((55.45+l)*cos(h)*a,(61.93+2.03*b+l)*cos(h)*b*(1+.125*a*a)+3.17,4.51+(59.62+l)*sin(h)))
    def lowerline(t):
        r=abs(ad(t))
        return .65-.74*step(.4,1.41,r)-1.106*step(1.32,2.43,r)+.062*sin(t*8)+.035*sin(t*5)
    scalprows=[]
    for j in range(41):
        def cap(t):
            q=lowerline(t)
            a=blend(q,1.569,j/40)
            p=skullp(t,a,2.95+.52*cos(t*12+3*j/40)-6.81*step(.13,0,j/40))
            # The smooth bedding lives just outside the cranium, below the three swept layers.
            # The old offset made this bedding protrude in front of the locks at the rear.
            d=step(1.32,2.05,abs(ad(t)))
            p.y-=.66*d*cos(a)
            p.y+=.37*d*sin(18*t+sin(5*a))*cos(a)**2
            if p.z<0 and cos(t)<0:
                p.x*=1+.06*step(0,-39,p.z)
                p.y-=.53*step(0,-36,p.z)
            # Tuck the varying hairline into the skull. A non-planar bottom polygon would
            # otherwise span the concavity between mastoid, neck and jaw when seen from below.
            v=j/40.
            arch=step(.59,1.22,abs(ad(t)))
            lower=step(-4,-28,p.z)
            side=step(1.24,1.55,abs(ad(t)))*step(2.36,1.93,abs(ad(t)))
            f=(.164+.402*arch+.16*lower)*step(.249+.058*arch+.061*side-.021*lower,.0,v)
            p=p.lerp(V((0.,18.,.4)),f)
            return p
        scalprows.append(loop(125,cap))
    # The closing face lies entirely inside the cranium.
    scalprows.insert(0,loop(125,lambda t:(12*sin(t),17+15*cos(t),0.)))
    rings('底发    /    Undercoat',scalprows,capmat,hairroot)
    # A swept volume per guide, a few separated locks, and tapered filaments.
    # All paths are in head space. The two-dimensional drawing axes are only used
    # when constructing the 3D centre lines, never as a texture or as a billboard.
    def hairSurface(m):
        tr=m.node_tree;link=tr.links.new;n=tr.nodes;p=n.get('Principled BSDF')
        d=n.new('ShaderNodeAttribute');d.attribute_name='GroomDirection'
        d.label='发丝切向'
        transform=n.new('ShaderNodeVectorTransform');transform.vector_type='VECTOR'
        transform.convert_from='OBJECT';transform.convert_to='WORLD'
        link(d.outputs['Vector'],transform.inputs[0]);link(transform.outputs[0],p.inputs['Tangent'])
        p.inputs['Anisotropic'].default_value=.654
        attr=n.new('ShaderNodeAttribute');attr.attribute_name='GroomUV'
        attr.label='沿发束排列的细丝'
        noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=35
        noise.inputs['Detail'].default_value=2.4;noise.inputs['Roughness'].default_value=.57
        link(attr.outputs['Vector'],noise.inputs[0])
        ramp=n.new('ShaderNodeMapRange');ramp.inputs[1].default_value=.21;ramp.inputs[2].default_value=.84
        ramp.inputs[3].default_value=.438;ramp.inputs[4].default_value=.618
        link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],p.inputs['Roughness'])
        blend1=n.new('ShaderNodeMixRGB');blend1.blend_type='MULTIPLY';blend1.inputs[0].default_value=.74
        link(p.inputs['Base Color'].links[0].from_socket,blend1.inputs[1]);link(noise.outputs[0],blend1.inputs[2])
        link(blend1.outputs[0],p.inputs['Base Color'])
        b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.161;b.inputs['Distance'].default_value=.00021
        link(noise.outputs[0],b.inputs['Height']);link(b.outputs[0],p.inputs['Normal'])
    hairSurface(locks)
    class Groom:
        def __init__(self,label):
            self.label=label;self.v=[];self.f=[];self.col=[];self.line=[];self.u=[];self.d=[];self.n=0
            self.seed=3652+len(hairgroup.objects)*93
        def finish(self):
            if self.v:
                o=mesh(self.label,self.v,self.f,locks,hairroot,col=self.col,calc=False)
                for name,data in [('GroomDirection',self.d),('GroomUV',self.u)]:
                    at=o.data.attributes.new(name,'FLOAT_VECTOR','POINT')
                    at.data.foreach_set('vector',np.asarray(data,dtype='f').ravel())
            else:o=hairroot
            o['发束数']=self.n
            o['发丝数']=len(self.line)
            if piece.d.get('locks_only',False):return
            for k,ma in enumerate(fibrils):
                batch=[(p,r) for j,p,r in self.line if j==k]
                if not batch:continue
                cr=bpy.data.curves.new(self.label+'    /    '+str(k+1),'CURVE')
                cr.dimensions='3D';cr.resolution_u=1;cr.bevel_depth=.123*U;cr.bevel_resolution=0;cr.use_fill_caps=True
                cr.twist_mode='MINIMUM';cr.materials.append(ma)
                for xyz,rad in batch:
                    st=cr.splines.new('POLY');st.points.add(len(xyz)-1)
                    st.points.foreach_set('co',np.asarray([(U*x,-U*y,U*z,1.) for x,y,z in xyz],dtype='f').ravel())
                    st.points.foreach_set('radius',np.asarray(rad,dtype='f'))
                obj('细发    /    '+self.label+' · '+str(k+1),cr,hairroot)['类型']='细发'
    def knot(path,n):
        # Chord lengths control interpolation on guide points of unequal spacing.
        pp=[V(p) for p in path]
        lengths=[0]
        for a,b in zip(pp,pp[1:]):lengths.append(lengths[-1]+max(.01,(b-a).length)**.82)
        ts=[0]+lengths[1:]
        tan=[]
        for i,p in enumerate(pp):
            a=max(0,i-1);b=min(len(pp)-1,i+1)
            tan.append((pp[b]-pp[a])/(ts[b]-ts[a]))
        result=[];k=0
        for j in range(n+1):
            f=ts[-1]*j/n
            while k<len(pp)-2 and f>ts[k+1]:k+=1
            delta=ts[k+1]-ts[k];t=(f-ts[k])/delta
            result.append(pp[k]*(1.-smooth(t))+pp[k+1]*smooth(t)+delta*t*(1-t)*((1-t)*tan[k]-t*tan[k+1]))
        return result
    def anchor_root(points):
        # Bury the root without pulling the ends of finer wisps down with it.
        center=V((0.,2.,4.))
        def dive(v):
            x,y,z=v-center
            r=max(1.,sqrt((x/54.9)**2+(y/61.7)**2+(z/59.1)**2))
            return (center-v)*(1.-1./r)
        pull=dive(points[0])
        return [v+pull*step(.33,0,i/(len(points)-1)) for i,v in enumerate(points)]
    def emit(path,w,h,orientation,twist,amount,layer=0,tone=None,breed=1.,wind=1.,taper=.91):
        j0=groom.n;groom.n+=1
        rg=random.Random(piece.d["seed"]+3545+groom.seed+1327*j0)
        R=rg.uniform
        radius=1.
        n=(32 if w>6 else 26) if not layer else (21 if w>2.5 else 16)
        m=(30 if w>7 else 22) if not layer else (13 if w>2.5 else 9)
        kind=int(groom.label[:2])
        if kind==21:
            w*=.74;h*=.76;taper*=1.25
        if kind in (12,13,14):
            w*=.425 if kind==13 else .71
            h*=.543 if kind==13 else .75
            taper*=1.29
        if kind==8:
            w*=.787;h*=.81;taper*=1.31
        if kind in (5,6):w*=.923;taper*=1.21
        if kind in (9,10,11):
            w*=.797;h*=.807
        points=anchor_root([fit_envelope(kind,v) for v in knot(path,n)])
        # Continuous frames prevent a bundle from flipping over on a bend.
        for j in range(7 if kind in (11,13,14,21,22) else 3 if kind>=27 else 2):
            points=[points[0]]+[(points[i-1]+points[i]*2+points[i+1])*.25 for i in range(1,len(points)-1)]+[points[-1]]
        pathlen=sum((v-u).length for u,v in zip(points,points[1:]))
        nx=[];ny=[];td=[];rx=[];ry=[]
        phase=R(-pi,pi);bend=R(-.24,.24)
        peak=R(.295,.459)
        softness=R(.79,1.12)
        power=R(1.2,1.75)
        rootAmount=R(.26,.47)
        def width(t):
            init=rootAmount+(1-rootAmount)*step(-.068,peak,t)
            tail=max(0,1-max(0,(t-peak)/(1.-peak))**power)
            return (.017+.983*step(0,.147,t))*init*tail**(softness*taper)*(1.-.42*t)+.002
        base=to_color(tone or rg.choice(['191112','1c1414','211615','211514','180f12','1a1011','261716','170f10','130d10','1b1011']))
        start=len(groom.v);frame=None
        for j,center in enumerate(points):
            t=j/n
            axis=norm(points[min(n,j+1)]-points[max(0,j-1)])
            outside=norm(center-V((0,1.5,4.5)))
            v=norm(orientation) if orientation is not None else outside
            # Thread the normal round turns. Gradually orient the outer half to the scalp.
            if frame is None:
                a,b=basis(axis,v)
            else:
                a,b=basis(axis,frame)
                goal,target=basis(axis,v)
                if a.dot(goal)<0:goal=-goal
                a,b=basis(axis,.856*a+.144*goal)
            frame=a
            phi=twist*(t-.28)+bend+.142*sin(5.83*t+phase)
            a,b=cos(phi)*a+sin(phi)*b,-sin(phi)*a+cos(phi)*b
            thick=width(t)
            dy=thick**.922*h*.93*(1+.081*sin(7.4*t+phase))
            dx=thick*w*.895*(1+.058*sin(4.48*t+phase))
            nx.append(a);ny.append(b);td.append(axis);rx.append(dy);ry.append(dx)
            for i in range(m):
                f=i/m;v=f*tau
                z=sin(v);q=cos(v)
                ridge=.43*sin(6*v+phase+.83*t)+.31*cos(10*v+phase*1.71-.99*t)+.23*sin(13*v+5*phase+.18*t)
                rib=1+ridge*(.15 if kind>=27 else .106)
                out=dy*(q*rib-.26*z*z)
                side=dx*(z+.01*ridge*z)
                groom.v.append(center+a*out+b*side)
                tint=1.04+.343*ridge+.182*q+.124*sin(17*v+phase)
                tint*=.57+.45*sin(2.05*t)+.13*sin(5.28*t+phase)
                groom.col.append(rgbScale(guide_pigment(piece,base),tint))
                groom.u.append((sin(v),cos(v),t*.133))
                groom.d.append((axis.x,-axis.y,axis.z))
        # In the drawing coordinate system, cross-section basis B = T x A.
        # The Y reflection when creating Blender coordinates reverses winding.
        groom.f.extend(tuple(start+i for i in reversed(f)) for f in grid(m,n+1,True,False,True))
        if piece.d.get('locks_only',False):return
        count=max(1,round(amount*float(piece.d.get('density',1.))))
        for i in range(count):
            scatter=rg.random()
            wild=scatter<.199
            loose=scatter<.371
            # Bias to the lit half of the lock, with a minority around the side.
            phase0=R(-1.675,1.675) if i%6 else R(-2.65,2.65)
            sweep=R(-.85,.85)
            curl=R(-.37,.37)
            coil=R(-3.14,3.14)
            swell=(R(.63,1.53) if wild else R(.16,.66) if loose else R(.035,.314))*breed
            tip=R(.075,.204) if wild else R(-.13,.079) if loose else R(-.31,.038)
            sx=R(-.97,.99)*min(7.8,max(1.,w))*wind*(1.63 if wild else .71 if loose else .182)
            sy=R(-.94,.94)*h*wind*(1.42 if wild else .53 if loose else .158)
            drift=R(-.92,.92)*(1.37 if loose else .34)*wind
            freq=R(3.2,8.2)
            r0=R(.52,1.19)*(1.71 if i%8==2 and not loose else .76 if wild else 1)
            birth=R(.018,.321)
            num=(25 if pathlen>61 else 19) if layer==0 else (18 if pathlen>41 else 14)
            pts=[];rad=[]
            for k in range(num+1):
                u=k/num;raw=blend(birth,1.+tip,u)
                t=clamp(raw)
                a=n*t;l=min(n-1,int(a));v=a-l
                def lerp(arr):return arr[l]+v*(arr[l+1]-arr[l])
                theta=phase0+sweep*t+curl*sin(5.193*t+coil)
                thick=lerp(rx);broad=lerp(ry);sv=sin(theta)
                shape=swell*sin(pi*t)**.81
                top=cos(theta)*(1.066+shape)-.234*sv*sv
                lateral=sv*(1.036+shape*.72)
                lengthen=step(.34,1,t)*t
                trailing=sin(freq*t+coil)*drift*sin(pi*t)
                point=lerp(points)+lerp(nx)*(top*thick+lengthen*sy+.34*trailing)+lerp(ny)*(lateral*broad+lengthen*sx+trailing)
                if raw>1:
                    d=raw-1
                    point+=td[-1]*(pathlen*.81*d)+nx[-1]*(d*(sy*3.-d*56.))+ny[-1]*(sx*2.1*d)
                r0f=r0*(.12+.88*step(0,.183,u))*(1.-.99*u**2.1)*(.95+.09*sin(5*u+coil))
                pts.append(point);rad.append(r0f)
            groom.line.append((rg.choice([0,0,1,1,1,1,2,3,3,4]),pts,rad))
    def tuft(path,w,h,up=None,tw=0,count=26,split=2,fuzz=1.,tone=None,drape=.95):
        # The derived locks feather off the guide with independent tips and a different twist.
        path=[V(p) for p in path]
        rg=random.Random(144+groom.n*139+groom.seed)
        R=rg.uniform
        emit(path,w,h,up,tw,count,0 if w>3.6 else 1,tone,fuzz,fuzz,drape)
        if len(path)<4:return
        for j in range(split):
            sub=[];side=(-1)**(j+int(rg.random()>.66))
            phase=R(-.9,1.03);follow=R(.39,.95);end=R(-.174,.231)
            frame=None;ridge=R(.52,1.175)
            for k,p in enumerate(path):
                u=k/(len(path)-1)
                q=norm(path[min(k+1,len(path)-1)]-path[max(k-1,0)])
                desired=norm(up) if up is not None else norm(p-V((0,2,5)))
                a,b=basis(q,desired if frame is None else frame*.78+desired*.22)
                frame=a
                off=q*(end*min(53,(path[-1]-path[0]).length)*u**2)
                off+=b*(side*w*(follow+.198*sin(4.51*u+phase)-.37*u)+phase*u**2*1.62)
                off+=a*h*(ridge*sin(3.42*u+.12)+phase*u)
                sub.append(p+off)
            amount=rg.uniform(.175,.37)
            emit(sub,w*amount,h*(.7*amount+.091),up,tw*1.12+R(-.18,.19),max(3,count*.228),1,None,fuzz,fuzz*1.19,R(.69,.93))

    bpy.context.view_layer.update()
    headrot=head.rotation_euler.to_matrix().inverted()
    headpos=head.location/U
    worldrot=head.rotation_euler.to_matrix()
    def localguide(x,y,z):
        return co(headrot@(co((x,y,z))-headpos))
    def ff(x,y,d):
        return localguide(x/3-109,d,477-y/3)
    def bb(x,y,d):
        return ff(582-x,y,-d)
    def ss(x,y,d):
        return localguide(-d,x/3-85,477-y/3)
    def pp(x,y,d):
        return localguide(d,x/3-85,477-y/3)
    gy=co(headrot@co(Y));gx=co(headrot@co(X));gz=co(headrot@co(Z))
    def plan(proj,normal,w,h,points,tw=.07,count=38,split=2,fuzz=1.,tone=None,drape=.95):
        path=[proj(*point) for point in points]
        tuft(path,w,h,normal,tw,count,split,fuzz,tone,drape)
    def front(w,h,*a):plan(ff,gy,w,h,*a)
    def rear(w,h,*a):plan(bb,-gy,w,h,*a)
    def side(w,h,*a):plan(ss,-gx,w,h,*a)
    def far(w,h,*a):plan(pp,gx,w,h,*a)
    def globe(pts,w,h,tw=.05,c=20,k=1,fuzz=.94):
        tuft([skullp(radians(t),radians(v),l) for t,v,l in pts],w,h,None,tw,c,k,fuzz)
    def fit_envelope(i,p):
        # Fit the lock envelopes to the reference outline. Keep the fine contour guides independent.
        x,y,z=co(worldrot@co(p)+headpos);cx=x+10
        rearward=step(2,-47,y)
        top=step(394,440,z)
        if i<15:
            y+=step(-3,-56,y)*(8.32+3.15*step(379,408,z))
            if i in (1,2,3,4,9,10,11,12,14):
                x-=cx*step(29,68,abs(cx))*(.024+.066*top)
                z-=8.53*top
                y-=step(26,63,y)*3.22*step(386,438,z)
            if i in (12,14):
                z-=3.62*top
            if i in (1,2,3,4):
                z-=3.18*step(347,305,z)*step(7,-25,y)*(.35+2.78*step(-14,40,x))
                z-=1.21*step(343,323,z)*step(-20,-61,y)
            if i in (1,2,3,4,5,6,7,9,10,11):
                # Expose the ear and the outside corner of the eye from profile.
                lift=step(39,51,abs(cx))*step(-12,27,y)*step(392,341,z)
                z+=lift*(11.91 if x>0 else 13.1)
                if i in (5,6,7):
                    edge=step(29,51,abs(cx))*step(377,334,z)
                    z+=8.14*edge
                    y-=4.58*edge
                    if cx<0:
                        z+=4.43*step(330,361,z)*step(412,380,z)*step(28,49,-cx)
            if i==8:
                z-=6.31*step(363,395,z)*step(36,64,y)
                y-=1.74*step(68,82,y)
            if i in (6,7):
                z-=3.61*top
            if i==13:
                z-=3.68
        if 1<=i<=18 and y<0:
            # Lateral taper from the jawline into the scruff at the nape.
            z+=step(366,304,z)*step(29,64,abs(cx))*step(1,-11,y)*5.12
        if i in (5,6,7,8,9,10,16,17) and x<-36:
            # Frame the cheek. Around the temple the tips turn back toward the sideburn.
            scale=step(-39,-57,x)*step(391,344,z)*step(4,31,y)
            y-=6.96*scale
            z+=6.84*scale
        if i in (5,6,9,16,17):
            f=step(383,342,z)*step(22,48,y)*step(-28,-39,x)*step(-73,-62,x)
            x-=9.22*f
            z+=3.66*f
        if i in (5,7,10):
            f=step(398,348,z)*step(5,28,y)*step(24,42,x)
            x-=4.*f
            y+=4.53*f
            z-=6.6*f
        if i==20:
            y-=9.51*step(381,345,z)*step(29,53,-x)
            z+=5.91*step(379,333,z)*step(29,49,-x)
        # The forelock loosely follows the cheekbone, with a gap over each brow.
        if i in (5,6,16,17,19,20):
            a=step(-27,-49,x)*step(8,39,y)*step(401,343,z)
            z+=a*4.47
            y-=a*5.61
        if i in (15,22,23):
            # Uneven broken edge at the bottom of the occipital area.
            g1=step(351,312,z)*step(-3,-32,y)
            z-=g1*(1.68+1.14*cos(x*1.2))
        if i==22:
            y+=step(-18,-71,y)*4.39
        if i in (1,2,3,4,15,22) and y<8:
            # Round the back without adding width under the ears.
            q=step(368,297,z)*step(20,48,abs(cx))
            if x>5:
                z+=q*14.63
                x-=q*6.15
            else:
                z+=q*4.11
            y+=step(-39,-68,y)*5.67
        if i==21:
            # Keep silhouette wisps near their own side of the head.
            q=step(-28,-58,y)*step(67,31,abs(cx))
            y+=q*12.6
            z-=q*4.6
        result=localguide(x,y,z)
        if i in (1,2,3,4,15,22,23,26):
            # Push the occipital guides out progressively in tangent space.
            f=step(-6,-52,result.y)*step(-64,-31,result.z)*step(69,26,result.z)
            result.y-=f*(6.73 if i==3 else 4.67 if i==4 else 6.93 if i==22 else 3.94)
        if i==33:
            return result
        if i>=27:
            # Ease volume under the ears and change the tangent as the nape approaches the neck.
            flank=step(31.,59.,abs(result.x))*step(1.,-39.,result.z)*step(-7,-27,result.y)
            result.x*=1.-.093*flank
            result.z+=7.16*flank
            if i in (29,31):
                result.y+=step(-54,-82,result.y)*3.42
            if i==31:
                result.z+=step(4,-45,result.z)*1.82
        return result
    rng=random.Random(1769)
    R=rng.uniform

    # UNDERCOAT
    # Down at the nape, lift close to the ears and reveal the pinna.
    groom=Groom('01    发根与颈际    /    Nape')
    for j in range(22):
        a=87+8.8*j+R(-1.1,1.1)
        l=step(81,126,min(a,360-a))
        b=-14-R(32,44)*l
        swing=R(-12,15)
        globe([(a-6,b+56,-4),(a+7,b+38,6),(a+6+swing*.59,b+22,11),(a+swing,b+6,9),(a+swing*.6-5,b-6,R(7.,11.44))],R(8.51,13.4),R(4.4,6.11),R(-.64,.58),15,1)
    for j in range(18):
        a=69+13.1*j+R(-6,4);b=R(-15,-4)-21*step(61,126,min(a,360-a))
        w=R(-18,9)
        globe([(a+4,b+63,-2),(a-w*.34,b+49,6.8),(a-7,b+33,10),(a+w*.37,b+20,12.92),(a+w,b+1.58,R(9,13))],R(11,15.6),R(4,6.9),R(-.34,.65),16,1)
    groom.finish()
    groom=Groom('02    转折底层    /    Mantle')
    for j in range(17):
        a=48+j*15.9+R(-6,6)
        b=R(-2,16)
        globe([(a+13,76,-3),(a+10,64,8.32),(a+16,44,13.01),(a+9,21,9.53),(a,b,13)],R(11,16),R(4,6),R(-.44,.49),17,1)
    groom.finish()
    groom=Groom('03    后脑层次    /    Occiput')
    # Offset rows are deliberately staggered. The direction reverses toward the central swirl.
    for j in range(13):
        a=110+11.45*j
        k=R(-7,8)
        b=R(-46,-26);w=R(7.56,11.76)
        globe([(a+k,b+50,3),(a-7,b+34,11.57),(a+3,b+19,15.01),(a+4,b+7,13.58),(a-6,b-7,15.26)],w,4.1,R(.09,.51),20,1,1.23)
    for j in range(12):
        a=112+12.4*j;drift=R(-8,11)
        b=R(-17,6)
        globe([(a+3,b+58,1.77),(a+14,b+41,12.),(a+8,b+23,16.58),(a-6,b+11,14.4),(a-9,b-7,16.72),(a-1,b-14,17.51)],R(8.2,12.28),R(3.8,5.4),R(-.01,.67),29,1,1.06)
    for j in range(10):
        a=110+14.76*j
        b=R(13,35)
        globe([(a+30,76,2),(a+22,62,11),(a+7,47,16.65),(a-5,b+4,15.9),(a-6,b-5,18.33),(a-3+R(-5,4),b-13,17.78)],R(8.53,13.38),R(3.61,5.91),R(-.67,.43),24,1)
    groom.finish()
    groom=Groom('04    后脑碎发    /    Tail locks')
    for j in range(23):
        a=96+7.72*j;b=R(-32,-15)
        dr=R(-13,21)
        globe([(a,b+15,3),(a+dr*.4,b+6,15.13),(a+dr*.72,b-7,15.52),(a+dr*.96,b-17,14.9),(a+dr,b-24,R(15.11,20.66))],R(1.52,4.6),R(1,2.6),R(-.58,.44),11,0,1.23)
    groom.finish()

    # FRINGE
    # Camera-aligned 3D guides. Each key is a projection plus a deliberately modelled depth.
    groom=Groom('05    鬓角与轮廓    /    Temples')
    front(14.8,6.2,[(263,196,28),(186,235,48),(144,295,51),(161,369,47),(162,406,31),(180,443,19)],.11,34,2)
    front(11,4.7,[(190,233,32),(151,284,52),(142,350,53),(151,409,42),(160,421,27)],-.35,38,1)
    front(9,3.5,[(180,223,38),(161,286,52),(172,356,56),(184,382,55),(200,398,51)],.23,26,1)
    front(13.6,6.4,[(353,172,24),(405,219,37),(444,263,43),(463,312,35),(466,356,26),(452,364,23)],.02,35,2)
    front(9.56,4.13,[(378,178,20),(436,234,41),(471,271,38),(473,310,35),(461,341,27),(460,347,27)],.54,34,1)
    # Soft point in front of each ear.
    front(5.3,2.37,[(160,321,41),(160,376,47),(172,415,40),(186,432,31),(195,457,24)],-.05,31,2)
    front(3.8,2.28,[(451,249,28),(457,297,43),(465,334,37),(461,366,28),(464,363,21)],.34,23,1)
    groom.finish()
    groom=Groom('06    左侧大束    /    Long sweep')
    front(15.2,6.54,[(301,148,25),(235,178,43),(191,217,56),(176,274,64),(152,341,56),(114,382,43)],-.17,42,2)
    front(14.4,5.62,[(278,149,21),(215,162,49),(151,196,48),(115,264,47),(81,300,37),(59,353,21)],.27,38,2)
    front(12.5,4.7,[(302,145,29),(242,187,55),(222,260,68),(185,318,68),(143,374,53),(133,419,39)],.33,36,1)
    front(12.7,5.1,[(215,203,44),(179,246,61),(162,274,67),(115,306,56),(78,327,40),(53,316,25)],.12,32,2)
    front(10.36,4.3,[(180,275,46),(149,321,63),(124,367,51),(107,417,37),(106,448,24)],-.64,31,2)
    front(8.93,3.4,[(162,318,51),(138,360,53),(115,386,43),(95,389,34),(68,413,17)],.62,24,2)
    front(10.53,4.21,[(241,222,50),(208,231,64),(183,267,69),(172,311,66),(149,346,59),(101,363,38)],.26,42,1,1.22)
    front(9.66,3.4,[(292,153,30),(243,162,51),(180,188,56),(144,232,56),(107,264,54),(66,255,31)],.24,36,1)
    front(7.34,3.5,[(265,162,36),(220,189,58),(207,228,70),(183,254,69),(137,267,60),(116,315,48)],-.35,29,1)
    front(9.82,4.36,[(279,155,33),(231,188,57),(208,228,70),(210,292,74),(186,344,66),(178,382,50)],-.54,36,2)
    # Narrow locks at the part. Their tips depart at distinct heights.
    front(10.3,3.93,[(308,144,31),(263,163,54),(229,197,68),(226,246,75),(216,281,74),(228,326,75)],-.19,44,2,.88)
    front(7.4,2.87,[(261,193,60),(230,227,74),(209,282,76),(182,317,71),(165,353,64),(162,384,56)],.43,32,1)
    front(2.33,1.08,[(220,239,68),(213,290,76),(222,316,77),(242,342,74),(247,379,68)],-.11,24,1,.72)
    groom.finish()
    groom=Groom('07    右侧翻卷    /    Temple waves')
    front(14.68,5.84,[(307,153,28),(350,172,44),(388,221,53),(422,258,56),(446,294,48),(464,338,34)],-.22,47,2)
    front(12.2,4.12,[(312,139,23),(387,146,33),(424,171,42),(452,214,47),(479,260,39),(517,285,20)],.39,35,2)
    front(12.13,5.71,[(303,154,32),(364,177,56),(414,222,57),(437,261,55),(481,284,43),(514,279,24)],-.39,39,2)
    front(11.7,4.69,[(301,148,20),(359,158,51),(386,193,59),(421,238,63),(462,268,55),(518,298,28),(542,282,13)],.24,42,2)
    front(8.9,3.48,[(329,168,47),(369,191,63),(400,233,68),(412,258,66),(444,280,56),(469,321,41)],.22,37,2)
    front(10.3,3.47,[(335,167,47),(379,183,58),(404,219,66),(454,239,58),(488,259,44),(501,285,36)],-.42,40,1)
    front(6.4,2.18,[(334,142,28),(393,165,51),(435,182,54),(475,215,49),(527,218,27),(543,200,12)],.13,29,2,1.08)
    front(5.5,2.1,[(308,151,28),(353,175,59),(421,185,58),(468,170,41),(500,136,23)],.21,29,1)
    groom.finish()
    groom=Groom('08    额前开口    /    Forelock')
    # A high, asymmetrical part and the fine curl resting just above the eyebrow.
    front(10.21,4.85,[(251,179,45),(286,184,59),(316,195,67),(351,210,71),(386,237,70),(414,268,60)],-.1,31,1,.72)
    front(8.63,3.04,[(284,146,27),(314,182,57),(351,200,68),(384,217,74),(403,242,70),(420,256,64)],.22,36,1,.76)
    front(6.37,2.7,[(318,158,38),(335,188,62),(364,217,72),(381,245,76),(390,274,73),(388,312,69)],-.12,42,1,.67)
    front(3.46,1.53,[(328,188,52),(351,210,70),(377,232,75),(387,259,78),(383,286,72)],-.28,24,1,.53)
    front(1.34,.58,[(318,182,51),(355,207,68),(378,239,74),(382,270,73),(393,301,71)],.31,13,0,.96)
    front(11.6,4.79,[(318,147,30),(300,171,55),(262,201,68),(244,235,77),(246,276,77),(264,306,75)],.29,51,2,.78)
    front(9.84,3.39,[(305,156,43),(271,188,65),(243,231,78),(239,277,81),(248,319,80),(269,348,77),(296,377,71)],.18,55,2,.72)
    front(6.11,2.3,[(295,171,49),(267,218,76),(249,267,83),(257,318,81),(273,346,76),(307,365,70)],-.15,39,1,.68)
    front(5.35,1.89,[(299,174,51),(267,208,71),(265,253,78),(275,289,79),(294,313,76),(315,329,73)],.43,36,1,.68)
    front(2.41,1.08,[(270,201,63),(250,235,76),(250,281,80),(271,308,82),(289,345,79),(312,364,74)],.13,18,1,.66)
    front(1.56,.56,[(270,163,44),(244,202,74),(239,257,85),(246,316,81),(272,361,73),(301,373,67)],.51,14,0,.82)
    groom.finish()

    # CREW
    # Comb the two temples from the crown back toward the upper edge of the ear.
    groom=Groom('09    侧向发流    /    Raked side')
    side(12.8,5.3,[(337,172,23),(349,238,54),(323,291,69),(261,326,79),(208,364,79),(172,433,72)],-.39,35,2,1.)
    side(9.3,4.83,[(395,215,38),(389,267,58),(355,320,69),(298,333,76),(268,362,78),(241,396,73)],.54,36,2)
    side(9.18,4.61,[(375,259,44),(337,274,65),(277,306,76),(241,342,81),(182,361,76),(143,394,70)],-.56,33,2)
    side(10.63,4.32,[(313,193,44),(294,232,71),(276,262,83),(234,288,86),(170,300,77),(95,337,57)],.36,36,2)
    side(11.54,4.75,[(283,172,39),(248,204,64),(214,236,75),(176,277,76),(124,300,69),(64,289,57),(37,315,42)],-.45,34,2)
    side(9.73,3.94,[(334,198,48),(313,203,66),(276,235,79),(240,265,87),(180,265,82),(124,298,64)],-.31,33,2)
    side(9.87,4.3,[(382,186,29),(365,202,55),(357,241,69),(320,271,79),(261,272,86),(227,296,83)],.46,33,2)
    side(9.35,4.04,[(363,158,23),(323,161,49),(297,177,61),(268,229,78),(218,248,85),(159,226,74)],.38,39,1,1.32)
    side(8.46,4.01,[(321,147,21),(262,156,52),(229,186,68),(193,235,78),(147,249,76),(87,252,64)],-.21,36,2,1.23)
    side(9.44,3.83,[(406,195,27),(416,239,52),(403,284,66),(371,316,73),(361,354,67)],-.42,44,2,1.03)
    side(8.47,3.83,[(436,211,33),(438,246,49),(414,277,67),(389,283,67),(339,273,80),(300,293,81)],.45,38,2,1.2)
    side(8.22,3.2,[(417,186,16),(394,209,48),(376,253,68),(361,310,78),(311,347,82),(275,342,83)],.52,34,1)
    side(7.38,3.2,[(369,326,56),(338,341,72),(300,364,82),(290,393,77),(293,430,69)],.53,34,1)
    side(6.77,2.89,[(228,306,66),(185,322,83),(149,356,79),(118,387,67),(69,384,53),(34,357,27)],-.33,38,2,1.23)
    side(6.36,2.76,[(341,174,28),(340,155,49),(319,166,61),(289,189,76),(262,184,75)],-.25,23,2,1.28)
    side(7.12,3.48,[(374,177,29),(402,133,37),(418,115,44),(443,106,39),(470,83,23)],.33,26,2,1.44)
    side(5.6,2.61,[(212,164,35),(167,162,53),(107,185,48),(72,233,49),(42,253,30)],-.16,31,2,1.51)
    side(6.8,3.2,[(251,212,44),(217,192,66),(160,182,62),(117,168,46),(82,138,22)],.48,29,1,1.51)
    side(6.73,3.64,[(359,184,25),(389,169,40),(431,178,47),(478,160,32),(512,128,14)],-.58,28,2,1.24)
    groom.finish()
    groom=Groom('10    远鬓与耳后    /    Far temple')
    far(10.94,5.2,[(336,195,27),(327,255,46),(287,271,55),(206,257,58),(148,298,51),(141,348,47)],-.11,38,2)
    far(10.4,4.52,[(371,205,19),(374,259,48),(347,289,54),(270,312,61),(223,341,49)],.15,32,2)
    far(9.74,5.28,[(359,181,24),(331,213,45),(290,232,56),(237,226,57),(177,218,54),(137,261,54)],.57,31,2)
    far(10.26,4.77,[(403,190,14),(377,198,43),(337,239,55),(285,256,64),(243,242,68),(189,273,54)],-.54,41,2)
    far(11.09,4.,[(352,178,26),(291,168,46),(243,192,59),(187,231,65),(130,222,59),(73,251,42)],.29,32,2,1.31)
    far(9.11,4.32,[(291,154,21),(237,154,43),(214,188,58),(164,206,57),(112,190,43),(77,161,24)],-.32,28,1,1.34)
    far(7.61,3.03,[(382,156,26),(348,179,48),(310,197,56),(266,203,63),(213,191,66),(173,191,56)],-.61,29,1,1.24)
    far(10.85,4.,[(268,241,41),(235,277,53),(167,319,57),(113,327,49),(69,355,32)],-.28,35,2,1.34)
    far(8.34,3.6,[(301,198,25),(319,158,39),(361,161,39),(400,152,38),(425,110,26)],.22,32,1,1.33)
    far(7.9,2.6,[(304,211,31),(260,178,56),(216,157,48),(199,129,33),(193,106,13)],.13,29,1,1.23)
    for j in range(7):
        x=R(100,354);y=R(189,264);z=R(39,51)
        far(R(5,7),R(1.78,3.31),[(x+34,y-9,z-26),(x+18,y-4,z),(x,y+9,z+9),(x-30,y+18,z+13),(x-43,y+R(-7,25),z+R(11,20))],R(-.64,.5),23,1,1.41)
    groom.finish()
    groom=Groom('11    外沿散发    /    Outline')
    for s in (-1,1):
        for j in range(16):
            a=s*(R(73,117))
            b=R(-12,44)
            swing=R(10,32)
            o=R(17,25)
            globe([(a+s*swing,b+21,1.47),(a+s*swing*.68,b+15,9.43),(a+s*swing*.36,b+7,15.54),(a,b+1,o),(a-R(-12,12),b+R(-11,14),o+R(2,6))],R(1.63,5.1),R(.93,2.76),R(-.58,.57),R(15,27),0,1.51)
        for j in range(11):
            a=s*(R(97,151));b=R(-13,21);swing=R(-14,19)
            globe([(a+swing,b+15,5),(a,b+7,14.11),(a+swing*.48,b+4,20.37),(a+swing,b+7,R(21.34,27.53))],R(1.77,3.61),R(.91,1.67),R(-.45,.46),R(12,24),0,1.73)
    groom.finish()

    # CREST
    # Lift the root zone and comb it out in opposing arcs, each defining a visible lock.
    groom=Groom('12    发旋    /    Crown')
    front(13.4,5.6,[(314,185,32),(285,136,38),(244,113,37),(204,118,29),(164,135,27),(121,119,11)],.04,45,2)
    front(12.06,5.32,[(343,191,19),(299,151,43),(257,139,51),(223,152,58),(166,175,49),(106,155,26)],.35,41,1)
    front(13.1,6.09,[(292,163,16),(334,131,21),(373,121,20),(422,138,22),(452,133,14),(475,112,5)],-.49,37,2)
    front(11.1,5.4,[(302,159,14),(336,135,37),(388,133,42),(424,153,47),(475,182,33),(523,165,17)],-.23,38,1)
    front(7.84,4.,[(311,168,13),(337,128,21),(365,116,21),(416,108,16),(446,115,-2)],-.17,28,1)
    front(9.3,4.23,[(287,171,23),(305,138,35),(348,113,45),(396,129,49),(423,151,39)],-.29,33,2)
    front(5.83,2.48,[(284,171,25),(309,140,42),(313,127,47),(364,106,51),(406,127,44)],.42,27,1)
    groom.finish()
    groom=Groom('13    翘发    /    Bed head')
    # Curling spikes above the part. Vary where each strand ends, including in depth.
    front(7.55,3.7,[(278,162,11),(290,133,12),(276,105,14),(245,90,11),(209,49,5)],-.33,38,2,1.42)
    front(6.65,2.76,[(290,147,18),(282,120,23),(247,92,23),(205,89,11),(188,104,-4)],.43,29,2,1.59)
    front(4.45,2.04,[(271,136,18),(252,100,10),(249,78,1),(239,58,-9)],.12,23,1,1.4)
    front(7.9,3.12,[(308,162,13),(321,125,20),(355,94,23),(386,91,25),(455,95,6)],.39,40,2,1.52)
    front(5.21,2.11,[(300,145,6),(311,107,11),(342,89,15),(382,71,20),(411,63,15)],.22,32,1,1.51)
    front(5.95,2.78,[(316,155,12),(304,124,11),(302,98,13),(317,67,22),(350,52,24)],.16,34,2,1.48)
    front(4.89,2.,[(312,129,10),(318,111,18),(332,91,15),(342,67,5)],-.18,22,1,1.24)
    front(4.68,2.06,[(277,153,-5),(274,124,-9),(267,98,-19),(253,74,-31)],.05,31,1,1.35)
    front(2.33,1.15,[(303,145,27),(297,118,36),(306,92,37),(296,59,35)],-.25,21,0,1.65)
    front(2.94,1.65,[(322,145,6),(335,117,0),(376,112,-7),(412,83,-18),(430,76,-19)],.32,22,1,1.48)
    front(5.8,2.5,[(281,163,19),(249,123,30),(214,114,32),(174,122,31),(136,122,22),(115,104,14)],.54,37,1,1.52)
    front(4.13,1.69,[(257,155,8),(209,136,22),(175,130,29),(142,118,20),(116,94,7)],-.32,21,1,1.68)
    front(5.62,2.7,[(334,159,22),(380,149,33),(414,160,28),(466,153,8),(510,130,-8)],.37,25,2,1.4)
    front(2.78,1.15,[(339,131,31),(372,110,43),(406,95,39),(442,96,26),(467,114,7)],-.32,20,1,1.47)
    groom.finish()
    groom=Groom('14    后向翘发    /    Rear crest')
    rear(8.84,3.46,[(260,174,21),(296,133,25),(322,100,26),(358,82,17),(393,84,12)],.39,32,2,1.48)
    rear(7.83,2.92,[(287,151,26),(314,126,32),(346,108,29),(401,129,19),(437,101,21)],-.52,30,2,1.52)
    rear(7.12,2.88,[(293,154,25),(264,128,29),(227,101,23),(216,69,15)],.21,25,1,1.45)
    rear(5.61,2.14,[(269,143,19),(248,120,21),(190,99,14),(151,86,7)],-.23,33,1,1.52)
    rear(6.07,3.32,[(295,172,36),(300,135,33),(313,107,31),(314,92,21),(299,73,7)],.07,22,2,1.51)
    for j in range(17):
        a=63+j*12.8
        globe([(a+18,62,4),(a+5,55,15),(a-7,51,21),(a-9,49,R(20,25)),(a-11,47+R(-8,8),R(24,30))],R(2.24,5.27),R(1.41,3.04),R(-.58,.47),R(14,23),1,1.41)
    groom.finish()

    # CONTOUR
    # Secondary silks continue out into silhouette instead of stopping with the primary volumes.
    groom=Groom('15    颈后细发    /    Neck edge')
    for j in range(16):
        t=j/15
        x=129+329*t
        z=426+89*sin(pi*t)**.84+R(-11.1,6)
        aim=R(-15,20)
        y=R(26,38)+19*sin(pi*t);d=R(11,22)+6*sin(pi*t)
        rear(R(5.57,8.23),R(2.18,3.2),[(x+32,z-158,y-18),(x+29+aim,z-115,y+6),(x+33,z-76,y+7),(x+12+aim,z-41,y),(x,z-13,y-9),(x+R(-13,10),z,d)],R(-.81,.32),19,1,1.28)
    for s in (-1,1):
        for j in range(7):
            u=j/6;z=434+52*u+R(-13,8)
            x=291+s*blend(156,106,u)
            rear(R(1.9,4.5),R(1.1,2.46),[(x+22*s,z-92,19),(x+9*s,z-64,31),(x-3*s,z-32,24),(x+R(-18,18),z,7.7)],R(-.7,.55),19,0,1.38)
    groom.finish()
    groom=Groom('16    打乱的飞发    /    Silhouette')
    leftguide=[
     [(198,305,43),(147,322,59),(104,356,48),(69,373,33),(31,373,12)],
     [(197,292,49),(152,331,54),(115,361,60),(71,361,52),(46,378,36)],
     [(181,241,55),(133,263,63),(94,291,46),(75,330,41),(44,338,20)],
     [(173,243,43),(128,263,58),(81,274,45),(59,265,21),(28,244,15)],
     [(172,236,41),(128,233,53),(102,248,57),(61,254,39),(29,276,17)],
     [(195,195,32),(166,203,57),(131,206,56),(94,197,41),(54,179,20)],
     [(231,187,29),(178,179,58),(141,171,49),(107,151,33),(116,123,11)],
     [(226,159,24),(187,161,41),(150,155,39),(112,151,19),(109,121,10)],
     [(252,151,29),(229,138,46),(195,131,45),(163,104,37),(129,109,17)],
     [(175,312,41),(157,354,50),(119,385,42),(122,421,36),(142,451,21)],
     [(140,287,40),(116,344,53),(79,379,42),(77,414,21),(85,430,6)],
     [(173,338,-17),(137,379,-22),(121,415,-18),(133,458,-13),(145,484,-10)]]
    rightguide=[
     [(391,194,37),(432,184,53),(470,188,47),(500,172,23),(529,165,11)],
     [(406,213,33),(447,226,53),(488,240,54),(516,246,43),(561,226,21)],
     [(419,205,31),(463,220,51),(513,212,42),(537,223,32),(551,257,16)],
     [(419,217,43),(453,242,57),(493,249,48),(515,261,41),(529,303,22)],
     [(438,243,31),(476,280,49),(500,294,31),(528,302,15),(547,288,-4)],
     [(435,238,35),(462,262,49),(490,282,34),(488,313,21),(514,335,7)],
     [(394,181,12),(436,175,47),(472,157,39),(492,126,22),(499,104,5)]
    ]
    for i,a in enumerate(leftguide+rightguide):
        front(R(2.22,5.16),R(1.13,2.56),a,R(-.62,.58),R(16,29),1,1.4)
    groom.finish()
    groom=Groom('17    层叠的卷发    /    Foreground ripples')
    # Fine, asymmetrical counterflow on top of the dark mass.
    for points in [
     [(215,235,47),(188,245,67),(156,269,65),(136,283,68),(112,318,61),(99,352,53)],
     [(224,195,47),(185,212,67),(169,225,69),(158,251,74),(131,276,68),(102,285,54)],
     [(181,236,43),(152,258,63),(127,293,68),(111,317,58),(59,338,42)],
     [(173,281,53),(148,305,66),(119,324,63),(93,347,58),(85,383,42)],
     [(238,166,36),(216,175,68),(181,190,66),(140,190,56),(85,177,26)],
     [(223,238,49),(190,270,73),(159,295,72),(133,285,74),(98,280,61)],
     [(282,159,39),(254,169,60),(218,197,69),(196,244,75),(168,269,75),(132,276,61)],
     [(274,189,53),(238,204,74),(221,236,80),(213,273,81),(198,300,74),(157,337,71)],
     [(310,162,42),(277,182,70),(254,198,72),(248,221,82),(260,268,80)],
     [(281,170,46),(264,182,71),(253,213,81),(241,242,80),(227,303,81),(203,324,74)],
     [(293,163,53),(324,184,68),(368,184,67),(410,186,57),(438,163,37)],
     [(341,175,49),(371,198,66),(409,213,69),(428,255,64),(460,280,59)],
     [(363,167,33),(386,189,64),(409,215,70),(436,234,69),(464,231,53),(512,251,45)],
     [(334,183,33),(353,195,61),(381,208,74),(407,236,73),(438,265,64),(477,267,57)],
     [(409,219,36),(429,241,61),(448,275,62),(470,295,55),(504,291,43)],
     [(275,212,46),(264,246,78),(273,284,82),(294,313,83),(308,325,78)],
     [(254,197,61),(225,239,77),(236,299,82),(255,329,82),(277,360,77),(307,372,72)]]:
        front(R(1.44,3.74),R(.53,1.31),points,R(-.66,.56),R(18,31),0,1.37,'251313',1.07)
    groom.finish()
    groom=Groom('18    头顶细弧    /    Lifting wisps')
    for points in [
     [(328,163,21),(318,132,31),(302,116,24),(301,87,21),(300,68,20)],
     [(298,166,26),(285,135,42),(278,106,53),(250,89,51),(215,49,36)],
     [(292,154,19),(271,119,43),(252,95,58),(235,85,42),(191,81,31)],
     [(288,142,16),(254,102,32),(217,106,29),(169,113,28),(137,96,27)],
     [(306,148,15),(312,108,19),(329,78,16),(349,69,21),(366,62,37)],
     [(307,135,13),(338,102,18),(366,86,25),(388,85,34),(410,59,26)],
     [(318,159,22),(349,121,37),(393,100,43),(436,103,35),(471,92,18)],
     [(363,155,33),(390,133,51),(418,112,39),(435,85,29)],
     [(320,143,22),(305,105,35),(307,77,29),(320,61,25),(342,51,23)],
     [(270,147,38),(243,108,53),(210,95,49),(183,81,39),(163,86,21)]]:
        front(R(1.29,3.59),R(.77,1.6),points,R(-.52,.5),R(19,32),1,1.58,'251514',1.03)
    groom.finish()

    # SILKS
    # Low-density silk fans give a curved, flyaway outline without a solid backing.
    groom=Groom('19    轻透散丝    /    Halo')
    r=random.Random(3766)
    def silk(proj,w,n,path,fade=.92,radius=1.):
        if piece.d.get('locks_only',False):return
        pp=[proj(*p) for p in path]
        normal=gy if proj==ff else -gy if proj==bb else -gx if proj==ss else gx
        count=max(19,5*(len(path)-1))
        centers=anchor_root(knot(pp,count))
        front=[];cross=[];axis=[]
        for i,c in enumerate(centers):
            t=norm(centers[min(count,i+1)]-centers[max(0,i-1)])
            a,b=basis(t,normal if not front else .38*normal+.62*front[-1])
            axis.append(t);front.append(a);cross.append(b)
        for j in range(round(n*float(piece.d.get('density',1.)))):
            # Compact core strands, fine edge fibres and a few single escape hairs.
            escape=(j%12==0)
            d=r.uniform(-1,1);b=r.uniform(-1,1)
            size=(1.75 if escape else .86)*w
            rnd=r.uniform(-pi,pi)
            curl=r.uniform(-.91,.93)
            tail=r.uniform(-.149,.079 if escape else .013)
            spread=r.uniform(-.87,.87)
            tw=r.uniform(-1.,1.)
            length=(centers[0]-centers[-1]).length
            weight=min(1.89,r.uniform(.61,1.32)*(1.62 if j%7==3 else 1.))*(.58 if escape else 1.)*radius
            k=r.choice([0,0,1,1,2,2,3,4,4,4])
            pts=[];rr=[]
            for i,p in enumerate(centers):
                t=i/count
                width=size*(.163+.84*sin(pi*t)**.967)*(1-.62*t**2)
                e=cos(rnd+t*4.43)
                lateral=width*(d+.36*curl*sin(rnd+t*6.3)+.17*b*e)+size*t**3*spread*.69
                vert=width*(b*.64+tw*.26*e)+tw*.27
                q=p+cross[i]*lateral+front[i]*vert+axis[i]*(tail*length*smooth(t))
                pts.append(q)
                rr.append(weight*(.187+.81*step(0,.18,t))*max(.012,(1-t**2.165)**fade))
            groom.line.append((k,pts,rr))
    # Fine reverse strokes over the top and in between the front locks.
    for pts in [
     [(301,166,28),(278,151,53),(258,133,53),(240,94,46),(212,52,29)],
     [(311,153,13),(287,122,34),(275,84,31),(250,71,22),(200,77,13)],
     [(295,173,22),(277,130,42),(256,111,51),(225,91,46),(186,96,35),(168,117,24)],
     [(312,162,25),(304,138,43),(305,97,41),(321,65,27),(348,50,15)],
     [(313,151,19),(339,109,45),(362,87,49),(410,69,35),(420,50,17)],
     [(338,169,30),(369,135,46),(393,106,55),(433,91,34),(467,97,14)],
     [(362,155,28),(403,139,43),(445,149,46),(477,135,28),(506,103,20)],
     [(279,157,31),(260,159,48),(206,158,53),(174,147,42),(158,118,31),(164,99,12)],
     [(234,163,33),(198,173,53),(153,171,51),(129,151,44),(115,118,16)],
     [(230,192,22),(193,189,58),(138,205,56),(102,208,51),(74,184,34),(65,157,16)],
     [(202,181,31),(154,187,51),(111,180,46),(72,175,24),(53,192,5)],
     [(183,199,33),(147,225,64),(113,237,59),(70,236,46),(46,254,25),(34,285,20)],
     [(193,228,29),(155,249,65),(115,294,62),(82,311,46),(42,324,31),(30,335,16)],
     [(187,224,28),(139,227,58),(97,257,64),(88,286,54),(58,307,30),(40,346,14)],
     [(164,299,36),(118,315,66),(89,336,54),(63,362,44),(24,373,20)],
     [(157,307,33),(123,335,47),(96,375,39),(91,407,33),(74,415,18)],
     [(150,334,31),(121,364,53),(112,397,27),(96,416,16),(111,433,3)],
     [(398,178,27),(438,184,51),(482,195,45),(512,179,31),(529,149,12)],
     [(391,188,47),(443,201,65),(476,223,62),(513,224,43),(548,216,27)],
     [(416,184,27),(467,213,52),(512,220,42),(534,251,27),(541,289,8)],
     [(435,215,26),(470,252,48),(501,276,42),(516,308,22),(549,310,12)],
     [(423,231,29),(442,247,62),(474,258,58),(526,252,43),(568,227,29)],
     [(440,262,36),(471,280,57),(509,310,33),(526,329,12)],
     [(362,203,46),(378,228,73),(391,257,80),(383,275,75),(390,297,69)]
    ]:silk(ff,r.uniform(1.7,4.13),r.randint(23,52),pts,1.,1.14)
    for pts in [
     [(277,186,22),(263,148,42),(246,108,42),(230,77,33),(212,65,13)],
     [(303,181,26),(325,130,51),(365,97,42),(407,79,28),(426,49,9)],
     [(267,162,28),(206,170,48),(159,149,51),(147,125,42),(141,87,27)],
     [(295,178,22),(252,160,52),(207,154,63),(169,162,58),(104,148,41),(62,122,15)],
     [(251,184,32),(204,180,61),(151,204,68),(103,216,57),(63,195,29)],
     [(219,233,49),(183,263,69),(134,277,74),(71,269,58),(41,268,45),(27,279,19)],
     [(205,265,53),(148,294,68),(104,315,52),(61,347,41),(29,349,25)],
     [(205,310,41),(139,340,68),(116,383,58),(81,415,37),(60,433,12)],
     [(409,161,24),(451,174,47),(476,211,58),(515,235,48),(540,229,29)],
     [(412,171,36),(455,179,49),(496,161,43),(516,144,12)],
     [(388,135,12),(422,111,22),(464,92,28),(475,76,8)]
    ]:silk(ss,r.uniform(2.15,3.62),r.randint(25,42),pts,1.,1.23)
    # Scattered eccentric wisps follow the back of the skull in three dimensions.
    for p in [
     [(211,212,20),(167,177,48),(135,172,52),(107,188,48),(86,221,21)],
     [(273,178,23),(239,155,49),(184,132,45),(142,136,33),(107,129,7)],
     [(233,171,17),(222,146,43),(204,123,45),(175,114,37),(142,119,25)],
     [(271,173,22),(240,156,41),(219,131,39),(195,95,31),(168,67,12)],
     [(229,270,19),(164,249,49),(108,261,51),(80,277,44),(57,322,24)],
     [(194,253,27),(145,263,46),(91,306,43),(58,354,24),(51,369,18)],
     [(167,337,24),(131,376,41),(125,399,38),(135,413,35),(145,440,22)],
     [(413,212,15),(447,216,44),(486,252,48),(515,267,37),(544,255,21)],
     [(389,186,27),(444,181,46),(465,163,40),(477,137,30),(502,118,14)],
     [(400,221,22),(446,230,52),(486,249,47),(524,286,32),(539,327,11)],
     [(364,159,12),(415,164,45),(464,179,38),(489,204,25),(524,221,15)],
     [(433,267,23),(470,288,42),(483,319,47),(519,341,31),(536,347,16)],
     [(451,317,21),(460,350,44),(493,380,43),(503,421,21),(489,458,6)]
    ]:silk(bb,r.uniform(1.63,3.22),r.randint(16,28),p,.94,1.18)
    for pts in [
     [(200,244,29),(153,260,65),(130,309,69),(78,352,55),(60,379,28)],
     [(188,267,37),(138,312,68),(126,345,67),(103,383,63),(61,396,41)],
     [(187,294,44),(154,328,72),(114,379,58),(81,395,45),(46,431,23)],
     [(152,294,43),(104,303,53),(74,328,42),(45,341,28),(24,327,11)],
     [(169,315,31),(144,377,55),(117,406,47),(84,416,28),(61,431,14)],
     [(185,277,41),(179,314,65),(159,344,62),(130,366,49),(98,405,28)],
     [(172,347,27),(142,370,33),(126,408,25),(117,423,17),(108,439,6)],
     [(162,275,28),(113,289,50),(80,316,43),(62,304,32),(33,287,16)],
     [(434,226,17),(447,286,48),(467,319,43),(495,324,32),(524,350,19)],
     [(419,251,32),(453,262,46),(484,296,48),(504,318,39),(539,324,23)],
     [(436,239,35),(481,250,50),(491,268,42),(512,279,31),(539,278,19)]]:
        silk(ff,r.uniform(2.18,4.14),r.randint(19,36),pts,1.15,1.27)
    groom.finish()

    # TUFTS
    groom=Groom('20    太阳穴与鬓角    /    Sideburns')
    front(9.,3.23,[(187,269,42),(143,316,48),(125,357,49),(141,394,43),(157,433,21)],.34,28,2,.81)
    front(8.4,3.12,[(168,307,32),(154,330,52),(151,378,50),(163,395,32),(166,412,29),(182,441,24)],.05,32,1,.88)
    front(6.34,2.16,[(155,309,42),(152,345,52),(156,371,38),(165,405,34),(186,443,29)],.28,32,2,.88)
    front(8.1,3.71,[(214,237,42),(189,282,58),(173,317,68),(147,344,63),(127,397,52),(111,417,31)],-.29,26,1,1.04)
    front(3.24,1.5,[(216,244,41),(185,257,68),(171,294,64),(160,343,52),(163,378,44),(172,399,35)],.1,28,1,.84)
    front(6.71,2.89,[(411,232,32),(432,255,50),(449,285,48),(452,320,45),(460,350,35),(461,376,27)],.3,28,2,.9)
    front(4.81,1.49,[(432,237,34),(450,286,42),(465,312,39),(466,329,32),(462,356,29),(469,379,24)],-.22,34,1,.96)
    groom.finish()
    groom=Groom('21    从耳后向外    /    Flicks')
    for s in [-1,1]:
        for j in range(10):
            b=j/10
            a=115+8*j+R(-6,6)
            z=R(-5,23)
            globe([(s*(a-17),z+14,3),(s*(a-11),z+14,17.02),(s*a,z+8,21.48),
                   (s*(a+6),z+2,24.93),(s*(a+12.14),z+R(-3,7),R(24.19,28.24))],R(2.27,4.39),R(1.09,2.78),R(-.39,.53),19,0,1.62)
    for pts in [
        [(243,219,53),(202,232,78),(151,252,77),(82,268,56),(43,258,26)],
        [(194,259,46),(155,272,75),(129,308,68),(78,338,51),(31,331,29)],
        [(202,269,43),(145,301,67),(134,328,72),(114,362,65),(76,382,53)],
        [(183,244,44),(149,268,76),(96,284,76),(59,306,56),(37,348,31)],
        [(175,317,56),(129,326,77),(103,357,65),(59,385,41),(41,380,25)],
        [(175,316,43),(161,361,77),(118,382,70),(86,414,54),(83,449,37)],
        [(167,359,39),(145,392,68),(126,422,67),(121,456,52),(91,478,23)],
        [(328,212,38),(287,249,78),(232,259,88),(163,288,82),(129,334,73)],
        [(224,276,45),(179,293,78),(138,293,76),(108,280,71),(65,238,49)],
        [(307,290,46),(242,315,87),(193,360,83),(125,369,70),(79,356,48)],
        [(355,252,41),(317,314,79),(289,342,84),(248,368,76),(201,364,67)],
        [(314,171,17),(267,162,61),(243,178,73),(215,210,78),(162,236,69)],
        [(337,166,21),(269,169,66),(251,193,77),(194,198,73),(140,181,62)],
        [(290,181,32),(255,155,47),(215,141,38),(173,127,27),(139,99,16)]
    ]:
        side(R(2.87,6.21),R(1.47,2.7),pts,R(-.62,.41),R(18,31),1,1.48)
    groom.finish()
    # Hand-directed groups from root whorl to nape.
    groom=Groom('22    旋涡下的波纹    /    Back waves')
    for pts in [
     [(314,155,19),(289,220,53),(303,282,62),(321,327,65),(310,383,57),(295,435,48),(308,469,31)],
     [(341,187,36),(323,235,59),(324,306,70),(350,360,66),(335,424,54),(304,464,44),(308,499,29)],
     [(188,192,16),(157,251,43),(164,293,55),(149,330,52),(143,374,47),(151,409,36),(133,445,27)],
     [(202,191,22),(212,270,61),(226,329,62),(206,391,53),(192,435,45),(176,456,33)],
     [(219,166,19),(264,237,57),(261,309,66),(232,359,71),(219,417,59),(209,456,38),(216,476,31)],
     [(254,226,37),(288,282,67),(276,361,69),(256,405,57),(252,457,49),(257,504,18)],
     [(358,182,21),(394,239,54),(405,306,58),(392,355,64),(401,397,46),(394,441,37),(363,491,25)],
     [(382,163,20),(357,243,51),(359,303,66),(373,362,63),(371,409,54),(354,445,45),(346,478,31)],
     [(409,177,28),(443,209,47),(448,279,54),(430,328,57),(411,360,56),(423,406,49)],
     [(421,168,22),(453,224,53),(479,260,49),(507,297,44),(504,330,35),(496,353,26)]
    ]:
        rear(R(7.6,12.14),R(3.78,5.43),pts,R(-.65,.65),R(23,38),1,1.07)
    for pts in [
     [(297,155,24),(310,195,53),(338,261,68),(328,313,71),(307,358,72),(318,406,62)],
     [(295,151,14),(254,202,61),(248,239,67),(270,299,74),(258,358,72),(228,400,61)],
     [(315,139,17),(287,180,48),(268,223,66),(274,274,77),(305,305,73),(318,346,67)],
     [(304,153,23),(259,180,50),(221,208,61),(203,286,69),(174,328,64),(149,379,54)],
     [(296,165,24),(344,200,61),(359,232,70),(356,298,74),(375,336,66),(382,388,59)],
     [(287,165,31),(326,213,66),(374,246,69),(394,292,68),(384,330,65),(360,362,67)],
     [(334,172,23),(397,228,61),(427,273,64),(423,314,65),(413,358,61)],
     [(317,163,17),(360,171,48),(384,184,58),(413,209,63),(471,237,55)],
     [(318,139,18),(290,163,53),(255,177,60),(212,172,61),(177,189,51),(140,247,47)],
     [(245,175,17),(205,192,54),(177,235,64),(163,283,59),(130,316,49),(114,356,43)],
     [(253,182,32),(236,235,67),(224,291,73),(186,346,63),(148,370,56)],
     [(229,316,44),(222,357,68),(199,395,61),(190,434,50),(199,458,32)]
    ]:
        rear(R(4.31,9.1),R(2.06,3.83),pts,R(-.47,.67),R(24,41),1,1.15)
    groom.finish()
    # Short tapered locks at the transition from ear to neck.
    groom=Groom('23    耳后的碎发    /    Nape wisps')
    for pts in [
     [(138,331,-12),(121,387,-18),(120,417,-13),(129,438,-11),(123,466,-2)],
     [(136,344,-15),(126,387,-19),(141,418,-26),(145,449,-21),(142,476,-12)],
     [(155,362,-16),(174,409,-25),(175,451,-23),(177,490,-14),(166,508,-3)],
     [(164,371,-10),(179,411,-21),(178,453,-25),(188,483,-19),(190,510,-9)],
     [(190,395,-16),(178,439,-21),(194,483,-18),(204,502,-16),(204,520,-8)],
     [(175,365,-10),(177,411,-24),(184,445,-27),(190,478,-18),(169,494,-8)],
     [(183,372,-31),(184,422,-38),(200,457,-35),(203,484,-26),(198,505,-18)],
     [(198,390,-22),(207,436,-38),(220,465,-35),(221,496,-22),(233,511,-10)],
     [(217,373,-13),(223,423,-30),(241,464,-37),(244,486,-22),(243,521,-10)],
     [(218,410,-17),(241,455,-36),(238,475,-32),(252,498,-23),(259,514,-8)],
     [(432,281,-21),(454,325,-22),(453,377,-16),(470,406,-7),(466,432,-3)],
     [(420,298,-14),(437,350,-23),(447,382,-21),(438,397,-14),(446,438,-6)],
     [(411,305,-13),(434,352,-24),(424,399,-25),(432,431,-16),(420,454,-7)],
     [(405,304,-13),(419,343,-24),(413,385,-26),(406,422,-19),(413,466,-9)],
     [(396,323,-19),(405,367,-32),(391,409,-30),(399,446,-22),(386,476,-15)],
     [(446,295,-11),(457,336,-23),(464,369,-15),(458,395,-6),(479,415,2)],
     [(373,364,-21),(376,400,-30),(379,429,-29),(368,465,-14),(381,481,-6)]
    ]:
        front(R(3.36,6.16),R(1.89,3.19),pts,R(-.41,.56),R(18,25),1,1.08)
    groom.finish()

    groom=Groom('24    逆光发梢    /    Catch lights')
    for pts in [
        [(137,239,47),(172,292,71),(202,318,73),(208,343,67),(201,362,62)],
        [(331,164,51),(289,198,79),(245,254,83),(247,285,79),(231,324,65),(225,362,54)],
        [(323,171,44),(269,202,78),(237,266,82),(222,305,77),(198,340,61),(185,382,57)],
        [(264,202,38),(263,248,82),(258,284,88),(266,313,86),(291,347,76),(317,362,69)],
        [(263,204,51),(251,228,83),(243,279,89),(245,322,76),(231,349,71)],
        [(308,158,28),(255,144,56),(214,145,66),(142,194,69),(97,195,61),(60,171,32)],
        [(218,177,36),(202,189,75),(186,240,84),(146,302,79),(117,324,71),(82,316,44)],
        [(224,176,39),(206,223,68),(184,272,73),(141,331,66),(107,358,54),(94,383,30)],
        [(217,212,45),(178,268,71),(151,291,78),(85,300,58),(55,337,35)],
        [(335,175,34),(366,190,73),(377,237,84),(387,272,79),(381,300,74)],
        [(356,138,42),(390,179,61),(415,217,70),(480,252,59),(505,276,38)],
        [(337,140,43),(394,145,62),(439,183,66),(485,219,51),(520,213,31)],
        [(359,164,39),(421,182,63),(452,159,53),(472,155,38),(504,165,17)],
        [(284,148,34),(222,112,39),(191,111,36),(167,130,24),(134,110,4)],
        [(321,151,32),(292,117,52),(265,88,37),(254,72,29),(213,51,7)],
        [(329,162,21),(359,111,39),(397,93,41),(434,92,34),(473,73,13)]
    ]:
        silk(ff,R(1.08,2.35),round(R(17,34)),pts,.87,1.04)
    for pts in [
        [(155,306,32),(180,361,53),(187,419,49),(174,451,37),(181,487,20),(168,519,15)],
        [(192,309,34),(173,382,56),(195,431,48),(209,463,41),(211,493,34),(195,524,21)],
        [(169,343,31),(162,387,51),(162,443,44),(143,467,38),(137,493,18)],
        [(161,335,22),(176,382,48),(154,425,43),(130,438,35),(112,478,26)],
        [(184,342,39),(150,392,41),(119,429,31),(103,464,18),(88,478,8)],
        [(194,342,21),(176,397,46),(187,436,43),(183,480,32),(191,506,18)],
        [(187,335,36),(181,371,46),(160,419,51),(145,457,43),(154,491,33),(138,521,21)]
    ]:
        side(R(4.91,7.61),R(2.34,3.32),pts,R(-.23,.48),R(21,36),1,1.39)
    groom.finish()

    groom=Groom('25    眉前弧线    /    Forehead layers')
    front(7.32,3.34,[(276,176,37),(218,223,63),(180,274,67),(162,319,56),(159,346,51),(153,364,38)],-.318,36,2,1.14)
    front(6.67,2.71,[(271,167,24),(235,219,59),(223,269,77),(220,304,72),(224,331,67),(225,352,63)],.32,34,1,1.19)
    front(4.82,2.2,[(315,162,42),(257,206,77),(234,273,85),(239,309,82),(268,341,79),(282,370,73)],-.19,31,2,1.12)
    front(4.16,2.01,[(316,161,33),(293,203,81),(278,248,86),(282,284,84),(309,315,76)],.18,22,1,.95)
    front(5.22,2.14,[(372,148,39),(386,189,66),(399,229,79),(397,274,70),(385,306,64)],.17,34,2,1.24)
    front(5.19,1.94,[(423,218,41),(450,283,52),(464,347,41),(453,370,29),(459,392,24)],-.19,30,1,1.08)
    front(4.27,1.95,[(152,312,31),(133,355,49),(145,393,48),(164,412,35),(180,453,27)],.11,29,2,1.15)
    groom.finish()

    groom=Groom('26    颊边短发    /    Short curls')
    for pts in [
     [(398,332,-22),(434,374,-33),(427,408,-25),(432,436,-14),(425,456,-7)],
     [(412,322,-18),(440,361,-36),(451,394,-24),(446,414,-20),(458,434,-6)],
     [(379,337,-17),(405,370,-29),(407,422,-25),(389,450,-22),(393,483,-12)],
     [(377,376,-11),(368,413,-22),(370,458,-21),(357,483,-16),(361,493,-9)],
     [(407,361,-9),(417,392,-24),(402,423,-29),(407,451,-18),(406,465,-11)],
     [(184,349,-12),(217,389,-23),(210,431,-24),(221,460,-14),(217,493,-4),(213,515,-3)],
     [(148,371,-9),(140,406,-27),(151,448,-18),(136,470,-9),(143,488,-4)],
     [(189,346,-17),(197,399,-32),(218,451,-28),(237,479,-18),(225,515,-4)]
    ]:
        front(R(4.34,6.04),R(2.81,3.85),pts,R(-.19,.34),R(19,24),1,1.15)
    silk(ff,1.17,13,[(294,180,27),(246,222,73),(229,263,80),(218,311,71),(225,346,67),(229,381,65)],.97,.91)
    silk(ff,1.36,15,[(277,177,41),(232,212,78),(236,261,85),(257,318,79),(279,335,74),(302,352,73)],.95,1.21)
    groom.finish()

    # OCCIPITAL
    # Layers laid in the head's own spherical coordinate system.
    # Keep roots below the bedding, place the body and tip outside it in every direction.
    # theta is the azimuth in degrees from the forehead; elevation at the crown is +90.
    def posterior(points,w,h,count,twist=0,split=1,fuzz=.9,shade=None,drape=.96):
        samples=[]
        for a,b,r in points:
            x=skullp(radians(a),radians(b),r)
            samples.append(x)
        tuft(samples,w,h,None,twist,count,split,fuzz,shade,drape)
    rg=random.Random(54147)
    r3=rg.uniform
    groom=Groom('27    枕部内层    /    Occipital underlocks')
    # Mid and low rows interleave on the back; the lateral limits track the ears.
    for row,(lo,hi,n,lat) in enumerate([(115,247,18,-48),(87,271,25,-23),(79,286,24,5),(61,303,21,28)]):
        for j in range(n):
            a=blend(lo,hi,(j+.38+(row%2)*.44)/n)+r3(-1.3,1.3)
            b=lat+4.8*sin(.124*a+.75*row)+r3(-4.3,4.3)
            b+=step(131,84,min(a,360-a))*5
            drift=5.8*sin(a*.057+row*.88)+r3(-3,3)
            twist=r3(-.33,.31)
            radius=step(78,119,min(a,360-a))
            w=r3(8.92,11.48)*(1.-.053*row)
            h=r3(3.05,4.11)
            bend=7.8*sin(a*.049+.42*row)+r3(-2.51,2.16)
            y=r3(8.45,10.01)+radius*.35
            posterior([(a-8,b+58,-1),(a-6,b+44,5.14),
               (a-1,b+32,y-.91),(a+drift*.7,b+19,y+.74),
               (a+drift+.35*bend,b+8,y+.52),(a+drift+bend,b-5,y+r3(-1.96,1.04))],
                w,h,12,twist,0,.58,rg.choice(['100a0b','191015','130d0f','170f0e','1b1010']))
    groom.finish()

    groom=Groom('28    发旋的底层    /    Crown rosette')
    def crownP(a,d,l=0):
        # Tangential rosette centred slightly aft of the vertex of the skull.
        v=skullp(radians(a),radians(90-d),l)
        v.x+=1.29*step(53,0,d);v.y-=6.91*step(62,0,d)
        return v
    for i in range(25):
        a=360*i/25+r3(-5,5)
        sweep=r3(26.1,53.8)
        d=r3(35,55)-step(81,32,abs(ad(radians(a)))*180/pi)*5
        p=[crownP(a-sweep*1.37,-15.,1.56),crownP(a-sweep*1.18,-4.,7.),
           crownP(a-sweep,7.,9.11),crownP(a-sweep*.64,.41*d,10.46),
           crownP(a-sweep*.26,.71*d,10.73),crownP(a+.98,d,11.1)]
        tuft(p,r3(6.57,9.8),r3(2.78,4.13),None,r3(-.36,.37),17,0,.71)
    groom.finish()

    groom=Groom('29    枕部发束    /    Rear flow')
    # Long arcs comb off the whorl, break at the occipital bone, and feather into the nape.
    for row,(leftLimit,rightLimit,n,low) in enumerate([(123,239,12,-50),(97,256,14,-28),(89,272,15,-3),(78,284,13,17)]):
        for j in range(n):
            a=blend(leftLimit,rightLimit,(j+.49)/n)+r3(-2.12,2.12)
            k=sin(a*.055+row*1.82)
            b=low+5.01*k+r3(-6.1,7.1)
            r=r3(10.67,15.79)
            lean=r3(-6.9,6.1)+6.8*sin(.049*a-.71*row)
            w=r3(5.91,9.33);h=r3(2.38,4.07)
            curl=r3(.72,1.4)*cos(a*.052+row*1.48)
            shift=r3(-3.5,5.63)
            pts=[(a+11.15-lean*.35,b+69,2),(a+10.1+shift,b+52,r-.95),
                (a+.23*lean+shift,b+35,r+2.4),(a-4.1-.83*lean,b+21,r+3.21),
                (a-6.9-lean*.52,b+8,r+1.4),(a+curl*11.21,b-6.7+3.34*k,r+r3(-.81,4.25))]
            posterior(pts,w,h,r3(19,28),r3(-.59,.51),1,.89,None,r3(.83,1.14))
    groom.finish()

    groom=Groom('30    绕过发旋    /    Whorl arcs')
    for j in range(17):
        a=j*360/17+r3(-6.4,7.)
        z=r3(8.7,13.67)
        pt=[crownP(a-61,-13,1.),crownP(a-59,1,z),
            crownP(a-37,17,z+3.75),crownP(a-9,28,z+3.27),
            crownP(a+2,39,z+2.63),crownP(a+r3(-23,11),r3(43,58),z+r3(1.53,5.32))]
        tuft(pt,r3(4.4,7.5),r3(2.62,3.45),None,r3(-.59,.44),21,1,1.01)
    groom.finish()

    # Off-centre parting, with a few reverse bends that lose their direction toward the tips.
    groom=Groom('31    斜向碎束    /    Staggered layers')
    rg=random.Random(100247);r3=rg.uniform
    for pts in [
     [(202,62,4),(197,50,18),(191,32,20),(177,10,22),(166,-8,20),(173,-23,18)],
     [(205,53,2),(199,39,14),(192,19,23),(180,2,21),(181,-13,20),(187,-29,20)],
     [(173,38,4),(174,19,16),(167,2,20),(170,-11,22),(176,-28,21),(167,-49,16)],
     [(148,22,1),(157,9,15),(149,-12,20),(146,-26,21),(153,-37,21),(152,-51,14)],
     [(153,17,3),(145,1,14),(150,-14,20),(162,-23,21),(166,-36,21),(159,-53,18)],
     [(137,48,1),(143,34,16),(139,19,19),(124,8,21),(120,-8,21),(127,-21,17)],
     [(154,49,2),(158,37,14),(156,21,17),(143,-1,20),(141,-13,21),(149,-29,18)],
     [(208,28,3),(206,12,13),(213,-4,21),(218,-19,21),(214,-33,18),(202,-42,16)],
     [(197,13,4),(193,2,16),(184,-9,20),(186,-22,21),(196,-37,21),(191,-50,17)],
     [(186,-1,5),(181,-16,15),(166,-27,20),(156,-38,21),(158,-49,19),(169,-62,16)],
     [(200,-11,3),(201,-24,16),(195,-32,21),(189,-45,23),(200,-61,20)],
     [(219,-6,1),(216,-20,15),(207,-26,18),(205,-42,20),(210,-54,15)],
     [(193,57,3),(207,44,14),(217,35,21),(226,13,21),(223,-7,19),(212,-17,15)],
     [(218,47,3),(235,36,17),(238,20,23),(227,8,21),(230,-6,20),(242,-18,20)],
     [(211,64,3),(223,51,15),(243,34,20),(244,18,22),(246,8,23),(255,-5,17)],
     [(247,41,6),(250,28,14),(244,10,19),(236,-1,23),(239,-13,22),(247,-24,15)],
     [(131,69,6),(154,56,18),(165,41,20),(165,26,22),(155,12,21),(140,9,18)],
     [(228,69,7),(208,55,17),(200,41,18),(199,19,24),(193,9,21),(180,2,19)]
    ]:
        posterior(pts,r3(4.58,8.04),r3(2.48,3.89),r3(24,32),r3(-.67,.69),2,1.104,rg.choice(['1a0e0f','201615','170f10','261918']),r3(.96,1.18))
    # Lift stray tips off the main waves, without a row of identical roots at the neckline.
    for j in range(27):
        a=127+j*4.08+r3(-3.,3.);b=r3(-38.7,-9);k=r3(-12,14)
        p=[(a-6,b+36,4),(a+1,b+23,14.3),(a+k*.41,b+9,r3(18,21)),
           (a+k,b-4,r3(17.16,21.9)),(a+k+r3(-9.,11.),b-r3(8,19),r3(12.26,17.97))]
        posterior(p,r3(2.17,3.96),r3(1.17,2.52),r3(11,21),r3(-.46,.67),0,1.32,None,1.08)
    groom.finish()

    # Broken surface curls. Leave irregular windowing between the tips, taper claws in pairs.
    groom=Groom('32    外层碎卷    /    Separated arcs')
    rg=random.Random(9281);r3=rg.uniform
    for points,w,h in [
     ([(173,49,4),(184,33,18),(187,17,25),(181,7,24),(174,-5,24),(176,-17,23),(182,-27,19)],4.41,2.32),
     ([(182,48,2),(188,34,17),(185,22,24),(174,11,25),(171,1,23),(172,-10,21)],2.36,1.71),
     ([(191,52,5),(199,36,18),(202,24,28),(196,10,26),(192,4,22),(191,-6,21),(197,-15,25)],4.75,2.61),
     ([(206,35,2),(201,21,15),(198,10,22),(197,1,24),(203,-8,26),(206,-19,25),(202,-28,22)],3.79,1.91),
     ([(222,46,2),(213,28,16),(208,18,22),(210,7,23),(214,-7,22),(210,-17,19)],2.51,1.46),
     ([(229,54,4),(221,32,16),(224,18,22),(231,6,24),(232,-6,23),(221,-17,25)],3.74,2.07),
     ([(166,36,3),(168,19,16),(164,6,22),(157,-5,25),(155,-16,24),(158,-23,23),(156,-33,20)],3.85,1.95),
     ([(140,11,4),(144,-4,16),(151,-14,23),(153,-24,25),(150,-31,23),(144,-36,21),(143,-43,22)],3.52,1.88),
     ([(165,11,2),(166,-5,14),(160,-17,20),(149,-24,23),(143,-31,20),(146,-41,21)],3.17,1.76),
     ([(187,7,5),(176,-7,16),(174,-19,21),(178,-29,19),(177,-38,20),(167,-52,19)],3.49,1.85),
     ([(193,15,4),(191,-1,12),(184,-17,22),(185,-30,22),(191,-38,21),(189,-48,19)],2.72,1.63),
     ([(199,2,4),(203,-12,17),(202,-25,23),(195,-35,21),(188,-45,24),(190,-56,21)],2.96,1.56),
     ([(178,68,4),(168,52,16),(152,41,22),(152,29,25),(157,22,25),(158,16,23),(155,10,22)],3.84,2.12),
     ([(139,35,3),(143,23,19),(147,13,23),(144,2,21),(136,-8,21),(134,-21,23)],3.35,1.78),
     ([(204,63,6),(218,49,14),(219,37,24),(211,31,25),(199,28,28),(191,20,30)],2.63,1.3)
    ]:
        posterior(points,w,h,r3(16,26),r3(-.96,1.06),2,1.217,rg.choice(['1b1315','231615','170d11','1b1011','281717']),r3(.91,1.14))
    groom.finish()

    # Low band of fine, staggered lengths alongside the helix. Work in head coordinates,
    # with an independent parting on each side of the tilted neck.
    groom=Groom('33    耳后与后颈碎发    /    Behind the ears')
    rg=random.Random(8761);r3=rg.uniform
    for s in (1,-1):
        for row in range(2):
            num=20 if row==0 else 16
            for j in range(num):
                a=blend(84.2,175.8,(j+.32+.23*row)/num)+r3(-1.2,1.2)
                border=degrees(lowerline(radians(s*a)))
                nape=step(115.,142.,a)
                b=border-r3(3.7,10.6)+row*9
                b=max(-79.3,b)
                # Bend around the ear and let tips fan inwards along the nape.
                side=r3(-3.75,4.75)+2.1*sin(.114*a+.2*row)
                land=r3(2.2,6.3)-step(129,102,a)*3.115
                fall=r3(4.92,8.9)+2.89*row
                da=r3(-6,5)
                path=[(s*(a+da+2.2),b+45,1.53),
                      (s*(a+1.+.75*da),b+35,fall*.91),
                      (s*(a-.56*side),b+23,fall+1.74),
                      (s*(a-1.+.53*side),b+12,fall+2.31),
                      (s*(a+side+.81*land),b+4,fall+1.76),
                      (s*(a+.5*side+land),b-r3(1.,4.8),fall+.68)]
                w=r3(4.58,6.79)*(1.-nape*.18)
                posterior(path,w,r3(1.95,3.13),r3(10,16),r3(-.64,.68),j%3==1,.789,rg.choice(['180f10','1c1313','211419','261815']),r3(.83,1.08))
        # Curled sideburn at the front of the ear, behind the long fringe.
        for j in range(9):
            a=66+j*2.8
            b=degrees(lowerline(radians(s*a)))-r3(4.4,11.1)
            pts=[(s*(a+7),b+40,0),(s*(a+5),b+27,5.8),(s*(a-1),b+16,8.4),
                 (s*(a-3),b+5,7.8),(s*(a+r3(-2.9,5)),b-2.4,5.9)]
            posterior(pts,r3(3.48,4.71),r3(1.69,2.49),12.,r3(-.56,.52),0,.836,None,1.02)
    groom.finish()

    # Drawing coordinates above live on the pattern, not on the user's reference.
    # Move the mount into the measured chin frame only after the guides have been fitted.
    root.parent=piece.head
    root.scale=tuple(x/U for x in piece.d.get('groom_scale',(1.034,1.035,1.012)))
    head.location=co(piece.d.get('groom_origin',(0.,-.45,53.1)))*U
    head.rotation_euler=(0.,0.,0.)
    for part in hairgroup.objects:
        if part.type=='MESH' and part.data.color_attributes.get('Tint'):
            part.data.color_attributes['Tint'].name='Root to tip'
            part['Guides']=int(part.get('发束数',0))
        if part.type=='CURVE':
            part['Strands']=len(part.data.splines)
    for shader in locks.node_tree.nodes:
        if shader.type=='VERTEX_COLOR':shader.layer_name='Root to tip'
