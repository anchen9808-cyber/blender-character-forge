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
    ct=base=group('00   Pattern • waves',asset)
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
    root=node('Pattern | waves',piece.s.root,size=18)
    head=node('Groom | mount',root,(7.6,1.35,361.6),(6.85,11.5,9.04),32)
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

    # The registered front view spans design pixels. +d points at the viewer.
    def local_matrix(o):
        mirror=np.diag([1.,-1.,1.])
        return mirror@np.array(o.rotation_euler.to_matrix())@mirror
    Hmat=local_matrix(head)
    Hoffset=np.array(co(head.location))/U
    Hinv=np.linalg.inv(Hmat[np.ix_([0,2],[0,2])])
    def screen_local(x,y,d):
        a,c=Hinv@(np.array((x-135.,974.-y))-Hoffset[[0,2]]-Hmat[[0,2],1]*d)
        return V((a,d,c))
    def world_local(x,d,z):return V(Hmat.T@(np.array((x,d,z))-Hoffset))
    def local_world(p):return V(Hmat@np.array(p)+Hoffset)
    def drawpath(points):return [screen_local(*p) for p in points]
    def hm(pts):return [V(a) for a in pts]

    def dye(label,c,r=.7,**kw):return material(label,c,r,**kw)

    # Closed headphones remain on their own mount.
    # Closed over-ear headphones. The curved headband and both pivots belong to the head.
    ct=audio=group('04    向日葵    /    HEADPHONES',asset)
    hp_y=material('耳机    /    Butter yellow','ebbe18',.302,coat=.145,spec=.278)
    hp_cap=material('耳机    /    Glaze','f4c622',.303,coat=.161,spec=.306)
    hp_rim=material('耳机    /    Honey','e1ab0d',.32,coat=.178)
    hp_pad=material('耳垫    /    Charcoal','201b1c',.567,spec=.243,sheen=.089)
    hp_inner=material('耳垫    /    Lining','100e14',.711)
    hp_piping=material('滚边    /    Binding','433432',.52,spec=.319)
    hp_wire=material('弹簧钢    /    Smoke','443a32',.315,metal=.771,spec=.398)
    hp_metal=material('耳机镀层    /    Nickel','c69852',.262,metal=.664,coat=.222)
    hp_flash=material('耳机镀层    /    Brass','f2d39e',.197,metal=.731,coat=.226)
    hp_black=material('通话孔    /    Acoustic port','21191a',.732)
    hp_line=material('接缝    /    Occlusion','77471c',.55)
    hp_mark=material('指示    /    Bead','fff4c6',.312,coat=.23)


    headphone=node('04    金盏花    /    SUNSET STEREO',head,size=10)
    # The frame sits above the compressed hair. Head space is shared with the groom.
    def bow(t):
        a=abs(t)
        return V((66.7*sin(t),13.4+17.7*cos(t)**1.19,11.6+63.02*cos(t)))
    def band_row(t,u,v,w):
        p=bow(t)
        n=norm((sin(t),-.14*cos(t),cos(t)*1.046))
        q=norm((.12*sin(t)*cos(t),1,.13*cos(t)**2))
        return p+n*u+q*v+V((0,0,w))
    def headband():
        for label,offset,r,w,mat,e in [('内衬    /    Velour',-2.26,1.83,6.52,hp_pad,.68),('皮革包边    /    Binding',-.89,.76,6.84,hp_rim,.5),('鹅黄头梁    /    Arch',.387,2.49,6.75,hp_y,.452)]:
            rows=[]
            for j in range(143):
                t=(j/142-.5)*2.972
                fac=1.-.16*step(1.27,1.54,abs(t))
                rows.append(loop(24,lambda a:band_row(t,offset+r*sp(cos(a),e),w*fac*sp(sin(a),e),0.)))
            rings(label,rows,mat,headphone)
        for side in (-1,1):
            trackpts=[band_row(i*1.378/78,-2.553,6.39*side,0) for i in range(-78,79)]
            tube('梁垫滚边    /    Earcup piping',trackpts,.184,hp_piping,headphone,n=8,k=0)
    headband()
    def cup(s):
        lab='L' if s>0 else 'R'
        p=node(lab+'    /    耳罩挂点',headphone,(s*67.69,9.91,-21.63),(-4.3,-s*5.85,2.46-s*6.42),7)
        def xyz(dx,y,z):return V((s*dx*(1.179 if s==1 else 1.05),y,z))
        def plate(name,profile,mat,seg=96):
            return rings(name,[loop(seg,lambda a:xyz(x,r*sin(a),k*cos(a))) for x,r,k in profile],mat,p)
        def line(name,x,rad,th,ma):
            return cycle(name,xyz(x,0,0),X*s,(rad[1],rad[0]),th,ma,p,n=92,m=9)
        pad=[(-8.91,11.67,14.56),(-9.74,11.41,14.34),(-14.12,11.71,15.15),(-16.57,12.6,16.42),(-17.18,14.52,18.88),(-17.13,16.95,20.61),(-16.23,19.91,22.91),(-14.71,21.24,24.36),(-12.75,21.91,24.96),(-9.41,22.04,25.14),(-7.52,21.46,24.72),(-6.65,20.51,23.68)]
        padrows=[]
        for j,(x,ry,rz) in enumerate(pad):
            def cushion(t):
                stretch=.112*cos(53*t+.23*sin(18*t)+j*.11)*cos(t*4.123+j*.2)+.067*sin(77*t)
                stretch*=g((j-6.)/4)
                return xyz(x+stretch*.73,(ry+stretch)*sin(t),(rz+stretch)*cos(t))
            padrows.append(loop(196,cushion))
        rings(lab+'    /    泡棉耳垫',padrows,hp_pad,p,caps=False,cy=True,sub=1)
        plate('单元防尘布    /    Mesh',[(-9.56,15,18),(-8.49,20.,24.)],hp_inner)
        line('皮革缝线    /    Piping',-9.68,(22.11,25.19),.219,hp_piping)
        plate(lab+'    /    声腔底座',[(-8.6,19.5,23.54),(-8.41,22.16,25.05),(-7.7,22.47,25.4),(-7.35,22.55,25.71),(-6.21,22.55,25.76),(-5.52,22.45,25.45)],hp_rim)
        plate('注塑内壳    /    Inner cup',[(-7.5,21.97,25.57),(-7.22,22.42,25.86),(-6.57,22.87,26.26),(-5.55,23.09,26.55),(-2.,23.22,26.69),(-1.64,23.15,26.61),(-1.49,22.85,26.42)],hp_y)
        plate('耳罩缝隙    /    Gasket',[(-1.51,22.85,26.42),(-.33,22.76,26.36)],hp_line)
        line('细金线    /    Fillet',-1.29,(23.01,26.46),.35,hp_flash)
        line('细金线    /    Fillet',-.58,(22.82,26.44),.29,hp_metal)
        plate(lab+'    /    外壳弧面',[(-.72,22.68,26.12),(-.44,22.96,26.48),(-.012,23.01,26.51),(1.31,22.89,26.47),(3.06,22.67,26.22),(4.93,22.08,25.77),(7.16,21.11,24.78),(8.69,20.02,23.32),(9.96,18.51,21.83),(11.07,16.9,20.14),(12.12,14.85,17.71),(13.04,11.61,13.76),(13.4,9.72,10.16),(13.48,8.77,8.98),(13.49,8.2,8.2),(13.39,7.45,7.45),(13.06,7.2,7.2)],hp_cap,120)
        line('声腔收边    /    Seal',13.52,(7.32,7.32),.43,hp_line)
        line('金属环    /    Medallion',13.73,(7.13,7.13),.659,hp_metal)
        line('高光边    /    Bead',14.18,(7.08,7.08),.279,hp_flash)
        plate('中央触控    /    Center cap',[(13.22,6.89,6.89),(13.82,6.51,6.51),(14.09,6.19,6.19),(14.21,5.7,5.7),(14.395,3.1,3.1),(14.44,.54,.54)],hp_y,76)
        # Rim switch and microphone, positioned on the bottom-facing arc of the left ear cup.
        if s==1:
            for k in range(3):
                t=pi+.38+k*.077
                v=norm((0,sin(t),cos(t)))
                pt=xyz(-4.06,23.125*sin(t),26.67*cos(t))
                peg('麦克风微孔    /    Intake',pt,v,.468,.263,hp_black,p,.058,18)
                cycle('微孔倒角    /    Lip',pt+v*.076,v,.519,.071,hp_rim,p,n=18,m=6)
            for k in (-1,1):
                t=-2.24+k*.139
                v=norm((0,sin(t),cos(t)))
                pt=xyz(-4.02,23.12*sin(t),26.64*cos(t))
                peg('侧键    /    Volume',pt,v,1.78,1.35,hp_rim,p,.27)
                peg('侧键顶面    /    Key',pt+v*.638,v,1.57,.454,hp_y,p,.157)
                tube('键标    /    Minus',[pt+v*.88-X*.794,pt+v*.88+X*.794],.093,hp_metal,p,n=6)
                if k>0:tube('键标    /    Plus',[pt+v*.88-X.cross(v)*.79,pt+v*.88+X.cross(v)*.79],.093,hp_metal,p,n=6)
        else:
            t=pi+.16
            v=norm((0,sin(t),cos(t)))
            pt=xyz(-4.19,23.083*sin(t),26.7*cos(t))
            peg('充电触点    /    Port',pt,v,1.39,.428,hp_line,p,.138)
            cycle('充电圈    /    Inlay',pt+v*.134,v,1.196,.27,hp_metal,p,n=32,m=8)
            peg('触点    /    Pin',pt+v*.196,v,.467,.159,hp_flash,p,.06,n=24)
        # A two-legged steel yoke wraps around the shell in depth.
        pivot=xyz(2.17,5.48,33.28)
        gg=local_matrix(p)
        P=np.array(co(p.location))/U
        def rel(pt):return V(gg.T@(np.array(pt)-P))
        top=rel(bow(1.48*s))
        for a in (1,-1):
            yoke=[(1.33,5.57+4.54*a,33.46),(.01,5.39+4.64*a,31.18),(.29,4.57+5.92*a,27.58),(1.18,2.68+12.44*a,22.61),(1.61,1.04+20.83*a,13.31),(1.74,23.84*a,4.23),(1.52,23.83*a,-1.91)]
            tube('钢制悬臂    /    Spring',[xyz(*q) for q in yoke],.574,hp_wire if a>0 else hp_metal,p,n=13,k=8)
            tube('臂上镀层    /    Sleeve',[xyz(*q) for q in yoke[:4]],[.716,.719,.65,.634],hp_flash,p,n=13,k=7)
            pt=xyz(1.51,a*23.17,-1.63)
            peg('耳罩转轴    /    Swivel',pt,Y*a,3.44,2.49,hp_y,p,.501,48)
            peg('转轴封边    /    Disk',pt+Y*a*1.15,Y*a,2.58,.469,hp_rim,p,.146,42)
            peg('转轴端盖    /    Disk',pt+Y*a*1.43,Y*a,2.257,.326,hp_cap,p,.132,42)
        peg('转动头    /    Pivot',pivot,Y,3.699,10.34,hp_y,p,.682,64)
        for a in (-1,1):
            peg('耳机铰链    /    Hinge',pivot+Y*a*4.81,Y*a,3.68,1.19,hp_metal,p,.226,54)
            peg('铰链头    /    Cap',pivot+Y*a*5.498,Y*a,3.11,1.11,hp_y,p,.352,56)
            peg('铆钉    /    Rivet',pivot+Y*a*6.026,Y*a,.789,.241,hp_flash,p,.072,31)
        ribbon('伸缩支架    /    Slide',[pivot,blend(pivot,top,.35),blend(pivot,top,.77),top],4.4,1.82,hp_y,p,up=X,n=20)
        ribbon('套筒    /    Cuff',[blend(pivot,top,.587),top,rel(bow(1.462*s))],5.952,3.025,hp_cap,p,up=X,n=24)
        ribbon('套筒分型线    /    Slot',[blend(pivot,top,.546),blend(pivot,top,.624)],5.49,2.4,hp_rim,p,up=X,n=20)
    for side in (-1,1):cup(side)


    ct=hairgroup=group('03    乌木长卷发    /    EBONY WAVES',asset)
    capmat=material('发根    /    Charcoal','160f10',.641,spec=.083)
    locks=material('发束    /    Sable','1d1315',.494,colors=True,spec=.197)
    fibrils=[dye('发丝    /    Fibre '+str(i+1),c,r,spec=k) for i,(c,r,k) in enumerate([
        ('170e10',.528,.177),('24191a',.492,.241),('422923',.456,.259),('120c0b',.58,.164),('33211e',.49,.222)])]
    for ma in [locks,*fibrils]:
        ma.node_tree.nodes.get('Principled BSDF').inputs['Specular Tint'].default_value=(1.,.959,.919,1.)
    hairroot=node('发旋与发际    /    HAIR',head,size=24)


    def scalp(t,h,l=0):
        a=sin(t);b=cos(t)
        return V(((57.51+l)*cos(h)*a,(62.79+1.64*b+l)*cos(h)*b*(1+.142*a*a)+3.17,4.65+(62.67+l)*sin(h)))
    def growth(t):
        u=abs(ad(t))
        return .782-.71*step(.49,1.34,u)-1.19*step(1.28,2.17,u)+.028*sin(7*t)+.039*sin(t*12+.63)
    rows=[loop(144,lambda t:V((14.*sin(t),17+16*cos(t),1.)))]
    for j in range(47):
        def cap(t):
            f=j/46
            h=blend(growth(t),1.568,f)
            p=scalp(t,h,2.37+.642*cos(t*16+f*4.53)-4.75*step(.18,0,f))
            q=step(1.41,2.36,abs(ad(t)))
            lower=step(-19,-44,p.z)
            p.x*=1+.046*q*lower
            # The padded hinge presses the root layer, the outer tufts slide over it.
            p.x*=1.-.047*bell(p.y-1.5,p.z-7.,29.34,21.6)
            p.y-=.63*q*cos(h)
            return p.lerp(V((0.,11.,2.)),(.23+.24*step(.48,1.58,abs(ad(t))))*step(.216+.092*lower,.0,f))
        rows.append(loop(144,cap))
    rows[1:1]=[[a.lerp(b,f) for a,b in zip(rows[0],rows[1])] for f in (.25,.5,.75)]
    basehair=rings('底发    /    Undercoat',rows,capmat,hairroot)
    basehair['review']='undercoat'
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
        p.inputs['Anisotropic'].default_value=.613
        attr=n.new('ShaderNodeAttribute');attr.attribute_name='GroomUV'
        attr.label='沿发束排列的细丝'
        noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=35
        noise.inputs['Detail'].default_value=2.4;noise.inputs['Roughness'].default_value=.57
        link(attr.outputs['Vector'],noise.inputs[0])
        ramp=n.new('ShaderNodeMapRange');ramp.inputs[1].default_value=.21;ramp.inputs[2].default_value=.84
        ramp.inputs[3].default_value=.462;ramp.inputs[4].default_value=.616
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
                zone=int(self.label[:2])
                self.v=groom_fit(self.v,zone)
                o=mesh(self.label,self.v,self.f,locks,hairroot,col=self.col,calc=False)
                for name,data in [('GroomDirection',self.d),('GroomUV',self.u)]:
                    at=o.data.attributes.new(name,'FLOAT_VECTOR','POINT')
                    at.data.foreach_set('vector',np.asarray(data,dtype='f').ravel())
            else:o=hairroot
            o['发束数']=self.n
            o['发丝数']=len(self.line)
            if piece.d.get('locks_only',False):return
            if self.line:
                counts=np.cumsum([0]+[len(pt) for j,pt,r in self.line])
                allpts=groom_fit(flatten([p for _,p,_ in self.line]),zone)
                self.line=[(j,allpts[counts[i]:counts[i+1]],rad) for i,(j,p,rad) in enumerate(self.line)]
            for k,ma in enumerate(fibrils):
                batch=[(p,r) for j,p,r in self.line if j==k]
                if not batch:continue
                cr=bpy.data.curves.new(self.label+'    /    '+str(k+1),'CURVE')
                cr.dimensions='3D';cr.resolution_u=1;cr.bevel_depth=.101*U;cr.bevel_resolution=0;cr.use_fill_caps=True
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
        for a,b in zip(pp,pp[1:]):lengths.append(lengths[-1]+max(.01,(b-a).length)**.773)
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
        kind=int(groom.label[:2])
        distance=sum((v-u).length for u,v in zip(path,path[1:]))
        n0=max(30,min(81,round(distance*.291))) if not layer else max(23,min(61,round(distance*.235)))
        n=max(n0,32 if kind in (80,81,82) else 20)
        m=(24 if w>7 else 18) if not layer else (12 if w>1.75 else 9)
        if kind in (53,54,55,71,72,73,74,75,76):n=max(n,5*len(path))
        points=knot(path,n)
        if kind<70 and kind not in (8,9,10,11,12,13,14,15,40,41,42,43,44,45):points=anchor_root(points)
        if 1<=kind<=5:
            points=[p+V((0.,0.,1.45*sin(pi*i/n))) for i,p in enumerate(points)]
        # The lobes of the hair are continuous from part to ends.
        for _ in range(2 if kind<40 else 1):
            points=[points[0]]+[(points[i-1]+points[i]*2+points[i+1])*.25 for i in range(1,len(points)-1)]+[points[-1]]
        pathlen=sum((v-u).length for u,v in zip(points,points[1:]))
        nx=[];ny=[];td=[];rx=[];ry=[]
        phase=R(-pi,pi);bend=R(-.24,.24)
        peak=R(.258,.438)
        softness=R(.78,1.096)
        power=R(1.61,2.39)
        rootAmount=R(.18,.368)
        if kind>=70:peak=R(.083,.174)
        def width(t):
            init=rootAmount+(1-rootAmount)*step(-.043,peak,t)
            tail=max(0,1-max(0,(t-peak)/(1.-peak))**power)
            if kind in (80,81,82):
                return (.138+.862*step(0,.091,t))*init*(1.-t)**(1.11*taper)+.002
            if kind in (40,41,42,43):
                return (.025+.975*step(0,.167,t))*init*tail**(softness*taper)*(1.-.568*t)+.002
            return (.026+.974*step(0,.17,t))*init*tail**(softness*taper)*(1.-.26*t)+.002
        base=to_color(tone or rg.choice(['181214','1d1415','1f1417','191214','160e11','180e10','281a19','170e11','100c10','1b1011']))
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
                rib=1+ridge*(.086 if kind<40 else .093)
                out=dy*(q*rib-.169*z*z)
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
            wild=scatter<.159
            loose=scatter<.349
            # Bias to the lit half of the lock, with a minority around the side.
            phase0=R(-1.675,1.675) if i%6 else R(-2.65,2.65)
            sweep=R(-.85,.85)
            curl=R(-.37,.37)
            coil=R(-3.14,3.14)
            swell=(R(.72,1.36) if wild else R(.16,.66) if loose else R(.035,.314))*breed
            tip=R(.021,.093) if wild else R(-.18,.057) if loose else R(-.31,.038)
            sx=R(-.97,.99)*min(7.8,max(1.,w))*wind*(2.37 if wild else 1.23 if loose else .182)
            sy=R(-.94,.94)*h*wind*(1.42 if wild else .53 if loose else .158)
            drift=R(-.92,.92)*(1.37 if loose else .34)*wind
            freq=R(3.2,8.2)
            r0=R(.543,1.189)*(1.71 if i%8==2 and not loose else .76 if wild else 1)
            birth=R(.018,.228)
            num=max(19,min(44,int(pathlen*.173)+10)) if layer==0 else max(16,min(30,int(pathlen*.135)+6))
            if kind in (53,54,55,71,72,73,74,75,76):num=max(num,3*len(path))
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
        emit(path,w,h,up,tw,count,0 if w>3.64 else 1,tone,fuzz,fuzz,drape)
        if len(path)<4:return
        for j in range(split):
            sub=[];side=(-1)**(j+int(rg.random()>.66))
            phase=R(-.9,1.03);follow=R(.39,.95);end=R(-.146,.167)
            frame=None;ridge=R(.56,1.084)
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
            emit(sub,w*amount,h*(.7*amount+.091),up,tw*1.12+R(-.18,.19),max(3,count*.217),1,None,fuzz,fuzz*1.19,R(.69,.93))

    bpy.context.view_layer.update()
    headrot=head.rotation_euler.to_matrix().inverted()
    headpos=head.location/U
    worldrot=head.rotation_euler.to_matrix()
    gx,gy,gz=[co(headrot@co(aa)) for aa in (X,Y,Z)]
    def ff(x,y,d):return screen_local(x,y,d)
    def bb(x,y,d):return world_local(501-x,-d,974-y)
    def ss(x,y,d):return world_local(-d,x-318,974-y)
    def pp(x,y,d):return world_local(d,x-318,974-y)
    def startzone(n,label):
        nonlocal rng,R,groom
        rng=random.Random(4481+n*81)
        R=rng.uniform;groom=Groom('%02d    /    '%n+label);groom.seed=19754+137*n
    def paintlock(w,h,points,tw=.09,c=42,k=2,air=.55,tone=None,taper=.91,proj=ff,up=gy):
        tuft([proj(*p) for p in points],w,h,up,tw,c,k,air,tone,taper)
    def front(*args,**kw):paintlock(*args,**kw)
    def rear(*args,**kw):paintlock(*args,proj=bb,up=-gy,**kw)
    def side(*args,**kw):paintlock(*args,proj=ss,up=-gx,**kw)
    def far(*args,**kw):paintlock(*args,proj=pp,up=gx,**kw)
    def fit_envelope(i,v):
        return v
    # Press fibres in the corridor of the headband at the vertex level, including curve tips.
    def groom_fit(points,zone):
        q=np.asarray(points,dtype='f')
        if q.size==0:return q
        shape=q.shape;q=q.reshape((-1,3))
        x,y,z=q.T
        def smoothstep(a,b,u):
            k=np.clip((u-a)/(b-a),0.,1.)
            return k*k*(3.-2.*k)
        def bound(d):
            return np.maximum(0.,d)
        wing=smoothstep(36.,63.,np.abs(x))
        # Keep distinct banks at the temples. The weight of the cup presses the volume of
        # the locks at the sides without flattening the lengths over the shoulder.
        if zone<60 and zone!=40:
            bank = smoothstep(37.,-8.,z)*smoothstep(-84.,-32.,z)*smoothstep(-9.,-34.,y)
            soft = np.hypot(7.,abs(x)-50.7)
            fold = .5*(abs(x)-50.7 + soft)
            fall = .736 if zone<40 or zone==55 else .186
            x-=np.sign(x)*bank*fold*fall
            # Sculpt an S rather than a circular bob in profile.
            fringe = smoothstep(45.,-4.,z)*smoothstep(-105.,-81.,z)
            y-=smoothstep(-48.,-76.,y)*fringe*(.91+2.4*np.sin(.091*z-.061*x+1.73))
            # Give the nape a longer, lighter succession of layered ends.
            weight = smoothstep(-26.,-71.,z)*smoothstep(-33.,-67.,y)
            z-=weight*(7.61+2.22*np.cos(.236*x-.042*y))
            y-=weight*2.41
            if zone in (31,33,35,37):
                left=smoothstep(2.,-43.,z)*smoothstep(20.,39.,y)
                y-=left*(7.13+.22*abs(z))
                x+=np.sign(x)*left*2.6

        # Route the side silhouette behind the rear rim before bending any guide.
        # This avoids a hard kink when a sparse strand crosses the hardware exclusion cone.
        if zone in (53,54,71,72):
            extent=smoothstep(20.,-8.,z)*smoothstep(-76.,-50.,z)*smoothstep(40.,67.,abs(x))
            fence=-22.28-3.24*np.cos(.057*z)
            y-=extent*.5*(y-fence+np.sqrt((y-fence)**2+14.2))
            if zone in (53,54):
                y-=1.68*extent
        if zone<30:
            if zone<8 or zone==11:
                # Relax short, inward-facing ends to a shared lower outline.
                blend=smoothstep(13.,-70.,z)
                x+=1.84*np.cos(.083*y+.142*z)*blend
                y+=1.72*np.sin(.131*x-.115*z)*blend
            # Guide the long tresses *behind* the cup. Sliding them sideways instead would
            # create a triangular step over the hinge and another step at the jaw.
            side=wing*smoothstep(54.,13.,z)*smoothstep(-85.,-51.,z)
            fence=-14.72-3.4*smoothstep(12.,-16.,z)+.32*smoothstep(-22.,-51.,z)
            gap=y-fence
            y-=side*.5*(gap+np.sqrt(gap*gap+12.42))
            limit=72.22+2.18*smoothstep(13.,48.,z)+6.19*smoothstep(-18.,-58.,z)
            x-=np.sign(x)*smoothstep(56.,17.,z)*smoothstep(-33.,-7.,y)*bound(abs(x)-limit)*.77
        if zone<60 or zone==76:
            # Pull the heavy layers back around the yoke, reserving the outer lane
            # for a small number of fine floating locks. Maintain a soft wall, even in profile.
            wing_x=x+.159*(y-9.91)
            press=np.exp(-((z+20.1)/41.7)**2)*smoothstep(8.,-15.,y)
            width=63.4+2.54*np.sin(y*.188-.091*z)+.93*np.cos(z*.134)
            dif=np.abs(wing_x)-width
            x-=press*np.sign(wing_x)*.838*.5*(dif+np.sqrt(dif*dif+29.))
        if zone>70 and zone<=76:
            x-=np.sign(x)*smoothstep(69.,99.,abs(x))*smoothstep(-97.,-64.,z)*2.18
        if zone not in (80,81,82):
            z0=z-11.6
            t=np.arctan2(abs(x)/66.01,np.maximum(.01,z0)/61.92)
            center=13.4+17.7*np.maximum(np.cos(t),0.)**1.19
            pressure=smoothstep(21.44,6.813,np.abs(y-center))*smoothstep(3.45,15.4,z)
            if 40<=zone<=49:
                pressure=np.maximum(pressure,smoothstep(41.66,21.63,np.abs(y-center))*smoothstep(-9.43,13.4,z))
            radius=np.hypot(x/66.01,z0/61.92)
            factor=1.-pressure*bound(radius-(.941 if 40<=zone<=49 else .957))/np.maximum(1.e-3,radius)
            x*=factor;z[:]=11.6+z0*factor
        # The outside of each cushion is reserved for the hardware.
        if 40<=zone<=49:
            boundary=np.hypot((y-10.77)/24.6,(z+21.74)/27.5)
            f=smoothstep(1.331,.998,boundary)
            x-=np.sign(x)*f*bound(abs(x)-53.01)
            return q.reshape(shape)
        k=np.hypot((y-10.68)/26.1,(z+21.72)/29.42)
        if zone in (61,62,63):
            shell=np.hypot((y-9.96)/23.63,(z+21.71)/26.81)
            # The hinge lies at x ~67. Keep the locks under its stem and behind the cup.
            lim=58.74+5.26*smoothstep(.76,1.34,shell)
            weight=.5*(abs(x)-lim+np.sqrt((abs(x)-lim)**2+1.54))
            x-=np.sign(x)*weight
            return q.reshape(shape)
        f=smoothstep(1.298 if zone>=50 else 1.745,1.012,k)
        f=np.maximum(f,.968*smoothstep(17.,4.,abs(y-14.6))*smoothstep(-22.,-6.,z)*smoothstep(24.,9.,z))
        x-=np.sign(x)*f*bound(abs(x)-54.41)
        return q.reshape(shape)

    # WAVES
    # Long hair. A crown part feeds first the underlayer, then groups of S-shaped locks.
    # Guides follow the tilted head above the ears and bend towards world -Z at the ends.
    def mantle(angle,offset,phase,flow,hem,bend,drape=1.,origin=.0,style=0):
        s=sign(angle);al=abs(angle)
        a=radians(angle)
        front=step(139,71,al);deep=1.-front
        nape=step(95,178,al)
        base=(68.5+offset)*sin(a)
        x1=base;y1=-4.1+(72.7+offset)*cos(a)
        sweep=R(-8.2,8.2)
        width=1.2 if style==0 else 1.52 if style==1 else 1.98
        w=width*flow*.813
        # part grows from forehead towards occipital ridge
        partY=blend(21.,-52.,step(70.,186.,al))+R(-3.,3.)
        if style==2:partY+=R(-3,6.)
        partX=2.1+.063*partY+sin(partY*.15)+s*R(.83,2.83)
        def upper(f):
            v=f*pi*.5
            x=partX*cos(v)+x1*sin(v)+s*deep*5.33*sin(v*2.8)
            d=y1*sin(v)+partY*cos(v)*(1.-f*.86)+R(-1.11,1.11)
            x+=sin(pi*f)*(sweep+2.22*sin(f*3+phase)+w*.68)
            d+=sin(pi*f)*(4*cos(f*4.3+phase)+3.*deep)
            r=sqrt((x/(68.+offset))**2+((d+2.)/(75.75+offset))**2)
            alpha=acos(clamp(r))
            zh=4.+(72.46+.66*offset)*sin(alpha)
            z=blend(zh,3.27+(73.68+.63*offset)*cos(v),step(.48,.84,f)*.833)
            z+=2.23*sin(f*4.52+phase)*sin(v+.13)+R(-.66,.66)
            return V((x,d,z))
        pts=[]
        for j in range(7):
            f=j/6
            p=upper(f)
            if style>=1:
                p.x+=sin(f*7.31+2.053*phase)*step(.02,.806,f)*3.11
                p.y+=cos(f*5.47+phase)*step(.1,.816,f)*2.73
            if j==6:p.z=3.65
            pts.append(p)
        top=pts[-1]
        worldTop=local_world(top)
        drift=R(-4.,4.)
        xend=1.1+(.91 if style<2 else .956)*(67.71+offset*.71)*sin(a)
        yend=-10.11+(46.14+offset*.653)*cos(a)-19.7*front
        zEnd=hem+12.55+11.71*front+6.49*step(86,65,al)
        # The last third turns in loose, individual curls. Each layer is staggered.
        for j in range(1,9):
            f=j/8
            t=phase+f*(5.86+.57*style)+(2.334+bend)*f**3
            v=f*(.33+.67*f)
            lift=sin(pi*f)
            x=blend(worldTop.x,xend,step(0,.953,f))
            y=blend(worldTop.y,yend,v)
            z=blend(worldTop.z,zEnd,f)
            swing=(1.-cos(2.3*f))*drift*.48+w*(.56+.84*f)*sin(t)*step(0,.41,f)
            x+=s*(4.+.83*front)*sin(pi*f)*abs(sin(a))
            x+=cos(a)*swing*2.15+(sin(a)*w*1.24*sin(t*.79)-s*4.7)*v+5.2*sin(phase+1.72)*f
            y+=cos(a)*(4.1+style*1.6)*lift-sin(a)*swing*2.12+3.17*sin(t*1.16)*f
            z+=sin(t+.2)*w*1.54*f
            if j==8:
                x+=sin(phase+1.83)*R(4.3,10.2)*drape+s*R(1.,7.)
                y+=cos(phase-.761)*R(1.44,6.77)*drape
                z+=R(3.12,10.52)*drape
            pts.append(world_local(x,y,z))
        if origin>0:pts=pts[min(9,round(origin*len(pts))):]
        return pts
    def locks_layer(i,name,n,a0,a1,offset,width,depth,ztop,zlow,num,separate,style):
        startzone(i,name)
        for j in range(n):
            an=a0+(a1-a0)*(j+R(-.246,.224))/(n-1)
            a=an if an<180 else an-360
            phase=(R(-pi,pi) if style==0 else cos(an*.163)*1.37+(.37 if style==2 else .04)+sin(an*.052)*1.95+R(-.83,.83))
            u=j/(n-1)
            e=R(-.82,1.31)
            path=mantle(a,offset+e,phase,R(.91,1.87),R(zlow,ztop)+4.6*cos(u*23.6),R(-2.77,3.41),1.,0.,style)
            tuft(path,R(*width),R(*depth),None,R(-.828,.883),num,separate,.683 if style!=2 else .816,None,R(.69,1.14))
        groom.finish()
    locks_layer(1,'枕部内层    /    Foundation',37,74,286,-3.73,(7.88,10.29),(5.53,8.92),290,263,12,1,0)
    locks_layer(2,'长卷内衬    /    Under locks',41,71,289,1.33,(7.42,10.17),(5.86,8.17),281.7,244,23,1,0)
    locks_layer(3,'后发波纹    /    Waves',43,74,286,6.18,(6.08,9.36),(3.82,6.94),289,251,35,2,1)
    locks_layer(4,'枕骨分绺    /    Back veil',37,72,288,10.33,(3.73,7.82),(2.58,5.71),305,256.4,36,2,2)
    # A nest of downward curls grows independently from under the larger plates.
    startzone(5,'短长交接    /    Nape')
    for i in range(49):
        theta=76+i*207/48+R(-1.7,1.6)
        a=theta if theta<180 else theta-360
        v=mantle(a,R(-11,3),R(-pi,pi),R(.94,1.91),R(246.8,277.5),R(-1.3,3.93),1.37,R(.25,.438),1)
        tuft(v,R(3.54,7.48),R(2.33,5.62),None,R(-1.14,.85),24,2,.661,None,.884)
    groom.finish()
    # A small pad of interleaved nape curls, visible from the opposite low three-quarter.
    startzone(16,'颈后内衬    /    Nape cross')
    for j in range(14):
        s=1 if j%2 else -1
        x=(j//2)*3.85+10.
        path=[(s*(x+.93*math.sin(j+z*.23)),y+.164*(x-23),z) for y,z in [(-29.,1.),(-49.,-2.),(-54.,-12.),(-52.,-22.),(-48.87,-29.),(-43.9,-34.5),(-40.16,-42.16),(-46.71,-48.42)]]
        tuft(path,R(4.06,5.69),R(2.22,3.87),-Y,R(-.94,.21),9,0,.316,None,.84)
    groom.finish()

    # PARTING
    # Slightly off-centre part. The guide on each bank sweeps sideways before following gravity.
    def crest_lock(s,d,j,level):
        t=step(24,-58,d)
        rand=R(-1.,1.)
        xpart=-2.81+.093*d+1.44*sin(d*.071)
        h=sqrt(max(.01,1.-((d+2.)/78.)**2))
        root=V((xpart+R(-.81,1.4),d,4.4+59.4*h))
        ax=R(72.,82.)*s
        r=R(0,1.)
        alpha=radians(s*(76+76*t**1.194+rand*5.15))
        endx=sin(alpha)*(70.47+level*4.46)
        endd=-6.+cos(alpha)*(79.2+level*3.37)
        crown=R(74.7,77.3)+level*1.83+(1 if s<0 else 0)
        signbend=R(-1.,1.)
        wave=cos(d*.16+.75*s)
        pts=[root]
        for i in range(1,8):
            f=i/7
            a=sin(f*pi*.5);b=cos(f*pi*.5)
            x=xpart*b+endx*a+(wave*3.7+signbend*1.61+5.*s*t)*sin(f*3.142)
            y=d*b**1.83+endd*a**1.61+4.41*sin(f*pi)*(cos(d*.219)*.59+signbend)
            # arc through the crest, flattening at the headband pressure line
            v=acos(clamp(hypot((x-1)/(74.8+level*5.56),(y+2)/(85.96+level*4.02))))
            z=4.5+crown*blend(sin(v),b,step(.51,.99,f))
            z+=sin(f*8.6+.42*s+rand+.09*d)*1.67+level*cos(f*5.1+.53*d)
            if i==1:
                x=blend(root.x,x,.39);y=blend(root.y,y,.5)
                z-=4.1
            if i==2:
                x=blend(root.x,x,.749);y=blend(root.y,y,.86)
            pts.append(V((x,y,z)))
        # No repeated straight waterfall. Offset each stripe with a shared long wave.
        zlow=R(-64.,-18.)-R(2.,29.)*level
        phase=d*.109+.7*s+R(-.47,.5)
        for i in range(1,5):
            f=i/4
            x=endx+s*(4.31*sin(f*4.9+phase)-2.44*f+sin(phase)*f*7.68)
            y=endd+7.21*sin(f*5.325+phase+.27)*f+8.1*f*f
            pts.append(V((x,y,blend(4.,zlow,f))))
        return pts
    for stage in (0,1):
        startzone(8+stage,'头顶分缝    /    Crown' if stage==0 else '分缝表层    /    Crown veil')
        for s in (-1,1):
            count=26 if stage==0 else 18
            for j in range(count):
                d=27.-(j+R(-.218,.247))/(count-1)*86.
                v=crest_lock(s,d,j,stage)
                tuft(v,R(6.42,8.48) if stage==0 else R(3.93,6.36),R(2.47,3.64),None,R(-.71,.62),22+6*stage,2 if j%2 else 1,.473+stage*.133,None,.973)
        groom.finish()
    startzone(10,'发根分缝    /    Root crescent')
    for s in (-1,1):
        for j in range(22):
            d=26-j*4.1+R(-1.61,1.82)
            x=-2.81+.093*d+1.44*sin(d*.071)
            h=(1-((d+2.)/81)**2)**.5
            a=V((x-s*6.3,d+R(-3.21,3.66),4.3+62.89*h))
            pts=[a,V((x-s*1.717,d+1.25,4.+71.1*h)),V((x+s*2.01,d-.26,4.+76.89*h)),V((x+s*9.13,d-.84,4.+78.52*h)),V((x+s*17.07,d+R(-5.,3.),4.+76.73*h)),V((x+s*32.,d+R(-6.,4.),4.+68.32*h))]
            drift=s*5.81*sin(d*.168)+R(-2.,3.74)-4.28
            for k in range(1,6):
                t=k/5
                pts[k].x+=R(-1.88,1.67)+.71*s*cos(d*.177+k*.324)
                pts[k].y+=drift*t+R(-1.13,1.47)
                pts[k].z+=(2.04*sin(d*.207+k*.36+s*.83)+R(-1.31,1.48))*sin(t*pi)
            tuft(pts,R(2.39,5.11),R(2.24,3.58),Z if d>0 else norm((0,d,58)),R(-.43,.5),16,1,.43,None,1.08)
    groom.finish()
    # Overlaps run diagonally through the back silhouette, in head space.
    startzone(11,'发旋下层    /    Flow')
    for j in range(22):
        s=(-1,1)[j%2]
        x=R(5.62,19.45)*s
        tip=R(23,47)*s
        z=R(-95,-39)
        k=R(-6.,6.)
        path=[(1.,-44,41),(x*.58,-60,58.3),(x*1.51,-72,49.+k*.44),(tip,-74.+k,28),(x+tip*.43,-85.,9.7),(x*1.66,-86.,-8.),(tip,-81.+k,-31),(tip*.86+k,-68,z*.71-9),(x*1.72,-53,z)]
        tuft(path,R(4.,7.34),R(2.,3.71),-Y,R(-.59,.79),24,2,.813,None,.914)
    groom.finish()
    # A foundation of shorter crossing locks sweeps beneath the part. The roots on each
    # side sit one step back so the valley reads as a part rather than a scalp opening.
    startzone(14,'分缝内层    /    Crown crossing')
    for j in range(19):
        t=j/18
        x0=blend(-29.8,25.71,t)+R(-.714,.714)
        phase=R(-.816,.672)+t*8.74
        def crestline(x,y):
            w=(x/61.63)**2+((y-3.34)/70.26)**2
            return 4.67+(67.38+R(-.196,.246))*sqrt(max(.095,1-w))
        path=[]
        for i in range(15):
            y=blend(54.,-58.,i/14)
            x=x0+1.6*sin(.112*y+phase)+1.84*sin(.054*y-.42)
            z=crestline(x,y)
            if i in (0,14):z-=7.33
            path.append((x,y,z))
        tuft(path,R(4.17,5.86),R(1.41,2.13),Z,R(-.19,.18),8,1,.212,None,.719)
    groom.finish()
    # Short gathered underfringe at the leading edge of the cushion.
    startzone(15,'刘海衔接    /    Root sweep')
    for j in range(14):
        t=j/13.;x=-22.+t*49.5
        path=[]
        for i in range(9):
            y=20.+i*4.88
            q=x+1.52*sin(2*t+.121*y-.617)+.077*x*sin(i*.67)
            z=4.71+67.44*sqrt(max(.035,1.-(q/62.51)**2-((y-3.46)/69.24)**2))
            if i==0:z-=6.
            if i==8:z-=5.
            path.append(V((q,y,z)))
        tuft(path,R(4.24,5.91),2.29,norm((0,.69,1)),R(-.41,.17),7,0,.418,None,.896)
    groom.finish()

    # FALL
    # The outer outline is planted behind the earcups. Arc ends are observed from front and profile.
    def sidesweep(n,label,pts):
        startzone(n,label)
        for j,(width,th,p) in enumerate(pts):
            front(width,th,p,R(-1.27,.916),int(29+3.63*width),3 if width>4.41 else 2,.891,None,R(.857,1.22))
        groom.finish()
    sidesweep(53,'左侧蓬松    /    Left wave',[
    (8.34,4.31,[(131,544,-7),(112,547,-21),(92,560,-27),(73,577,-36),(57,604,-44),(51,626,-43),(56,657,-42),(54,674,-42),(48,686,-39),(58,694,-34)]),
    (9.82,4.37,[(111,559,-26),(89,568,-38),(69,586,-47),(61,605,-49),(59,627,-44),(52,648,-42),(56,668,-41),(65,675,-38),(66,694,-27),(59,702,-21)]),
    (9.2,5.81,[(125,546,-25),(97,560,-42),(78,582,-54),(70,621,-47),(66,652,-40),(66,670,-32),(77,684,-22),(71,692,-13),(62,689,-11)]),
    (7.22,4.28,[(112,555,-8),(95,559,-27),(75,576,-41),(64,602,-42),(52,618,-44),(44,630,-45),(43,655,-39),(49,669,-36),(46,677,-33)]),
    (5.64,3.69,[(105,562,-34),(74,581,-42),(59,605,-46),(45,623,-41),(43,641,-40),(52.6,654,-39),(54,679,-32),(62,686,-21),(51,691,-19)]),
    (4.19,2.97,[(76,587,-25),(57,604,-41),(47,626,-41),(42,639,-43),(43,653,-38),(50,663,-42),(49,672,-32),(38.3,679.42,-34)]),
    (6.38,3.32,[(96,568,-28),(82,597,-43),(71,631,-39),(62,654,-27),(58,673,-24),(66,685,-21),(65,694,-17),(70,702,-13),(81,703,-12)]),
    (5.27,3.27,[(87,584,-23),(83,625,-31),(78,645,-31),(69,665,-21),(73,681,-14),(84,687,-12),(86,697,-7),(79,706,-4)]),
    (7.37,4.58,[(98,578,-24),(80,614,-27),(75,643,-24),(86,660,-16),(85,671,-6),(75,685,-4),(82,695,-3),(80,702,2),(73,707,2)]),
    (4.36,2.11,[(72,608,-23),(71,632,-25),(59,646,-23),(64,661,-16),(58,675,-14),(58,686,-8),(65,697,-6),(76,696,-7)]),
    (3.26,1.72,[(86,604,-19),(81,633,-17),(88,647,-9),(81,671,3),(75,688,12),(90,695,11),(89,706,16),(83,712,16)]),
    (4.02,2.19,[(78,586,-36),(60,601,-41),(53,616,-44),(43,627,-44),(35,630,-46),(28,627,-44)]),
    (3.41,1.89,[(88,571,-21),(65,590,-35),(57,607,-41),(44,630,-45),(37,649,-39),(39,662,-36)])
    ])

    sidesweep(54,'右侧外翻    /    Right wave',[
     (8.9,4.42,[(165,545,-11),(181,553,-31),(204,580,-41),(216,606,-45),(222,640,-44),(218,661,-42),(212,683,-36),(215,699,-28),(208,706,-23),(197,708,-19)]),
     (9.46,4.98,[(169,554,-27),(195,575,-46),(218,606,-44),(222,635,-39),(220,664,-35),(210,680,-31),(215,694,-22),(209,707,-18),(211,712,-12)]),
     (8.42,4.35,[(174,551,-14),(195,566,-26),(207,590,-38),(222,611,-45),(226,628,-44),(223,652,-46),(231,665,-45),(227,679,-40),(219,686,-32)]),
     (8.56,5.23,[(167,570,-46),(189,582,-54),(205,612,-52),(211,632,-50),(213,656,-39),(202,673,-28),(204,694,-20),(191,709,-14),(181,719,-12)]),
     (5.42,2.72,[(181,562,-16),(202,578,-24),(216,593,-38),(224,619,-46),(234,635,-43),(235,654,-44),(227,667,-42),(225,679,-43),(233,683,-40)]),
     (5.77,2.66,[(207,598,-28),(218,625,-46),(226,643,-44),(232,655,-45),(229,671,-43),(218,689,-31),(221,698,-24),(229,697,-20)]),
     (5.32,3.82,[(198,595,-31),(212,624,-38),(221,649,-40),(214,668,-35),(209,677,-26),(212,690,-18),(204,703,-11),(188,699,-2)]),
     (5.82,2.99,[(188,586,-28),(202,615,-41),(205,646,-37),(198,669,-26),(200,681,-20),(208,697,-14),(202,711,-11),(203,719,-7),(211,726,-8)]),
     (6.9,3.48,[(193,606,-33),(195,629,-36),(192,654,-29),(185,668,-15),(190,684,-4),(201,698,.2),(199,710,1.),(190,720,3.8)]),
     (4.41,2.04,[(204,586,-37),(222,616,-39),(229,647,-41),(225,676,-36),(213,685,-31),(220,704,-24),(217,712,-23),(210,714,-19)]),
     (4.61,1.83,[(194,617,-21),(192,647,-20),(188,665,-8),(179,682,.4),(188,701,3.47),(185,718,12.26),(176,721,12.11)]),
     (5.18,2.11,[(205,603,-22),(215,651,-33),(211,669,-21),(210,681,-11),(209,695,-6),(220,704,-3),(223,710,-1)])
    ])
    # Extra waves cross the light on the outer shell, making the silhouette legible from the rear too.
    startzone(55,'长卷与背光    /    S curls')
    for j in range(25):
        u=j/24;s=1 if u<.5 else -1;f=abs(u-.5)*2.
        phase=cos(u*10.)*1.84+R(-.46,.42)
        x0=(u-.5)*157.+500
        z0=R(550,580)+12*f
        end=R(692.,721.)-3.15*f
        wave=[]
        for i in range(11):
            t=i/10
            x=501.+(x0-501.)*(.496+.571*sin(2.54*t))+(8.+3*t)*sin(8.71*t+phase)+R(-1.2,1.2)
            y=blend(z0,end,t)
            d=11.+(49.52+R(-3.86,3.8))*sin(t*2.33+.59)+(24.-11.44*f)*sin(t*pi)**.73+8.-28.*f*f
            if i==0:d=27.
            if i==10:
                x+=R(-7.,5.)
                d-=R(3.5,18.23)
            wave.append((x,y,d))
        rear(R(4.37,7.63),R(2.28,4.33),wave,R(-.821,.92),36,2,.71,None,1.01)
    groom.finish()

    # BANGS
    # Guide coordinates come from the front view in input.png, with independent design depth.
    # The spaces in between the smaller locks deliberately reveal skin above the brows.
    startzone(40,'刘海底层    /    Roots')
    for j in range(25):
        t=j/24
        x=99.3+t*99.6
        off=(x-151.)/50.
        y=580.75+21.6*abs(off)**1.37+4.71*off+R(-3.6,3.6)
        d=61.44-22.51*off**2+R(-1.95,1.96)
        c=151.2+off*34.2
        pts=[(c,560,21.4),(c+3.1,553+11.45*off*off,35.61),(c+off*8.3,556.12+off*off*17.,45.57-6.11*off*off),(x+5.7*(1.-t),569.2+17.*off*off+4.45*off,54.-15.31*off*off),(x,y,d)]
        front(R(6.,9.94),R(2.58,4.95),pts,R(-.37,.45),15,1,.264,None,.799)
    groom.finish()
    # Swept temple roots, descending alongside each eyebrow.
    def bangbank(section,name,items,basecount=35,frizz=.41):
        startzone(section,name)
        for j,(w,h,points) in enumerate(items):
            def graze(x,y,d):
                if section==41:
                    y-=(1.78-.88*sin(x*.214))*step(592,621,y)
                    d-=.91*step(600,619,y)
                    return (x,y,d)
                if section==42:
                    f=step(586,613,y)*step(673,642,y)
                    x-=3.51*f+4.25*step(623,648,y)
                    d-=step(586,616,y)*step(32,54,d)*(11.3+16.81*step(611,646,y))
                    if y>649:
                        x-=5.13*step(649,670,y)
                        d-=2.11*step(630,662,y)
                if section==43:
                    f=step(586,624,y)*step(675,642,y)
                    x+=3.7*f
                    d-=step(585,625,y)*step(29,57,d)*(6.63+15.73*step(626,660,y))
                return (x,y,d)
            front(w*(.73 if section==41 else .749),h*.82,[graze(*p) for p in points],tw=R(-.397,.49),c=int(basecount+w*2.17),k=3 if w>6 else 2,air=frizz*1.47,taper=R(.949,1.257))
        groom.finish()
    bangbank(41,'额前碎发    /    Fringe',[
     (6.42,2.93,[(141,551,24),(137,552,39),(128,566,48),(121,586,57.1),(108,603,52.2),(101,612,46.66)]),
     (5.53,2.98,[(145,548,29),(142,552,41),(136,565,51.45),(127,586,60.77),(113,602,55.8),(102,609,47.)]),
     (5.2,2.36,[(153,551,25),(149,554,44),(143,567,56.15),(136,583,64.1),(123,598,63.1),(110,605,55.24)]),
     (3.76,2.03,[(155,550,22),(157,554,43),(150,571,59.53),(142,587,66.94),(133,603,67.34),(122,610.7,62.85)]),
     (6.32,2.12,[(150,551,19),(151,553,42),(152,564,53.6),(151,580,65.91),(143,596,70.76),(135,605,69.86),(127.5,609.7,67.72)]),
     (3.8,1.856,[(157,548,29),(155,557,47),(155,578,65.78),(153,593,69.74),(146,605.2,70.58),(139.2,615.1,70.33)]),
     (1.84,1.04,[(158,551,28),(157,563,52),(158,580,66.59),(155.3,598.3,70.33),(149.3,609.9,71.1),(142,614.77,70.7)]),
     (6.51,3.26,[(160,548,27),(162,554,43.55),(166,571,60.62),(166,590,69.91),(161,604,72.16),(154,615,71.47),(148,618.1,68.2)]),
     (4.74,2.38,[(161,546,20),(166,554,45),(171,571,59.71),(172,587,67.31),(167.7,606,70.5),(162.6,615,72.19),(157.1,622.5,70.21)]),
     (2.36,1.34,[(157,549,28),(169,565,55),(175,585,64.58),(174.4,600,67.33),(168.9,612,67.74),(161.2,619.8,69.04)]),
     (5.13,2.59,[(160,547,28),(165,552,40.6),(174,566,54.2),(181,585,60.75),(179.8,603.3,65.),(173.4,615.2,66.94),(171.8,617.73,67.18)]),
     (3.81,2.11,[(163,547,25),(177,562,49),(184,577,57.23),(185,596,61.06),(182,611.71,62.23),(177.61,619.37,62.21)]),
     (4.71,2.41,[(162,546,27),(176,557,45),(187,574,55.8),(190,592,57.49),(189,607.91,60.7),(184,625.07,60.24)]),
     (3.41,1.86,[(163,547,27),(180,557,44),(191,578,52.3),(194.8,597,54.1),(192.85,618.34,55.36),(187.8,627.3,55.4)])
    ],44,.37)
    bangbank(42,'左鬓    /    Curtain',[
     (11.37,5.68,[(150,555,18),(135,549,36),(115,558,39),(101.1,573,38.45),(93.52,593.3,34.5),(91.5,620.1,29.66),(92.5,641.3,31.47),(86.4,671.56,27.32)]),
     (10.5,4.73,[(155.51,551,23),(137,549,41),(121,561,48),(104,580,42.32),(98.6,599.3,45.42),(99.72,621.47,47.12),(98.1,638.9,48.34),(95.7,649.21,45.3)]),
     (10.19,3.54,[(147,549,18),(134,553,40),(120,568,52.89),(111,587,52.34),(101.8,603,48.52),(97.63,621,48.),(96.42,642,50.27),(100.21,656,50.31),(108.78,668.39,46.6)]),
     (5.38,3.53,[(131,550,26),(117,560,41.3),(106,579,46.74),(98.8,598,43.81),(97,632,45.2),(87,659,43.67),(85.2,676,38.87),(71.15,690.51,21.16)]),
     (7.21,3.08,[(151,550,25),(131,558,47),(114,577.52,54.1),(108.2,594.6,53.2),(100.16,606.5,49.94),(96.8,614.22,48.23),(95.23,633.49,48.54)]),
     (4.07,1.85,[(146,549,29),(131.21,558,47),(121.18,572.17,54.63),(113.66,587.1,56.89),(105.22,600.99,53.82),(98.21,618.27,53.69)]),
     (2.13,1.04,[(150,550,23),(134,556,39),(118,573,53.02),(107.69,597,55.55),(101,613,53.9),(103.65,628.72,51.63)]),
     (5.11,2.31,[(138,549,22),(120,557,39.48),(103,569,40.47),(94,586,39.21),(94.93,610.15,38.39),(94.5,626.66,39.12),(87.63,643.7,37.47)])
    ],36,.54)
    bangbank(43,'右鬓    /    Temple',[
     (8.23,4.12,[(167,553,19),(180,553,34),(195,570,36.79),(202.3,588.2,34.52),(204,611,32.48),(200.6,632,29.97),(193.19,655.63,29.55),(189.2,671.74,26.)]),
     (9.76,5.22,[(162,551,19),(177,554.44,36.74),(191,566.1,44.5),(201,587.6,43.4),(203,608,40.56),(197,632,42.12),(190,648.56,38.7),(180.45,663.1,41.21)]),
     (9.18,4.17,[(163,549,24),(182,558,40.2),(193.31,578,49.67),(198.1,602.1,49.5),(195.7,625.1,47.74),(191.6,642.2,46.43),(181.2,661.56,46.31),(172.46,670.36,40.93)]),
     (5.9,3.44,[(173,556,31),(188,568,45.89),(194.17,593,53.7),(196.61,615.7,52.28),(194.44,637.55,47.51),(185.1,659.5,43.78),(186.3,675.16,25.4)]),
     (6.23,3.19,[(161,551,24),(182,561,48.7),(193.75,586.3,56.24),(194.67,603.86,56.35),(191.1,622.18,53.34),(191.72,634.46,54.39),(190.62,650.12,49.)]),
     (3.04,1.436,[(164.7,550.3,31.64),(180.3,562.72,52.71),(191.4,580.77,55.4),(192.22,605.45,61.91),(190.76,624.92,58.5),(185.61,635.88,57.15)]),
     (3.84,2.13,[(165.6,550,23.),(190.1,564,38.7),(201.1,588,40.2),(204,609.2,31.45),(199.71,625.56,38.63),(195.67,647.32,34.23),(190.18,664.2,29.25),(194.12,681.69,26.07)])
    ],39,.433)
    # Under the swept bangs, the hairline follows the forehead across the part.
    startzone(45,'额角内层    /    Hairline')
    for s in (-1,1):
        for j in range(6):
            path=[]
            for i in range(11):
                u=i/10
                x=s*blend(-13.57,44.14,u)
                y=38.+j*2.61+.95*sin(u*5.97+j*.6)-8.*u**4
                z=55.19-16.86*u**2-(y-43.4)*.73-4.23*step(.21,.0,u)-4.51*step(.71,1.,u)
                path.append((x,y,z))
            tuft(path,R(2.79,3.91),R(1.64,2.54),norm((.198*s,1.,.669)),.174,7,0,.159,None,.756)
    groom.finish()

    # TEMPLES
    # The side part expands to cover the scalp under the band and narrows between ear and cheek.
    for s in (-1,1):
        startzone(32+s,'左侧分缝    /    Temple cushion' if s<0 else '右侧分缝    /    Temple cushion')
        for j in range(30):
            f=j/29
            e=R(-.91,1.11)
            d=blend(46.06,-18.34,f)+R(-1.61,1.61)
            ofs=2.62*cos(f*8.37+e)
            radius=s*(54.-16.4*step(.54,.0,f)+2.31*e)
            zfinish=-48.+R(-13.,23.)
            c=s*3.22*sin(6.26*f)
            def pt(x,y,z):return (x*s,y,z)
            fiber_root=(R(-7.,4.),d*.72+3.31,52.33+7.*f)
            path=[fiber_root,pt(10.61,d*.77,71.-8.6*(1-f)),pt(28.,d*.87,64.46-8.4*(1-f)),pt(43.81,d+1.75,50.1-6.32*(1-f)),pt(54.5+e,d+1.96,32.46),pt(58.13+e*2.03,d+.6,14.28),(s*55.4+c,d,-6.38),(s*55.1+c*.5,d-3.72,-23.),(s*51.2,d-9.21,-39.),(s*(51.+ofs),d-13.6,zfinish)]
            if j<4:
                path=path[:7]+[pt(51.,d-.91,-21.73),pt(47.18,d+.67,-40.),pt(43.,d-3.1,-51.64)]
            tuft(path,R(5.,7.61),R(2.1,4.96),X*s,R(-.69,.94),22,1,.42,None,1.01)
        groom.finish()
    # Take the eye-side temple line behind the cheek.
    for s in (-1,1):
        startzone(36+s,'鬓角    /    Sideburns')
        for j in range(9):
            a=j/8
            d=36.-6.2*a
            zlow=-49.4-R(-1.33,10.5)
            path=[(x*s,y,z) for x,y,z in [(18.,24,55.25),(39.,32.,48.22),(49.,d,28.73),(54.11,d+1.44,13.55),(54.,d,-3.),(50.13,d-1.61,-18.34),(48.25,d-2.1,-34.26),(47.81+R(-3,3),d-7.4,zlow+4.9),(43.6+R(-3,7),d-12.31,zlow)]]
            tuft(path,R(2.63,5.17),R(1.07,2.45),norm((s,1,0)),R(-.62,.78),18,1,.644,None,1.36)
        groom.finish()
    # Narrow, overlapping ribbons tucked under the yoke. These guides bridge the opening
    # between the temple, the band and the rear edge of each cushion in side views.
    for i,s in enumerate((-1,1)):
        startzone(61+i,'铰链下的头发    /    Hinge tuck')
        for j in range(15):
            u=j/14.
            d=24.46-u*52.65+R(-.887,.885)
            wave=3.46*sin(1.42+u*7.54)+R(-1.041,1.079)
            pts=[(x*s,y,z) for x,y,z in [
                (34.,d-1.24,41.5),(44.2,d+3.79,42.61),(55.3,d+4.48,34.11+wave),
                (60.1,d+4.53,24.81+wave),(62.2,d+3.84,15.33+wave*.53),
                (61.35,d,6.8),(60.32,d-3.8,-1.23),(59.24,d-5.55,-8.73),
                (58.26,d-6.29,-16.58),(56.43,d-8.16,-23.17),(53.,d-10.3,-30.),
                (51.24,d-12.-wave,-38.83+wave)]]
            tuft(pts,R(4.54,6.64),R(1.71,2.64),X*s,R(-.41,.53),14,1,.334,None,.937)
        groom.finish()
    startzone(63,'耳罩下缘    /    Under the hinge')
    for s in (-1,1):
        for j in range(6):
            d=-9.83+j*4.55
            v=[(x*s,y+d,z) for x,y,z in [(49.,6.1,20.5),(57.0,4.6,16.2),(59.56,1.61,11.79),(60.3,-.97,7.71),(59.5,-4.4,1.),(57.05,-7.73,-3.4),(49.7,-9.7,-8.4)]]
            tuft(v,R(3.63,4.7),1.568,X*s,.178,7,1,.219,None,.92)
        # Locks fold underneath the pad rather than ending abruptly at its outline.
        for j in range(4):
            t=j/3
            v=[(x*s,y,z+4.1*t) for x,y,z in [(51.8,-15.,15.),(56.69,-12.74,11.43),(58.71,-7.52,8.57),(58.62,-2.95,6.68),(58.68,4.21,4.84),(57.68,10.34,1.67),(55.07,18.54,-2.16),(52.46,22.17,-4.56)]]
            tuft(v,R(2.11,3.48),1.91,X*s,-.165,6,0,.211,None,.92)
    groom.finish()

    # SPIRALS
    # Two characteristic loose antenna locks. One is rooted behind the arch, one just ahead.
    startzone(80,'向左    /    Antenna A')
    for j,(w,h,p) in enumerate([
     (1.97,1.34,[(162.8,550,9.53),(161.9,537,11.25),(159.8,526,13.32),(153.8,516.7,14.4),(144.46,510.77,13.21),(133.18,509.48,10.94),(120.6,514.32,6.28),(106.15,525.4,.32),(97.5,534.,-6)]),
     (1.18,.819,[(162,544,11),(161,532,13),(155,518,10),(145,510.32,6.8),(131.3,508.25,4.26),(116.77,512.61,2.1),(99.71,521.16,1.7),(89.62,529.3,-1.57)]),
     (.779,.55,[(162.37,543.14,12.),(162.4,529,14.13),(156,517,16),(145,509,14),(135,507.5,11.61),(122.3,507.9,8.62),(108.6,512.65,3.4)]),
     (.767,.529,[(163.5,544.5,12),(161.35,529.92,8),(152.64,517.68,5.),(141.48,512.3,.9),(129.8,511.7,-.1),(115.66,516.69,-4.09),(102.45,529.25,-6.)])]):
        p=[(x,y,d-((161-x)*.642+1.92)*step(160.,143.,x)) for x,y,d in p]
        front(w,h,p,R(-.28,.43),29 if j==0 else 19,1,.52,None,.923)
    groom.finish()
    startzone(81,'向右    /    Antenna B')
    for j,(w,h,p) in enumerate([
     (1.49,1.036,[(165.62,552,39),(167.9,543.44,41.7),(173.07,533.88,45.19),(182.38,522.91,46.6),(194.72,516.42,45.47),(204.81,514.9,42.17),(213.55,517.38,36.29),(221.1,524.89,26.8)]),
     (1.11,.79,[(166.32,551,40.5),(169.78,539.3,42.9),(177.61,526.34,43.73),(188.4,518.1,41.),(199,516.8,37.4),(209,518.6,33.96),(216.25,527.42,28.5),(220.14,539.54,21.)]),
     (.813,.591,[(166.9,552,38),(169.2,539,41),(179,525,44),(192.34,514.9,45),(204.87,511.69,41.6),(215.99,513.37,34.42),(221.58,520.97,26.21)]),
     (.68,.45,[(167.16,556,42.),(170.77,538.5,44.),(180,527,46.57),(191.25,519.9,42.7),(205.37,518.,36.76),(217.48,525.44,33.3),(223.,534.88,28.36)])]):
        depths=[[38.,41.,46.,54.8,66.83,77.76,86.88,97.46],[39.,44.,52.,63.,74.,83.,90.,94.71],[38.,43.,51.,66.,79.,93.,103.],[41.,45.,54.,66.,81.,92.,96.]]
        p=[(x,y,dp) for (x,y,d),dp in zip(p,depths[j],strict=True)]
        front(w,h,p,R(-.28,.43),26 if j==0 else 16,1,.495,None,1.09)
    groom.finish()
    startzone(82,'碎碎念    /    Flyaways')
    for i,(w,pts) in enumerate([
     (1.34,[(160,554,14),(164,542,15),(174,538,16.72),(184,538.1,16.2),(195,542,14.7),(207,551,12.2)]),
     (.776,[(162.4,549,13.5),(155,535,15.3),(145.4,530.34,17.7),(136.5,529,18),(126,533,15)]),
     (.611,[(169,549,11.33),(180,539.77,9),(190,536.35,7.4),(199,537.44,5.72),(209.11,543.37,.01),(218.33,556.45,-6.2)]),
     (.624,[(159,542,15.),(151,537.66,13.),(138,539.4,9.9),(121.6,539,7.5),(112.17,542.03,5.5)]),
     (.529,[(128.,550.76,16.),(116.1,541.,15.74),(108.15,540.75,11.),(97.74,543.75,4.78),(87.98,551.61,-6.2)]),
     (.622,[(158,546,16),(151,538,15),(142,536,10),(133.1,537.,6.23),(128.16,539.98,4.51)])]):
        front(w,w*.71,pts,.17,13,0,.647,'241819',1.21)
    groom.finish()

    # WISPS
    # Flyaway groups: distinct strokes crossing light. The head turns without the tips
    # losing their root because every guide lives in the same space as the underlayers.
    def feathergroup(nm,label,plans,project=ff,facing=gy,seeds=2):
        startzone(nm,label)
        for j,(w,guide) in enumerate(plans):
            pigment=rng.choice(['221818','241719','191014','201719','24171b','241818','342220'])
            paintlock(w*.745,w*R(.464,.795),guide,tw=R(-.872,.63),c=round(7+w*6.5),k=1 if w>1.32 else 0,air=R(.72,1.178),tone=pigment,taper=R(.723,1.16),proj=project,up=facing)
            for l in range(seeds):
                start=R(-1.31,1.854);off=R(-2.64,2.993);d=R(-3.5,4.1);time=R(-.484,.611)
                spread=R(1.,2.11);phase=R(-1.33,1.34)
                path=[]
                for i,(x,y,dp) in enumerate(guide):
                    t=i/(len(guide)-1)
                    arc=sin(.41+t*2.3)
                    a=cos(phase+4.94*t)*spread
                    dx=(1.-t)*start+t*off+a*arc
                    dy=.52*off-.614*a+1.23*sin(time+t*4.199)*spread
                    dz=d*arc*1.141+cos(.91+t*6.461)*spread
                    path.append((x+dx,y+dy,dp+dz))
                paintlock(min(.423,w*R(.152,.284)),.194,path,tw=R(-.56,.531),c=3,k=0,air=1.125,tone=pigment,taper=.988,proj=project,up=facing)
        groom.finish()
    # Screen-left cloud and the two strands that kick out behind the nearer cushion.
    feathergroup(71,'风吹发尾    /    Left breeze',[
    (1.54,[(123,545,-4),(106,545,-13),(86,550,-18),(72,557,-25),(63,571,-26),(59,581,-24),(58,590,-23),(51,601,-21),(43,604,-19)]),
    (.734,[(114,548,-16),(91,546,-23),(75,549,-27),(64,557,-31),(58,569,-34),(60,582,-37),(55,591,-33),(46,599,-31)]),
    (1.871,[(91,557,-20),(78,570,-26),(70,583,-29),(56,594,-31),(48,606,-31),(42,622,-29),(34,630,-29),(26,629,-31)]),
    (.96,[(85,573,-27),(70,585,-25),(54,592,-24),(43,605,-28),(42,622,-31),(48,641,-39),(47,653,-44),(40,665,-46)]),
    (1.27,[(81,579,-20),(66,599,-19),(55,617,-21),(46,627,-24),(41,639,-25),(42,651,-24),(49,662,-18),(56,672,-17),(56,684,-14),(47,694,-20),(37,693,-25)]),
    (1.06,[(77,597,-20),(54,614,-26),(47,632,-28),(46,649,-26),(50,664,-21),(54,675,-21),(50,686,-17),(43,689,-21),(35,686,-22)]),
    (.931,[(68,608,-27),(53,617,-32),(39,631,-32),(32,644,-35),(33,653,-32),(42,657,-29)]),
    (2.44,[(81,599,-28),(63,619,-21),(50,642,-19),(48,656,-18),(50,668,-14),(52,679,-12),(47,687,-11),(38,689,-12)]),
    (1.67,[(67,599,-25),(54,613,-21),(55,632,-22),(51,651,-19),(55,664,-13),(63,676,-11),(65,687,-8),(60,695,-9),(51,698,-12),(45,695,-12)]),
    (1.98,[(73,613,-24),(72,636,-22),(65,653,-10),(59,664,-2),(61,676,-2),(70,686,1),(74,696,4),(69,701,4),(61,700,2)]),
    (2.13,[(84,613,-25),(79,632,-13),(77,648,-1),(78,662,6),(72,675,9),(70,689,9),(76,698,4),(83,700,3),(89,699,2)]),
    (1.11,[(92,646,-3),(86,658,8),(80,668,13),(78,681,16),(82,692,19),(82,703,20),(77,710,21)]),
    (1.96,[(96,641,-2),(92,660,18),(86,674,19),(84,684,18),(83,696,19),(77,701,14),(69,701,14),(62,695,10)])])
    feathergroup(72,'风吹发尾    /    Right breeze',[
    (.913,[(168,541,4),(186,540,-5),(202,548,-11),(214,562,-13),(219,576,-15),(226,591,-20),(235,597,-20)]),
    (1.443,[(179,551,-10),(194,555,-11),(211,568,-17),(215,582,-18),(223,596,-19),(232,603,-20),(238,612,-21),(239,626,-21),(236,638,-22)]),
    (1.235,[(183,553,-11),(205,566,-16),(215,581,-16),(226,595,-17),(237,605,-19),(242,620,-19),(239,636,-22)]),
    (1.721,[(199,574,-8),(215,600,-21),(227,618,-24),(233,632,-26),(234,645,-25),(230,659,-25),(231,669,-23),(237,674,-24),(244,672,-22)]),
    (.719,[(183,554,-16),(207,578,-21),(214,597,-23),(225,608,-24),(234,622,-25),(239,641,-33),(237,657,-31),(232,667,-31)]),
    (2.332,[(204,591,-23),(219,607,-27),(225,625,-27),(231,640,-26),(229,653,-21),(225,661,-21),(224,673,-19),(229,684,-19),(235,685,-21)]),
    (2.041,[(199,607,-24),(216,623,-22),(226,642,-19),(223,659,-14),(217,668,-12),(216,681,-10),(220,696,-11),(230,700,-9),(237,697,-10)]),
    (1.621,[(191,613,-25),(216,634,-19),(225,649,-18),(223,668,-14),(216,682,-11),(214,691,-8),(221,701,-6),(227,701,-7)]),
    (1.713,[(196,624,-22),(214,648,-13),(216,665,-6),(209,680,2),(208,692,6),(218,707,7),(228,708,7)]),
    (1.927,[(193,635,-18),(206,652,-11),(210,668,.5),(207,685,4),(199,699,6),(202,712,10),(211,718,12),(218,715,10)]),
    (2.29,[(192,627,-16),(202,649,-4),(202,672,6),(197,683,9),(193,692,15),(192,704,13),(200,718,10),(211,721,7)]),
    (1.5,[(183,647,2),(187,667,11),(194,683,19),(194,694,22),(187,709,20),(180,715,17),(170,712,15)]),
    (.811,[(196,641,-8),(194,666,2),(200,683,11),(202,698,14),(196,714,10),(196,725,3),(202,728,0)])])
    # The profile has flatter waves along the back wall, with individual tips under the ear.
    # The guide coordinates below are in the profile panel. Use a signed side projection.
    def profilelocks(s):
        p=ss if s<0 else pp
        def curve(pts):
            return [(w,[(x+(4.76*cos(y*.027+x*.06) if s>0 else 0)+(.31*(264-x) if x<264 else -.234*(x-338) if x>338 else 0),y+(6.26*sin(y*.021+x*.028) if s>0 else 0),d) for x,y,d in vv]) for w,vv in pts]
        feathergroup(74+s,'颞部与肩    /    Loose length',curve([
    (1.27,[(316,541,11),(296,539,15),(268,550,22),(252,563,25),(246,580,36),(246,600,46),(238,609,54)]),
    (.962,[(322,548,3),(299,545,8),(279,550,18),(258,561,26),(244,580,33),(242,600,37),(235,612,36),(229,617,40)]),
    (1.74,[(304,551,11),(284,553,22),(262,570,36),(255,584,47),(245,597,46),(238,609,42),(238,621,36),(241,629,31)]),
    (1.233,[(298,553,12),(278,569,25),(253,584,29),(240,598,25),(233,609,26),(234,628,31),(240,638,35),(242,653,36),(236,665,31)]),
    (1.267,[(271,562,24),(257,578,25),(251,595,33),(243,610,35),(238,616,29),(231,633,28),(233,648,21),(239,657,23),(241,669,25),(236,680,26)]),
    (1.652,[(253,593,19),(241,610,23),(242,629,28),(251,646,29),(252,659,31),(248,673,35),(241,683,39),(234,683,36)]),
    (2.586,[(253,583,25),(244,606,28),(251,631,37),(244,647,38),(240,660,36),(242,671,35),(248,681,35),(244,693,34)]),
    (1.088,[(261,580,27),(246,608,32),(253,627,38),(254,647,41),(248,663,43),(256,679,49),(256,693,44),(251,699,39),(246,700,41)]),
    (1.372,[(263,607,39),(258,634,45),(266,649,53),(263,668,55),(259,681,49),(267,697,41),(265,712,37),(256,715,34)]),
    (2.118,[(272,617,49),(261,636,46),(268,660,43),(267,681,41),(272,697,35),(270,711,35),(275,718,32)]),
    (1.715,[(277,636,51),(277,661,54),(286,681,55),(284,697,48),(280,711,41),(285,723,35)]),
    (1.589,[(316,616,47),(315,641,43),(320,655,39),(326,671,32),(336,682,27),(338,691,23),(334,698,22)]),
    (1.847,[(333,611,49),(334,637,41),(329,657,38),(334,670,34),(346,682,28),(350,693,26),(346,702,23)]),
    (1.163,[(345,617,43),(340,634,43),(336,652,38),(339,664,37),(349,672,33),(352,680,28),(351,692,26)])
    ]),p,gx*s,1)
    for s in (-1,1):profilelocks(s)
    # Last fine crossings in front of the brows. Follow the curvature of the forehead.
    feathergroup(78,'风吹刘海    /    Fringe filaments',[
    (.501,[(145,551,31),(143,561,49),(133,579,59),(119,592,58),(110,602,56),(105,611,51)]),
    (.729,[(155,553,29),(146,560,49),(143,574,58),(135,589,65),(120,603,61),(108,607,56)]),
    (.654,[(154,557,32),(151,565,51),(144,578,63),(132,593,66),(129,603,66),(118,611,62),(110,612,58)]),
    (.589,[(151,557,32),(149,566,52),(146,580,65),(144,594,69),(139,604,71),(126,612,66)]),
    (.711,[(156,553,32),(154,561,48),(155,574,60),(151,588,71),(142,601,73),(137,609,72),(129,614,67)]),
    (.813,[(160,552,30),(163,562,50),(165,577,67),(164,590,72),(156,603,73),(144,613,72),(136,615,71)]),
    (.631,[(160,552,31),(163,569,55),(158,588,69),(152,605,73),(146,613,72),(136,618,71)]),
    (.961,[(161,553,28),(171,569,54),(174,587,69),(172,601,73),(166,609,74),(159,617,73),(151,619,72)]),
    (.678,[(162,550,31),(175,567,55),(179,587,66),(180,601,69),(176,613,69),(163,624,70)]),
    (.909,[(162,553,29),(171,564,51),(181,581,64),(185,601,66),(181,615,64),(173,620,65)]),
    (.526,[(166,549,26),(181,563,50),(187,580,60),(190,594,62),(188,612,63),(183,622,65)]),
    (.644,[(164,549,24),(186,565,51),(193,583,59),(193,605,61),(190,621,61),(186,631,59)]),
    (.489,[(139,557,28),(122,574,56),(107,592,55),(98,611,52),(96,630,49),(98,644,44),(104,654,40)])],ff,gy,2)
    # Break the crown's continuous outline with a handful of complete gravity-led curls.
    startzone(76,'发间微风    /    Broken outline')
    for j in range(30):
        a=(j+.21)*2./30-1.
        s=sign(a)
        d=R(-2.75,3.37);xr=s*(15.26+R(29.,53.))*abs(a)**.26
        phase=R(-1.13,1.12)
        x0=xr*.53+R(-5.97,6.44)
        spread=R(7.42,11.6)
        pts=[]
        for i in range(13):
            t=i/12.
            x=blend(x0,xr,step(.0,.56,t))+spread*sin(8.65*t+phase+a*4.47)+s*4.31*cos(t*16.52+phase)
            y=-(58.5+35.*sin(2.68*t+.324)+7.32*cos(10.4*t+phase)-21.4*abs(a)**1.9)-d+13.83*step(.812,1.,t)
            z=blend(39.6,-95.+5.41*cos(a*15.3)+R(-2.34,3.71),t)
            if i==0:y=-35.
            if i==12:x+=R(-8.,9.)
            pts.append(V((x,y,z)))
        tuft(pts,R(.839,2.68),R(.55,1.236),-Y,R(-1.2,1.21),13,1,.859,None,.727)
    groom.finish()
    # Three staggered S-locks on either side break the lateral outline behind each speaker.
    feathergroup(77,'听风    /    Along the cups',[
    (2.64,[(116,546,-21),(86,554,-26),(74,569,-32),(64,584,-32),(58,605,-34),(50,628,-34),(42,640,-37),(42,658,-39),(49,673,-40),(44,680,-43)]),
    (2.84,[(111,552,-28),(82,566,-31),(66,579,-32),(52,594,-34),(49,610,-34),(53,631,-33),(49,654,-31),(55,671,-38),(66,681,-35)]),
    (2.31,[(91,562,-27),(75,575,-34),(60,588,-36),(58,606,-36),(53,622,-35),(46,640,-36),(50,655,-38),(51,663,-37),(46,672,-36)]),
    (2.92,[(171,552,-21),(195,562,-31),(208,581,-35),(214,608,-34),(220,626,-34),(223,646,-35),(224,665,-32),(218,681,-32),(220,696,-34),(227,701,-37)]),
    (2.19,[(177,556,-26),(203,570,-33),(211,588,-36),(219,605,-37),(229,627,-36),(227,646,-34),(227,659,-34),(231,676,-35),(226,689,-33)]),
    (1.86,[(195,578,-29),(211,593,-34),(222,614,-38),(223,628,-39),(218,646,-38),(219,670,-35),(214,688,-34),(216,699,-34),(223,704,-37)])],ff,gy,1)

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
    if not piece.d.get("headset",False):
        for item in list(audio.objects):bpy.data.objects.remove(item,do_unlink=True)
