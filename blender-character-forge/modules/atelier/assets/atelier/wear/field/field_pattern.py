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
    ct=base=group('00   Pattern • field',asset)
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
    root=node('Pattern | field',piece.s.root,size=18)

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

    def patch(name,n,m,func,mat,colfun=None,par=root,lining=0,flip=False,**kw):
        pts=[];cols=[]
        for j in range(m+1):
            for i in range(n+1):
                u=i/n;v=j/m
                p=func(u,v);pts.append(p)
                if colfun:cols.append(colfun(u,v,p))
        ff=grid(n+1,m+1)
        if flip:ff=[tuple(reversed(f)) for f in ff]
        ob=mesh(name,pts,ff,mat,par,col=cols if colfun else None,calc=False,**kw)
        if lining:shell(ob,lining)
        return ob

    def local_matrix(o):
        mirror=np.diag([1.,-1.,1.])
        return mirror@np.array(o.rotation_euler.to_matrix())@mirror
    flesh=material('手指  /  Skin',piece.swatches['neck'],.57,spec=.26)
    # Garments. Puckering follows the cut of the trousers and the position of the cuff.
    def cloth(name,swatch,rough=.79,sheen=.09,k=.16,freq=1455,colors=False):
        swatch=pattern_swatch(piece,name,swatch)
        ma=material(name,swatch,rough,spec=.27,sheen=sheen,colors=colors)
        nd=ma.node_tree.nodes;lk=ma.node_tree.links
        p=nd.get('Principled BSDF')
        tc=nd.new('ShaderNodeTexCoord');tc.location=(-1080,-256)
        noi=nd.new('ShaderNodeTexNoise');noi.location=(-824,-309)
        noi.inputs['Scale'].default_value=freq;noi.inputs['Detail'].default_value=2.8;noi.inputs['Roughness'].default_value=.72
        lk.new(tc.outputs['Object'],noi.inputs[0])
        bump=nd.new('ShaderNodeBump');bump.location=(-169,-235)
        bump.inputs['Strength'].default_value=k;bump.inputs['Distance'].default_value=.000374
        # Short soft fibres and two crossing directions of twill weave. Both are in object space.
        thread=nd.new('ShaderNodeVectorMath');thread.operation='DOT_PRODUCT'
        warp=nd.new('ShaderNodeVectorMath');warp.operation='DOT_PRODUCT'
        warp.location=(-824,-531);thread.location=(-824,-702)
        for n,v in ((thread,(.394,-.578,.834)),(warp,(.936,.526,-.126))):
            n.inputs[1].default_value=(v[0]*freq*8.6,v[1]*freq*8.6,v[2]*freq*8.6)
            lk.new(tc.outputs['Object'],n.inputs[0])
        def op(t,p,a,b=None):
            n=nd.new('ShaderNodeMath');n.operation=t;n.location=p;lk.new(a,n.inputs[0])
            if isinstance(b,float):n.inputs[1].default_value=b
            elif b is not None:lk.new(b,n.inputs[1])
            return n.outputs[0]
        slant=op('SINE',(-610,-729),thread.outputs[1]);cross=op('SINE',(-610,-544),warp.outputs[1])
        fibers=op('MULTIPLY',(-426,-623),slant,cross)
        worn=op('MULTIPLY',(-225,-648),fibers,.064)
        weave=op('ADD',(-375,-417),noi.outputs['Fac'],worn)
        lk.new(weave,bump.inputs['Height']);lk.new(bump.outputs['Normal'],p.inputs['Normal'])
        if not colors:
            dye=nd.new('ShaderNodeTexNoise');dye.location=(-872,184)
            dye.inputs['Scale'].default_value=80;dye.inputs['Detail'].default_value=7
            dye.inputs['Roughness'].default_value=.78
            lk.new(tc.outputs['Object'],dye.inputs[0])
            a=nd.new('ShaderNodeValToRGB');a.location=(-390,224)
            for r,val in enumerate((.38,1.63)):
                a.color_ramp.elements[r].color=(*rgbScale(to_color(swatch),val),1)
            lk.new(dye.outputs[0],a.inputs[0]);lk.new(a.outputs[0],p.inputs['Base Color'])
        return ma
    trousers=cloth('裤装    /    Faded umber','39251f',.847,.052,.361,1570)
    trouseredge=cloth('裤装    /    Raised seam','4b3027',.83,.061,.21)
    trouserline=dye('裤装    /    Thread','775543',.78)
    trouserdark=dye('裤装    /    Fold','2d1b19',.84)
    pantside=cloth('裤装    /    Welt','38231e',.8,.065)
    olive=cloth('夹克    /    Dusty olive','4a4835',.82,.061,.47,1680)
    olive2=cloth('夹克    /    Twill','4c4b39',.81,.054,.28)
    olive3=cloth('夹克    /    Under-collar','413927',.79,.063,.25)
    oliveedge=cloth('夹克    /    Edge','5c5438',.79,.078,.18)
    ot=dye('夹克    /    Thread','827450',.75)
    oseam=dye('夹克    /    Inside seam','3a3225',.82)
    plaid=cloth('衬衫    /    Clove plaid','48282a',.83,.055,.23,2050,True)
    shirtedge=cloth('衬衫    /    Placket','45262a',.83,.05,.18)
    shirtsilk=dye('衬衫    /    Thread','ad8469',.8)
    bronze=material('铆钉    /    Dull brass','95775a',.46,.71)
    patina=material('铆钉    /    Patina','594637',.38,.56)
    agedmetal=material('五金    /    Buckle','766e62',.35,.73)
    horn=material('纽扣    /    Horn','76614c',.47,.13)
    ivory=material('纽扣    /    Nut','a99080',.45,.18)
    # Sewing is built as editable stitch runs. Small stitches can be omitted from the GLB level of detail.
    def stitches(name,points,r,mat,par,spacing=1.44,frac=.67,closed=False):
        path=[V(p) for p in points]
        if closed:path+=[path[0]]
        ll=[0.]
        for i,p in enumerate(path[1:]):ll.append(ll[-1]+(p-path[i]).length)
        l=ll[-1];count=max(1,int(l/spacing+.5))
        if l<.02:return
        vs=[];ff=[]
        for j in range(count):
            row=[]
            for f,sz in ((.0,.33),(.18,1.),(.82,1.),(1.,.33)):
                v=l*(j+(.5-frac*.5)+f*frac)/count
                import bisect
                i=min(bisect.bisect_right(ll,v)-1,len(ll)-2)
                a,b=path[i:i+2]
                p=a.lerp(b,clamp((v-ll[i])/max(.000001,ll[i+1]-ll[i])))
                u,w=basis(b-a)
                row.extend(loop(5,lambda t:p+(u*cos(t)+w*sin(t))*r*sz))
            v0=len(vs)
            ff.extend(tuple(v0+i for i in reversed(f)) for f in grid(5,4,True,False,True))
            vs.extend(row)
        o=mesh(name,vs,ff,mat,par,calc=False)
        o['类型']='缝线'
        return o
    def along(n,func):return [V(func(i/n)) for i in range(n+1)]
    def profileLoop(x,y,z,w,d,t,e=2):
        k=(abs(sin(t))**e+abs(cos(t))**e)**(-1/e)
        return V((x+w*k*sin(t),y+d*k*cos(t),z))
    def panel(name,fn,mat,par,n=17,m=12,thick=.6,rev=False,edge=0):
        o=patch(name,n,m,fn,mat,None,par,thick,rev)
        if edge:roundover(o,edge,2,39)
        return o
    def line(a,b,t):return V(a).lerp(V(b),t)
    def button(pos,normdir,r,par,ma=horn,thread=ot,style=0):
        c=V(pos);n=norm(normdir);a,b=basis(n,X if abs(n.x)<.91 else Y)
        peg('扣座    /    Button',c+n*.17*r,n,r,r*.42,ma,par,r*.13,n=28)
        cycle('圆唇    /    Raised rim',c+n*.397*r,n,r*.815,r*.106,ma,par,n=26,m=7)
        if style==1:
            peg('凹面    /    Stud',c+n*.393*r,n,r*.574,r*.106,patina,par,r*.04,n=24)
            peg('铆头    /    Brass pin',c+n*.462*r,n,r*.29,r*.115,bronze,par,r*.043,n=24)
        else:
            spots=[]
            for k in range(4):
                t=.36+.5*pi*k
                p=c+n*.397*r+r*.36*(a*cos(t)+b*sin(t))
                peg('穿线孔    /    Puncture',p,n,.155*r,r*.055,trouserdark,par,0,n=10)
                spots.append(p)
            for j in range(2):
                p,q=spots[j],spots[j+2]
                tube('扣线    /    Cross',[(p-n*.04*r),p.lerp(q,.5)+n*r*(.117+.075*j),q-n*.04*r],r*.091,thread,par,6,4)
    def pleat(t,z,ang,height,w0,ww,tilt,depth):
        d=ad(t-ang)
        h=z-height-tilt*d
        return depth*exp(- (d/w0)**2)*(g(h/ww)-.67*g((h+ww*.86)/(.72*ww)))
    def dart(t,z,ang,hgt,width,length,bend,depth):
        d=ad(t-ang-bend*(z-hgt))
        return depth*exp(-((z-hgt)/length)**2)*(g(d/width)-.71*g((d+width*.86)/(.59*width)))
    ct=pantcollection=group('04    长裤    /    BALLOON TROUSERS',asset)
    pantroot=node('裤身    /    TROUSERS',root)
    # h, position to outside, sagittal offset, width and thickness
    pantprofile=Profile([
     (21,35,-1,19,20),(24,35,.1,21.7,21.6),(31,35,1,23.8,22.8),
     (35.5,35,1,24,23.9),(41,35.4,2,30.7,29),(51,36,2.7,34.3,33),
     (65,36,2,34.2,34.1),(82,34.6,1.4,32.76,32.7),(99,32,.9,30.7,32.14),
     (119,29,.7,28.2,30.1),(134,26.7,-.45,26.6,28.79),(149,24.2,-1.65,25.3,27.84),
     (169,21,-3,25.1,27.27),(189,19,-3.8,24,25.7),(202,17.2,-3.1,22.3,22.4),(211,16,-3,20.5,19.7)])
    def folds(s,t,z):
        r=.32*sin(3*t+z*.061+.73*s)+.21*sin(t*6-.031*z+s)
        r+=.76*cos(5*t+z*.039+s*.7)*g((z-105)/58)+.48*cos(9*t-z*.054+s*.31)*g((z-105)/54)
        r+=dart(t,z,.85+s*.17,178,.169,37,.012*s-.006,-2.7)
        r+=dart(t,z,.43+s*.21,169,.148,33,.0036,-1.44)
        r+=dart(t,z,-.48-s*.12,153,.15,47,.001*s,-2.16)
        r+=dart(t,z,2.7,149,.147,48,-.005,-1.39)
        r+=dart(t,z,-1.06,93,.15,57,-.004,-1.84)
        r+=dart(t,z,.37-s*.12,78,.21,54,.009,-2.15)
        r+=dart(t,z,1.88+s*.16,68,.18,46,-.004,-2.68)
        r+=dart(t,z,2.98+s*.52,62,.36,52,.006,-2.6)
        r+=pleat(t,z,.98,134-7*s,.52,4.28,24*s,-1.8)
        r+=pleat(t,z,1.39,121+5*s,.4,4.19,-21.2*s,-2.31)
        r+=pleat(t,z,2.79,118-6*s,.92,7,-18.1*s,-1.27)
        r+=pleat(t,z,3.49,101+6*s,.86,6.5,-9.2*s,-1.6)
        r+=pleat(t,z,-.9,116-7*s,.65,5.5,-25*s,1.3)
        r+=pleat(t,z,.13,43+s,1.03,5.1,-10.1*s,3.04)
        r+=pleat(t,z,1.2,51+1.5*s,.82,6.5,15*s,3.58)
        r+=pleat(t,z,-.92,51+3*s,.76,6.72,-20*s,2.84)
        r+=pleat(t,z,-2.1,43+3*s,.85,4.35,12*s,2.6)
        r+=pleat(t,z,2.89,53-3*s,1.06,6.9,-16.3*s,3.98)
        r+=pleat(t,z,-.42,34+1.86*s,1.76,3.53,6*s,-2.12)
        r+=pleat(t,z,.26,59+s*6,.71,5,-28*s,-1.86)
        r+=pleat(t,z,-.3,39+s*2,.91,3.8,8*s,2.34)
        r+=pleat(t,z,1.84,81+s*6,.748,7.46,37.14,-2.73)
        r+=pleat(t,z,1.66,71+s*4,.757,6.86,28.3,-2.57)
        r+=pleat(t,z,2.44,49-s*2,.883,5.76,21.3,3.38)
        r+=pleat(t,z,-.51,51-s*5,.789,4.,-14.36,1.65)
        r+=dart(t,z,-.53,158,.14,28,.0046,-2.68)
        r+=dart(t,z,.88,165,.162,41,.0037,-2.59)
        # Gravity folds fall from pocket to knee. The fabric buckles above the sneakers.
        r+=dart(t,z,-.22-.12*s,158,.113,40,-.0076*s,-1.93)
        r+=dart(t,z,.17-.22*s,160,.126,30,-.0039*s,-1.71)
        r+=dart(t,z,1.31,154,.131,31,.0096*s,-1.97)
        r+=dart(t,z,.632,132,.144,31,.0132,-1.2)
        r+=dart(t,z,-.62,96,.146,48,-.0063,-1.49)
        r+=dart(t,z,.704-.28*s,73,.151,34,-.0141,-1.76)
        r+=dart(t,z,1.26+s*.137,69,.144,32,.0163,-2.2)
        r+=pleat(t,z,.89,113-6.2*s,.681,3.27,-26.61,-1.51)
        r+=pleat(t,z,.92,95+3.1*s,.776,5.21,31.,-1.85)
        r+=pleat(t,z,-.31,83-7*s,.621,3.44,22.6*s,-1.75)
        r+=pleat(t,z,-.31,61-8*s,.749,3.2,14.68*s,-2.21)
        r+=pleat(t,z,.63,54+4*s,.622,3.21,-19.4*s,2.81)
        r+=pleat(t,z,.31,42+s*2,.818,3.08,15.41,-2.47)
        r+=pleat(t,z,1.76,37+3*s,.91,3.71,15.1*s,1.53)
        r+=pleat(t,z,-2.7,68-3*s,.86,4.69,14.4*s,2.31)
        r+=.73*sin(t*6+.043*z+s*.7)*g((z-155)/30)
        r+=g((z-32)/12)*(.94*sin(12*t+s+.126*z)+.53*sin(17*t-.081*z)+.37*cos(8*t+.3*z))
        return r
    def pantpos(s,t,z,offset=0):
        cx,cy,w,d=pantprofile(z)
        mid=step(128,165,z)
        f=folds(s,t,z)*(.38+.62*step(20,37,z))
        p=profileLoop(cx,cy,z,w+f,d+.88*f,t,2.06+.27*mid)
        # Gentle flattening at the inner legs prevents balloon overlap.
        a,b=sin(t),cos(t)
        p.x=max(p.x,blend(.78-2.57*mid,-1.9,step(165,190,z))+.4*sin(z*.073)*(1-mid))
        p.x+=.35*sin(z*.043+s)*step(21,51,z)*(1-mid)
        p.y+=mid*3.3*step(3,0,p.x) * b
        p.z+=step(74,29,z)*step(21,29,z)*(3*cos(t*2+s*.67)+1.77*sin(4*t))
        p.y+=1.12*s*step(68,24,z)
        p.y+=step(20,49,z)*(.242*p.y-4.18)*step(195,148,z)
        p.y+=step(20,45,z)*step(161,116,z)*(1.24*s-.87)
        p.y-=g((z-67-s*11)/26)*5.1+g((z-46)/10)*1.73
        p.y+=4.36*g((z-129)/33)
        p.z-=step(69,32,z)*step(19,27,z)*(2.07+.93*s)*g((a+.1)*1.17)
        p.y-=step(65,20,z)*3
        p.z+=step(51,22,z)*smooth(b+.13)*7.51
        # Constrain the hip under the shirt and the overlap at the coat.
        if z>142:
            xlim=blend(40.4,34.25,step(166,207,z));ylim=blend(31.98,24.2,step(166,206,z))
            rho=((abs(p.x)/xlim)**2.32+(abs(p.y+1.)/ylim)**2.32)**(1/2.32)
            fac=blend(1.,1/max(1,rho),step(145,174,z))
            p.x*=fac;p.y=(p.y+1)*fac-1
        p.x+=offset*a;p.y+=offset*b
        p.x*=s
        return p
    def trouser_leg(s):
        anchor=node('裤管    /    '+('L' if s>0 else 'R'),pantroot)
        def point(t,z,h=0):return pantpos(s,t,z,h)
        hlist=[21+j*55/71 for j in range(71)]+[76+j*135/112 for j in range(113)]
        ss=[loop(146,lambda t:point(t,z)) for z in hlist]
        ob=rings('阔腿长裤    /    Gathered leg',ss,trousers,anchor)
        for theta in (1.586,-1.58):
            def out(t,x=0):
                z=blend(25,194,t)
                a=theta+.14*sin(.032*z+s)+.12*step(163,70,z)+.08*s
                return point(a+x,z,.09)
            tube('侧骨    /    Seam',along(130,out),.38,trouseredge,anchor,8,0)
            for j in (-1,1):
                stitches('双针    /    Double stitch',along(126,lambda t:out(t,.039*j)),.108,trouserline,anchor,1.62)
        # oblique knee panel
        def cut(t,x=0):
            a=1.73-3.38*t
            h=146+s*3.1-58*t-1.82*sin(pi*t)+x
            return point(a,h,.153)
        tube('弧线剪裁    /    Knee dart',along(89,cut),.33,trouseredge,anchor,7,0)
        stitches('贴边线    /    Knee stitch',along(105,lambda t:cut(t,-1.14)),.134,trouserline,anchor,1.38)
        def gore(t,k=0):
            return point(1.655-.864*t+.012*sin(2*t),100+30.95*t+3.1*s+2.11*sin(pi*t)+k,.128)
        tube('膝侧裁片    /    Gusset',along(53,gore),.316,trouseredge,anchor,7,0)
        stitches('膝侧针脚    /    Gusset seam',along(58,lambda t:gore(t,1.12)),.119,trouserline,anchor,1.38)
        for j in (22.8,26.65):
            tube('收口    /    Gather',loop(100,lambda t:point(t,j,.115)),.38,trouseredge,anchor,8,0,True,up=Z)
        def pocketline(q,d=0,off=0):
            t=.67+.72*q+d+.05*sin(pi*q)
            return point(t,195-25*q,off*.49)
        for label,da,h,w,mat in [('暗袋    /    Opening',.0,1.22,1.74,trouserdark),('贴边    /    Welt',-.088,1.5,1.38,pantside),('贴边    /    Welt',.085,1.5,1.05,pantside)]:
            p=along(36,lambda t:pocketline(t,da,h))
            tube(label,p,lambda u:w*(.14+.86*sin(pi*u)**.29),mat,anchor,10,0)
        stitches('口袋明线    /    Welt stitch',along(39,lambda t:pocketline(t,-.103,2.86)),.115,trouserline,anchor,1.45)
        return anchor
    legL=trouser_leg(1);legR=trouser_leg(-1)
    beltloops=[loop(76,lambda a:profileLoop(0,-3,z,w,d,a,2.24)) for z,w,d in [(134,5,8),(142,19,17.5),(156,29,22.4),(179,35,24.73),(193,38.7,24.8),(203,37.1,22.1),(210,34,18.6)]]
    rings('裤裆    /    Rise',beltloops,trousers,pantroot)

    ct=shoegroup=group('05    低帮帆布鞋    /    SNEAKERS',asset)
    rubber=dye('鞋底    /    Natural crepe','dbccb7',.78)
    rimrubber=dye('包头    /    Off-white','efe2cb',.65)
    edgegum=dye('鞋沿    /    Warm rubber','cbbba6',.79)
    solebottom=dye('华夫底    /    Tread','805343',.83)
    garnet=material('鞋标    /    Scarlet','942e24',.73)
    brand=material('鞋标    /    Faded ink','ecd5b5',.71)
    canvas=cloth('鞋帮    /    Canvas black','19171a',.75,.05,.33,1899)
    quarter=cloth('覆片    /    Black duck','241f21',.73,.08,.29,1270)
    tonguemat=cloth('鞋舌    /    Midnight','151315',.71,.04,.28,1480)
    cord=cloth('棉绳    /    Cotton lace','eadcc3',.71,.14,.19,2600)
    canvasline=material('鞋线    /    Waxed cotton','cab797',.8)
    blackline=material('围条    /    Piping','332729',.7)
    nickel=material('鞋眼    /    Worn nickel','c8b9aa',.3,.83)
    # profile as a function of local heel-to-toe distance
    last=Profile([(-34.9,.82,19.5,0),(-34.1,6.1,26.8,.12),(-32,11.35,31.7,.1),(-28,15.56,35.1,-.15),
      (-20,17.78,36.74,-.35),(-8,18.12,38.88,-.51),(0,18.08,38.68,-.57),
      (12,18.75,31.32,-.41),(22,20.1,24.2,-.32),(32,21.13,20.18,.03),(39,20.86,18.31,.14),(46,18.91,17.71,.4),
      (51,15.02,16.64,.47),(54,9.8,14.34,.03),(55.75,3.41,12.33,0),(55.99,.65,10.8,0)])
    def toeheight(y):return 1.85*step(35,56,y)+.34*step(-25,-35,y)
    def shoeco(y,u,r=0,mode=0):
        w,h,dx=last(y)
        a=cos(u);b=sin(u)
        if mode==1:h+=.77
        # slightly lifted vamp and a flatter toe box
        x=dx+(w-.35)*a*(.975+.073*b)
        z=9.32+toeheight(y)+sp(b,.91)*(h-9.32-toeheight(y))
        return V((x+r*a,y,z+r*b))
    def shoe(s):
        anchor=node('左脚    /    L' if s>0 else '右脚    /    R',root,(s*36.85,3.98+s*3.05,0),(0,0,s*(29.55+s*4.13)),22)
        def p(y,u,h=0):
            v=shoeco(y,u,h);v.x*=s
            return v
        def linep(t,d,z):
            y=10.545+45.44*cos(t)
            w,_,dx=last(y)
            d1=min(1,abs(sin(t))/.3)
            return (s*(dx+sign(sin(t))*(max(0.,w-.34)*min(1.,abs(sin(t))/.042) if abs(sin(t))<.05 else w)+d*sin(t)*1.44),y+d*cos(t),z+toeheight(y))
        def soleloop(d,z):
            pts=loop(144,lambda t:linep(t,d,z))
            pts[0]=(0,pts[0][1],pts[0][2]);pts[72]=(0,pts[72][1],pts[72][2])
            return pts
        def sole(name,rows,mat):
            return rings(name,[soleloop(d,z) for z,d in rows],mat,anchor)
        sole('橡胶大底    /    Tread',[(.0,-1.3),(.26,.13),(1.62,.28),(2.21,-.28)],solebottom)
        sole('生胶底边    /    Foxing',[(1.1,-.4),(1.26,.43),(1.85,.82),(2.5,.95),(8.12,.97),(10.8,.61),(11.21,.22),(11.27,-1.27)],rubber)
        sole('黑围线    /    Stripe',[(2.34,.89),(2.46,1.05),(3.46,1.05),(3.53,.89)],blackline)
        sole('沿条    /    Edge',[(8.75,.19),(8.86,.98),(9.5,.93),(9.73,.45)],rimrubber)
        # The upper is a grid of curved transverse sections
        def upper(u,t):
            return p(blend(-34.875,55.96,t),pi*(1-u))
        panel('后帮与鞋面    /    Canvas upper',upper,canvas,anchor,40,80,.71,rev=s>0)
        def toep(u,v):
            t=pi*(1-u)
            return p(blend(42.06-3.91*sin(t),55.975,v),t,.67+.23*sin(t))
        panel('撞色鞋头    /    Rubber toe',toep,rimrubber,anchor,48,44,.9,rev=s>0)
        tube('鞋头弧边    /    Toe piping',along(65,lambda t:toep(t,.008)),.59,edgegum,anchor,8,0)
        for m in (1.8,3.12):
            stitches('月牙线    /    Toe seam',along(73,lambda v:p(42.06-m-3.91*sin(pi*v),pi*v,.21)),.112,canvasline,anchor,1.13)
        def heel(u,v):
            a=(1-u)*pi
            return p(-34.86+v*(17.5-6.1*sin(a)),a,.33)
        panel('后跟补强    /    Counter',heel,quarter,anchor,34,15,.47,rev=s>0)
        for edge in (.92,.83):
            stitches('后跟锁线    /    Counter stitch',along(65,lambda t:heel(t,edge)+V((s*cos((1-t)*pi)*.07,.02,.127))),.123,canvasline,anchor,1.1)
        def heel_panel(u,v):
            x=u*2-1
            return V((x*5.17*s,-35.33+.49*x*x-.49*sin(v*pi),blend(9.23,27.54-1.89*x*x,v)))
        panel('后跟竖条    /    Heel stay',heel_panel,quarter,anchor,12,14,1.52,rev=s>0,edge=.14)
        for u in (.085,.915):
            stitches('后帮纵线    /    Stay seam',along(19,lambda t:heel_panel(u,t)+V((0,-.086,0))),.097,canvasline,anchor,1.23)
        def tongue(u,v):
            y=blend(-6,34,v);a=pi/2+(.665+.1*v)*(1-2*u)
            return p(y,a,.67+.62*cos(u*pi-pi*.5))
        panel('厚鞋舌    /    Tongue',tongue,tonguemat,anchor,20,35,1.28,rev=s>0)
        holes={}
        for side in (-1,1):
            def sidepiece(u,v,r=0):
                y=blend(-20.8,34.9,v)-4.3*sin(pi*u)*v**5
                width=.588+.13*v+.18*step(.18,0,v)
                a=pi*.5-side*blend(width,1.54,u)
                return p(y,a,.87+r)
            panel('鞋眼片    /    Eyestay',sidepiece,quarter,anchor,16,32,1.05,rev=side*s>0)
            tube('翻边    /    Throat',along(47,lambda v:sidepiece(0,v,.1)),.548,canvas,anchor,8,0)
            for off in (.14,.24):
                stitches('鞋细线    /    Edge stitch',along(57,lambda v:sidepiece(off,v,.13)),.126,canvasline,anchor,1.34)
            stitches('后腰线    /    Waist seam',along(42,lambda u:sidepiece(u,.872,.15)),.134,canvasline,anchor,1.16)
            for j,y in enumerate((6.85,13.22,19.84,26.61,33.04)):
                a=pi*.5-side*(.754+.071*j/4)
                pos=p(y,a,1.03)
                normal=norm((s*cos(a),.44*sin(a),sin(a)))
                peg('气眼    /    Eyelet seat',pos,normal,2.02,.87,nickel,anchor,.14,20)
                cycle('圆孔    /    Eyelet rim',pos+.36*normal,normal,1.6,.414,nickel,anchor,21,7)
                peg('内孔    /    Grommet',pos+.49*normal,normal,1.088,.34,tonguemat,anchor,0,16)
                holes[(side,j)]=pos+.55*normal
            if side in (-1,1):
                for y in (-5.29,.0):
                    a=pi*.5-side*(pi*.5-.36)
                    pos=p(y,a,1.05);nn=norm((s*cos(a),.03,sin(a)))
                    peg('透气孔    /    Vent',pos,nn,1.65,.51,canvas,anchor,.13,20)
                    cycle('气环    /    Vent ring',pos+.25*nn,nn,1.37,.37,agedmetal,anchor,20,8)
        def lace(side,j,k,level):
            pts=[]
            for i in range(29):
                f=i/28
                y=blend(holes[(side,j)].y,holes[(-side,k)].y,f)+sin(pi*f)*(.38+.11*side)
                u=pi*.5-blend(side*(.754+.071*j/4),-side*(.754+.071*k/4),f)
                c=p(y,u,1.74+level*1.08*(.32+.68*sin(pi*f))+.48*sin(pi*f))
                c=c.lerp(holes[(side,j)],step(.1,0,f))
                c=c.lerp(holes[(-side,k)],step(.9,1,f))
                pts.append(c)
            up=lambda t:norm((s*side*(1-2*t)*.69,.45,1))
            ribbon('鞋带    /    Cross lace',pts,1.11,.414,cord,anchor,up,k=0,n=10,expo=.66)
        for j in range(4):
            for side in (-1,1):lace(side,j,j+1,int(side==1))
        lace(1,4,4,.12)
        # moulded diamond knurling on the toe guard
        def guard(u,v,r=0):
            t=blend(-1.162,1.162,u)
            z=blend(1.46,9.83-.91*sin(t)**2,v)
            return V(linep(t,1.12+r+.26*sin(pi*v),z))
        panel('护趾围条    /    Toe guard',guard,rimrubber,anchor,70,10,.8,rev=s<0)
        for j in range(2):
            for i in range(33):
                u=.081+i*.026
                f=lambda t:guard(u+(.046*t if j else -.046*t),.24+.57*t,.09)
                tube('防磕纹    /    Texture',along(7,f),.108,edgegum,anchor,5,0)
        if not piece.d.get('shoe_mark',False):return anchor
        def heelstamp(u,v):
            t=pi+blend(-.31,.31,u)
            return V(linep(t,1.57,1.64+8.96*v))
        panel('红标    /    Heel tab',heelstamp,garnet,anchor,26,10,.79,rev=s<0)
        # Tiny star and stripes, purpose-drawn for this asset.
        for i in (-1,1):
            for v in (.41,.63):
                pts=[heelstamp(.5+i*k,v)+V((0,-.062,0)) for k in [.17,.22,.29,.34,.4]]
                tube('鞋标横杠    /    Stitch',pts,.23,brand,anchor,7,0)
        pos=heelstamp(.5,.51)
        star=[pos+V((r*sin(t),-.114,r*cos(t))) for i in range(10) for r,t in [(2.46 if i%2==0 else 1.1,i*pi/5)]]
        mesh('星形鞋标    /    Star',star,[tuple(range(10))],brand,anchor,flat=True)
        return anchor
    shoe(-1);shoe(1)

    ct=innertop=group('06    格衬衫与内领    /    CHECK SHIRT',asset)
    innerroot=node('内搭    /    SHIRT',root)
    checkprof=Profile([(169,37.8,33,1),(188,37.68,32.19,.81),(208,36,30.5,.61),(229,34.5,27.27,.81),(254,34,23,1.71),(277,32.6,21,1.81),(290,24,17.12,2.35),(298,15.8,17.49,3.25)])
    def shirtpos(t,z,h=0):
        w,d,y=checkprof(z)
        fl=.6*cos(7*t+.16*z)+.42*sin(9*t-.08*z)
        fl+=.77*sin(6*t-z*.05)+dart(t,z,-.35,192,.163,38,.015,-1.73)
        fl+=pleat(t,z,-.24,201,1.1,3.,-21.,-1.36)+pleat(t,z,.31,228,.6,4.24,12.,1.51)
        k=step(214,169,z)
        pt=profileLoop(.58, y,z,w+fl,d+fl,t,2.22)
        pt.x+=sin(t)*h;pt.y+=cos(t)*h
        pt.z+=k*(5.76-2.43*cos(3*t)+5.82*sin(t*2)+1.31*sin(6*t))
        pt.z-=2*step(281,298,z)*g(ad(t)/.61)
        return pt
    wine=to_color('392128');redwine=to_color('432329');darkcloth=to_color('1a1216')
    cinnamon=to_color('6f4944');linen=to_color('bba199')
    def checkcolor(a,z):
        x=ad(tau*(a+.073*sin(z*.139))/9.4)/tau
        y=ad(tau*(z+.184*cos(.36*a))/10.2)/tau
        col=cmix(wine,redwine,.21*cos(x*6)+.31+.11*cos(y*6))
        col=cmix(col,darkcloth,.73*step(.22,.26,abs(x)))
        col=cmix(col,darkcloth,.8*step(.19,.23,abs(y)))
        for q in (x,y):
            col=cmix(col,cinnamon,.72*g((abs(q)-.327)/.047))
            col=cmix(col,linen,.412*g(q/.058))
            col=cmix(col,redwine,.42*g((abs(q)-.121)/.029))
        return rgbScale(col,.44)
    def shirt():
        ts=[-.94+i*1.88/176 for i in range(176)]+[.94+i*(2*pi-1.88)/52 for i in range(52)]
        zz=[169+129*j/260 for j in range(261)]
        pts=[];cc=[]
        for z in zz:
            for a in ts:
                pt=shirtpos(a,z)
                pts.append(pt)
                cc.append(checkcolor(36*a+.086*(z-232)*step(259,180,z),z))
        # Open V below neck, under the jacket
        mesh('绒布格子衬衫    /    Tartan',pts,grid(len(ts),len(zz),True,False,True),plaid,innerroot,col=cc)
        def p(u,v):
            z=blend(169,297,v);a=.242*(u-.5)-.035+.023*sin(z*.123)
            return shirtpos(a,z,.63)
        patch('衬衫门襟    /    Shirt strip',18,204,p,plaid,lambda u,v,pt:checkcolor((u-.5)*7.8+.57,pt.z),innerroot,.74)
        for v in (.089,.916):
            pts=along(133,lambda q:p(v,q)+V((0,.092,0)))
            stitches('衬衫锁线    /    Seam',pts,.095,shirtsilk,innerroot,1.34)
        for z in (176,193.68,211.54,229.4,247.26,265.1,282.96,294.6):
            button(p(.54,(z-169)/128),Y,1.85,innerroot,ivory,shirtedge)
        for side in (-1,1):
            def tab(u,v):
                t=side*(.025+u*.99+.17*v)
                z=298.6-(13+2.45*cos(3*u))*v
                pt=shirtpos(t,z,1.52+.61*sin(v*pi))
                pt.x+=side*v*2.04
                pt.z+=2.8+u*1.22
                return pt
            patch('衬衫内领    /    Shirt collar',36,27,tab,plaid,lambda u,v,p:checkcolor(p.x,p.z),innerroot,.89,side>0)
        tube('衬衫下摆    /    Shirttail',loop(120,lambda a:shirtpos(a,169)),.48,shirtedge,innerroot,9,0,True,up=Z)
        stitches('衬衫底线    /    Tail stitch',loop(126,lambda a:shirtpos(a,170.37,.16)),.092,shirtsilk,innerroot,1.33,closed=True)
    shirt()
    ct=coatgroup=group('07    军绿短夹克    /    FIELD JACKET',asset)
    coatroot=node('外套    /    JACKET',root)
    coatprof=Profile([
        (172,46.21,41.83,-.84),(182,46.64,40.65,-.43),(198,44.34,38.12,.19),
        (211,42.84,35.86,1.18),(228,42.19,33.86,.95),(251,40.87,31.3,1.32),
        (267,39,28.23,1.73),(279,37.3,25.82,1.83),(288,34.1,23.21,1.82),
        (294,27.5,20.7,2.4),(299.5,20.72,18.51,2.17)])
    def opening(s,z):
        return (.045+.072*step(261,282,z)+.36*step(278,300,z)+(.241-.096*s)*step(253,211,z)+(.233-.122*s)*step(222,178,z)-.052*step(191,172,z)+.021*sin(z*.12+.3*s))
    def jacket(s,t,z,h=0):
        w,d,y=coatprof(z)
        a=t
        wave=.5*sin(6*t-.093*z+.66*s)+.64*sin(7*t+.061*z-.62*s)+.38*sin(10*t+.09*z)
        wave+=dart(t,z,.52,254,.12,34,.004,1.36)
        wave+=dart(t,z,1.24,244,.167,24,-.017,-2.48)
        wave+=dart(t,z,2.13,242,.182,51,-.005,-1.47)
        wave+=dart(t,z,2.68,238,.26,46,.004,1.62)
        wave+=1.32*bell(t-1.25,z-188,.36,9)
        wave+=dart(t,z,.39,183,.124,25,-.012,1.53)
        wave+=pleat(t,z,1.129,233+3*s,.467,5,14.7,-2.41)
        wave+=pleat(t,z,1.186,215+4.18*s,.44,5.03,-14.88,-1.94)
        wave+=pleat(t,z,.58,192+1.38*s,.51,4.22,9.77,1.47)
        wave+=pleat(t,z,2.161,213,.78,4.71,-10.6*s,-2.16)
        wave+=pleat(t,z,2.73,191,.82,4.18,-8.64*s,1.55)
        wave+=step(198,175,z)*(.81*sin(16*t+s)+.46*cos(22*t+.12*z))+.21*cos(18*t-.146*z)
        wave+=dart(t,z,.88,261,.089,31,-.0156*s,-1.23)
        wave+=dart(t,z,1.12,185,.127,16,.007,-1.68)
        wave+=dart(t,z,2.39,201,.147,26,.011,-1.44)
        wave+=pleat(t,z,.782,204+s*8,.42,3.63,21.42*s,-1.21)
        wave+=pleat(t,z,1.58,220+s*4,.63,3.36,12.58,-1.62)
        wave+=pleat(t,z,2.654,217+4*s,.653,5.3,14.7*s,1.96)
        wave+=step(201,174,z)*(.35*cos(27*t-.16*z)+.36*cos(36*t+.18*z))
        wave*=.74+.25*cos(t)
        wave*=step(3.14,2.7,t)+.23
        wave*=1-.45*step(280,299,z)
        pt=profileLoop(0,y,z,w+wave,d+wave,t,2.15)
        pt.x+=h*sin(t)
        pt.y+=h*cos(t)
        pt.x*=s
        pt.z+=step(221,172,z)*(2.74+1.52*cos(2.97*t+s)+1.84*sin(t*4.1-.11*z+s)-s*.81+5.73*g((t-1.19)/.52))
        pt.z+=(-2.64*s-1.55)*step(237,172,z)*step(1.45,.42,t)
        if s==-1:pt.z+=6.8*step(225,172,z)*step(1.21,.603,t)
        pt.z+=step(275,299,z)*(-7.42*g(t/.68)+2.47*step(1.69,2.81,t))
        # Both panels share the center back.
        if t>2.93:
            k=step(2.93,pi,t)
            pt.z=blend(pt.z,z+step(220,172,z)*4.21+step(276,299,z)*2.47,k)
            pt.y=blend(pt.y,y-d-h,k)
        return pt
    def coatnormal(s,t,z):
        v=jacket(s,t+.005,z)-jacket(s,t-.005,z)
        w=jacket(s,t,z+.05)-jacket(s,t,z-.05)
        return norm(w.cross(v))*s
    def jacketpanel(s):
        parent=node('左襟    /    Left' if s>0 else '右襟    /    Right',coatroot)
        def body(u,v):
            z=blend(172,299.5,v)
            a=blend(opening(s,z),pi,u)
            return jacket(s,a,z)
        panel('夹克身    /    Cloth shell',body,olive,parent,84,99,1.72,rev=s<0,edge=.26)
        def plack(u,v):
            z=blend(172,299.5,v)
            return jacket(s,opening(s,z)+u*.183,z,.437+.29*sin(u*pi))
        panel('前门襟    /    Facing',plack,olive2,parent,9,94,.77,rev=s<0,edge=.17)
        tube('衣襟包边    /    Binding',along(109,lambda f:plack(0,f)),.539,oliveedge,parent,9,0)
        for i in (.123,.845):
            stitches('衣襟明线    /    Topstitch',along(121,lambda f:plack(i,f)+V((0,.168,0))),.109,ot,parent,1.52)
        for z in [177.6,194.1,210.9,227.9,244.8,261.7,278.6,293.1]:
            a=opening(s,z)+.092
            p=jacket(s,a,z,.77)
            if s==1:
                button(p,coatnormal(s,a,z),1.943,parent,bronze,ot,style=1)
            else:
                def openingline(t):return jacket(s,opening(s,z+t)+.096,z+t,.86)
                tube('锁眼    /    Buttonhole',along(9,lambda f:openingline(f*3.56-1.78)),.31,oseam,parent,7,0)
                tube('锁扣线    /    Button stitch',along(9,lambda f:openingline(f*3.9-1.95)+V((.57,.0,0))),.165,oliveedge,parent,6,0)
        def edge(z,h=0):return along(126,lambda f:jacket(s,blend(opening(s,z),pi,f),z,h))
        tube('下摆    /    Coat tail',edge(172,.13),.56,oliveedge,parent,8,0)
        for z in (173.64,177.12):
            stitches('下摆明线    /    Bottom stitch',edge(z,.13),.108,ot,parent,1.56)
        def yoke(t,dh=0):return jacket(s,blend(1.57,pi,t),268+2.82*sin(t*pi/2)+dh,.36)
        tube('背片    /    Yoke seam',along(55,yoke),.359,oliveedge,parent,9,0)
        for dh in (-1.04,-2.6):
            stitches('背片明线    /    Yoke line',along(58,lambda t:yoke(t,dh)),.112,ot,parent,1.59)
        stitches('后中线    /    Center back',along(85,lambda t:jacket(s,pi-.022,blend(173,270,t),.117)),.097,ot,parent,1.42)
        return parent
    coatpanels={s:jacketpanel(s) for s in (-1,1)}
    def collar(s):
        par=coatpanels[s]
        def fl(u,v):
            pts=[V(p) for p in [(5.72,24.47,288.8),(13.42,19.69,296.64),(19.66,12.6,300.7),(20.3,-.36,303.28),(13.7,-13.8,304.19),(0,-16.52,305.05)]]
            pts2=[V(p) for p in [(24.73,26.17,277.36),(29.9,15.94,287.21),(29.94,5.86,292.37),(29.44,-8.57,292.13),(17.87,-17.13,291.28),(0,-21.23,291.34)]]
            p=V(spl(pts,u)).lerp(V(spl(pts2,u)),v)
            p.y+=1.63*sin(pi*v)*cos(pi*u)+1.81*step(.31,0,u)
            p.z+=1.472*sin(pi*v)-1.56*v*step(.42,0,u)
            p.y+=.782*v*sin(5.82*u+2.51*v+s)
            p.x+=2.65*sin(pi*v)*sin(pi*u)
            p.x*=s
            return p
        panel('翻领    /    Collar',fl,olive2,par,48,18,1.44,rev=s<0,edge=.391)
        for side in [lambda f:fl(f,1),lambda f:fl(0,f)]:
            tube('翻领滚边    /    Collar roll',along(51,side),.453,oliveedge,par,8,0)
        for j in (.884,.948):
            stitches('翻领针脚    /    Collar stitch',along(69,lambda f:fl(f,j)+V((0,.11*cos(pi*f),.163))),.103,ot,par,1.43)
        stitches('领角针脚    /    Collar point',along(34,lambda f:fl(.012,f)+V((0,.14,.086))),.103,ot,par,1.33)
    for side in (-1,1):collar(side)
    # Flap chest pockets and the lower slanted welts. Coordinates are measured on the jacket.
    def outerpockets(s):
        par=coatpanels[s]
        def top_(u,v,r=0):
            a=blend(.38,1.13,u)-.019*v
            z=blend(236.33,262.91,v)+1.2*u+.92*s+(1-v)**6*abs(u*2-1)**4*2.12
            h=.73+1.42*sin(pi*u)**.76*sin(pi*v)**.42+.45*step(.95,1,v)
            return jacket(s,a,z,h+r)
        panel('贴袋    /    Patch pocket',top_,olive2,par,26,30,.78,rev=s<0,edge=.16)
        for f in (.063,.943):
            stitches('袋身线    /    Chest stitch',along(43,lambda t:top_(f,t,.12)),.101,ot,par,1.44)
        tube('底边    /    Pocket binding',along(35,lambda t:top_(t,.0)),.396,oliveedge,par,8,0)
        stitches('袋底线    /    Patch stitch',along(42,lambda t:top_(t,.052,.127)),.088,ot,par,1.44)
        def flap(u,v,r=0):
            a=blend(.354,1.144,u)
            z=blend(258.61,266.97,v)+.92*s+.84*u+1.57*(v-1)*sin(pi*u)+1.22*abs(2*u-1)**6*(1-v)**5
            h=blend(3.42,.48,v)+.66*sin(pi*v)+.51*sin(pi*u)
            return jacket(s,a,z,h+r)
        panel('袋盖    /    Pocket flap',flap,olive,par,28,11,1.067,rev=s<0,edge=.3)
        tube('袋盖包边    /    Flap edge',along(36,lambda t:flap(t,0)),.436,olive2,par,9,0)
        for v in (.19,.85):stitches('袋盖线    /    Flap stitch',along(38,lambda t:flap(t,v,.105)),.114,ot,par,1.53)
        # Concealed snap with a small stitch in each corner
        for u in (.069,.921):stitches('套结    /    Bar tack',along(11,lambda t:flap(u,t,.128)),.134,ot,par,1.24)
        def welt(u,v,r=0):
            t=1.101-.424*v+.144*u
            z=187.26+30.4*v+.62*u
            return jacket(s,t,z,1.16+1.49*sin(pi*v)*(.21+.79*u)+r)
        panel('斜口袋    /    Angled side welt',welt,olive2,par,9,33,1.22,rev=s<0,edge=.296)
        tube('袋口    /    Slit',along(32,lambda v:welt(1.,v,-1.22)),1.13,oseam,par,8,0)
        tube('袋口滚边    /    Welt rim',along(32,lambda v:welt(.974,v)),.43,oliveedge,par,8,0)
        for u in (.18,.78):stitches('袋口明线    /    Slit stitch',along(45,lambda t:welt(u,t,.082)),.117,ot,par,1.28)
        for v in (.026,.97):tube('套结    /    Bar tack',along(9,lambda u:welt(u,v,.17)),.173,ot,par,7,0)
    for side in (-1,1):outerpockets(side)

    ct=sleevegroup=group('08    袖子与手    /    POCKET POSE',asset)
    sleeveprof=Profile([
     (192,48,14.62,9.08,10.19),(196,49.57,13.36,10.12,10.68),
     (200.9,50.81,11.26,11.42,12.12),(205.6,51.18,8.37,14.,15.31),
     (210.2,51.84,5.68,13.36,15.46),(217,51.35,1.65,14.94,16.58),
     (225,50.82,-2.14,14.03,16.7),(232,49.13,-4.69,13.76,16.7),
     (241,46.58,-3.35,14.61,16.19),(254,43.18,-1.44,13.69,15.48),
     (271,36.94,0,13.33,16.16),(280,33.12,.33,12.61,15.8),
     (285.6,31.17,1.11,11.34,14.62),(289.4,29.15,1.65,9.1,12.5),
     (292.8,27.35,2.14,5.89,8.35),(293.93,26,2.5,2.41,4.1)])
    def sleevept(s,t,z,h=0,cuff=False):
        x,y,w,d=sleeveprof(z)
        x-=.83*s*sin((z-192)*.044)+3.27*step(211,192,z)
        y+=s*1.2*cos(z*.061)
        w+=.36*sin(z*.34)
        fold=0
        if not cuff:
            fold+=pleat(t,z,1.47,208+1.9*s,1.17,4.09,-5.72,2.63)
            fold+=pleat(t,z,1.3,221.3-2.8*s,1.21,4.16,-7.59,-2.19)
            fold+=pleat(t,z,.59,213.53+1.85*s,.968,5.11,7.21,1.99)
            fold+=pleat(t,z,.45,232+.89*s,.881,5.92,9.8,-2.54)
            fold+=pleat(t,z,2.35,214.24+s,1.182,4.09,-5.2*s,2.42)
            fold+=pleat(t,z,3.11,226-1.3*s,.91,5.42,-9.42,1.64)
            fold+=pleat(t,z,-.16,239-2.13*s,1.31,4.52,-4.,2.14)
            fold+=dart(t,z,.51,257,.28,22,.015,-1.16)
            fold+=dart(t,z,1.12,257,.25,21,-.032,-1.39)
            fold+=dart(t,z,2.53,257,.23,33,-.026,1.04)
            fold+=.77*sin(6*t+.088*z)*step(288,269,z)
            fold+=(.64*sin(9*t+.11*z)+.31*sin(12*t+s))*g((z-205)/11)
            fold+=dart(t,z,1.62,248,.19,21,-.025*s,-1.52)
            fold+=dart(t,z,.28,258,.133,28,.019,-1.18)
            fold+=pleat(t,z,.59,218+2*s,.79,3.15,-12.6,-1.67)
            fold+=pleat(t,z,.94,209-3*s,.63,2.12,9.1,1.22)
            fold+=pleat(t,z,1.88,226-.9*s,.824,2.53,10.57,-1.52)
            fold+=pleat(t,z,2.44,234+1.98*s,.867,3.14,-9.49,-1.73)
            fold+=pleat(t,z,2.04,211-4*s,.639,2.76,-6.2,-1.11)
            fold*=step(195,203,z)
        else:
            fold=.39+.23*sin(7*t+.071*z)
        theta=t
        pt=profileLoop(x,y,z,w+fold+h,d+fold+h,theta,2.06)
        pt.z+=step(234,196,z)*(.45+.55*step(221,198,z))*(2.86*cos(t)+2.83*sin(t))
        pt.z+=s*1.44*step(256,208,z)-3.18*step(211,192,z)
        pt.x*=s
        return pt
    def armpiece(s):
        par=node('左袖    /    L' if s==1 else '右袖    /    R',coatroot)
        def p(t,z,h=0,cuff=False):return sleevept(s,t,z,h,cuff)
        zs=[195.8+i*54.2/62 for i in range(62)]+[250+43.93*i/35 for i in range(36)]
        armrows=[loop(72,lambda t:p(t,z)) for z in zs]
        rings('宽袖    /    Sleeve',armrows,olive,par)
        cuffrows=[loop(60,lambda t:p(t,z,h,True)) for z,h in [(192,-.15),(192.13,.32),(192.54,.74),(194.4,.77),(198.7,.76),(200.02,.95),(200.46,.62),(200.51,.08)]]
        rings('腕口    /    Button cuff',cuffrows,olive2,par)
        for z in (193.74,198.92):
            stitches('袖口明线    /    Cuff stitch',loop(65,lambda t:p(t,z,.91,True)),.127,ot,par,1.37,closed=True)
        for z in (192.43,200.29):
            tube('袖口压边    /    Cuff seam',loop(65,lambda t:p(t,z,.64,True)),.32,oliveedge,par,8,0,True,up=Z)
        for t in (2.27,):
            def sidepath(f,da=0):
                z=blend(201,288.2,f)
                return p(t+.19*sin(pi*f)-.16*f+da,z,.17)
            tube('袖片    /    Sleeve seam',along(120,sidepath),.298,oliveedge,par,7,0)
            stitches('袖缝    /    Sleeve stitch',along(92,lambda f:sidepath(f,-.074)),.118,ot,par,1.47)
        t=.94
        c=p(t,196.28,1.,True)
        button(c,(s*sin(t),cos(t),-.58),1.81,par,bronze,ot,style=1)
        def wrist(t):
            # Ends below the welt, so only the heel of the hand appears in the reference pose.
            coords=[(s*49.31,12.82,199.24),(s*45.87,12.46,192.86),(s*39.28,11.42,189.24),(s*31.91,9.54,187.34),(s*25.24,8.52,183.95),(s*25.8,8.2,178.72)]
            return spl([V(p) for p in coords],t)+Z*(s*1.2)
        wr=along(22,wrist)
        tube('腕部    /    Wrist',wr,[6.08,6.28,5.88,5.64,5.12,4.61,3.12],flesh,par,30,0,up=Y,stretch=1.1)
        orb('手背    /    Palm',wrist(.67),(6.26,6.66,4.38),flesh,par,q=(8,-s*23,0),n=26,m=14)
        tube('拇指    /    Thumb',[wrist(j)+V((s*1.28,4.74,2.08)) for j in (.27,.35,.46,.58)], [2.04,2.47,2.12,.48],flesh,par,n=12,k=4)
        return par
    arms={s:armpiece(s) for s in (-1,1)}


    if not piece.d.get('bag',False):
        root.scale=tuple(a/U for a in piece.d.get('garment_scale',(1.,1.,1.)))
        return
    ct=carry=group('09    斜挎包    /    SATCHEL',asset)
    web=cloth('背带    /    Webbing','171519',.724,.053,.37,1378)
    webedge=cloth('皮边    /    Binding','211e20',.71,.036,.25,1389)
    webstitch=material('车线    /    Slate','4c413a',.82)
    bagmat=cloth('黑布    /    Duck','18171b',.74,.071,.34,1740)
    bagface=cloth('袋盖    /    Waxed canvas','1e1c1e',.664,.061,.4,1735)
    rubbed=material('带片    /    Buffed leather','272322',.55,0,.043)
    bagrim=material('滚条    /    Piping','111013',.5)
    metal=material('带扣    /    Gunmetal','73695e',.371,.655)
    asp=material('氧化铜    /    Dark metal','413b36',.34,.57)
    bagpivot=node('09    单肩包总成    /    BAG',root)
    bag=node('背包主体    /    POUCH',bagpivot,(39.5,-33.9,181.5),(4,-9,135),20)
    def local(p,par=bag):
        bpy.context.view_layer.update()
        return co((par.matrix_world@(co(p)*U))/U)
    bagprofile=Profile([(-22.5,13.3,5.6),(-21.94,17.85,8.16),(-19,20.66,10.27),(-12.67,21.16,10.91),(-2.1,21.52,11.39),(12,21.19,10.82),(17,20.1,9.71),(19.6,17.4,7.14),(20.5,13.6,3.)])
    def bagp(t,z,h=0):
        w,d=bagprofile(z)
        warp=.49*sin(6*t-.14*z)+.18*sin(11*t+.69*z)+.12*cos(5*t+.78*z)
        warp+=(-.98*g((ad(t-1.23+z*.022))/.26)-.95*g((ad(t+1.14-z*.016))/.31))*g((z+9.)/11)
        p=profileLoop(0,0,z,w+warp,d+warp,t,3.65)
        p.x+=h*sin(t);p.y+=h*cos(t)
        return p
    def pouch():
        rows=[loop(72,lambda t:bagp(t,blend(-22.5,20.5,j/46))) for j in range(47)]
        rings('斜挎小包    /    Pouch',rows,bagmat,bag)
        def detail(u,v,h=0):
            t=blend(-1.05,1.05,u)
            z=blend(-19.+1.58*(2*u-1)**4,6.79+.6*cos(pi*u),v)
            return bagp(t,z,1.24+1.22*sin(pi*v)*sin(pi*u)+h)
        panel('前袋    /    Cargo pocket',detail,bagface,bag,34,21,1.41,edge=.18)
        for u in (0,1):
            tube('贴袋边    /    Pocket welt',along(22,lambda v:detail(u,v)),.56,bagrim,bag,8,0)
            stitches('缝合    /    Pocket seam',along(27,lambda v:detail(.054+u*.892,v,.17)),.103,webstitch,bag,1.13)
        for v in (.04,.94):stitches('缝合    /    Pocket seam',along(42,lambda u:detail(u,v,.1)),.105,webstitch,bag,1.18)
        def flap(u,v,h=0):
            t=blend(-1.167,1.167,u)
            z=blend(-3.7+4.6*(u*2-1)**4+.54*sin(4.3*u),16.74+.67*cos(8*u),v)
            return bagp(t,z,1.32+2.44*(1-v)+.61*sin(pi*v)+h)
        panel('袋盖    /    Envelope flap',flap,bagmat,bag,40,23,1.12,edge=.28)
        tube('包盖滚条    /    Welt',along(52,lambda u:flap(u,0)),.69,webedge,bag,8,0)
        for u in (0,1):tube('包盖滚条    /    Welt',along(34,lambda v:flap(u,v)),.67,webedge,bag,8,0)
        for v in (.093,.892):
            stitches('盖线    /    Flap seam',along(53,lambda u:flap(u,v,.147)),.103,webstitch,bag,1.43)
        def tab(u,v):
            x=blend(-4.55,4.55,u)*(.75+.25*step(0,.26,v))
            return V((x,15.52+.15*cos(u*pi*2)-3.51*v**3,blend(-6.5+1.51*(2*u-1)**4,15.,v)))
        panel('皮扣    /    Clasp tab',tab,rubbed,bag,16,19,1.27,edge=.23)
        for u in (.11,.89):
            stitches('缝线    /    Clasp stitch',along(22,lambda t:tab(u,t)+V((0,.108,0))),.094,webstitch,bag,1.4)
        button(tab(.5,.22),Y,3.21,bag,bronze,asp,1)
        for s in (-1,1):
            for j in (-1,1):
                tube('侧边    /    Gusset seam',along(42,lambda v:bagp(s*(pi/2+j*.51),blend(-21,18.6,v),.38)),.53,webedge,bag,8,0)
            def anchor(u,v):
                return bagp(s*(pi/2+(.5-u)*.76),blend(3,17.4,v),1.68+.44*sin(pi*v))
            panel('吊耳    /    Anchor tab',anchor,rubbed,bag,9,14,1.61,rev=s<0,edge=.3)
            button(anchor(.5,.23),(s,0,0),1.84,bag,metal,asp,1)
            points=[(21.71*s,y,z) for y,z in [(-5.96,15.5),(-5.83,20.34),(-4.82,22.18),(0,23.16),(4.79,22.16),(5.87,20.3),(5.99,15.51),(5.38,14.21),(-.11,13.92),(-5.47,14.3)]]
            tube('背带环    /    D ring',points,.87,metal,bag,9,4,True,up=X)
        zippts=[(x,0,21.36-3.45*(x/19)**6) for x in np.linspace(-19,19,49)]
        tube('拉链    /    Zip',zippts,.98,bagrim,bag,9,0)
        for i in range(29):
            x=17.2-i*1.21
            z=21.36-3.45*(x/19)**6
            box('链齿    /    Teeth',(x,0,z+.67),(.6,1.54,.54),.17,asp,bag)
        box('拉头    /    Slide',(-7.,0,22.070),(4.85,2.99,1.58),.54,metal,bag)
        cycle('拉片    /    Zip pull',(-11.67,.28,22.48),Z,(1.47,3.48),.46,metal,bag,n=21,m=7)
    pouch()
    startp=local((-21.71,0,22.88));lastp=local((21.71,0,22.88))
    report('Attachments',tuple(round(i,2) for i in startp),tuple(round(i,2) for i in lastp))
    # Surface normals run from the front attachment, over the left shoulder and down the back.
    sv=[(startp,(.86,-.31,.26)),((50,-7.9,208),(.95,-.18,0)),((44,9.7,213),(.96,.27,.0)),
     ((38.7,23.7,218.69),(.75,.65,.04)),((32,29.83,226),(.57,.81,0)),
     ((22.7,33.32,238.75),(.34,.92,.08)),((12.7,34.94,251.72),(.11,.98,0)),
     ((3.1,34.57,262.8),(.04,1,0)),((-7.66,32.24,275.12),(-.09,1,.03)),
     ((-17.27,30.42,285.77),(-.12,.93,.29)),((-23.96,23.32,294.31),(-.19,.74,.64)),
     ((-25.74,12.34,301.1),(-.11,.32,.93)),((-25.18,1.49,302.57),(-.09,-.03,1)),
     ((-23.86,-12.07,301.16),(-.15,-.38,.88)),((-21.6,-19.42,295.94),(-.19,-.85,.42)),
     ((-18.1,-22.5,286.2),(-.19,-1,.12)),((-13.29,-25.61,275.07),(-.18,-1,.04)),
     ((-6.78,-30.74,260.2),(-.11,-1,.06)),((-.18,-32.53,246.54),(0,-1,.04)),
     ((6.03,-34.96,232.7),(.19,-1,.09)),((15.32,-38.61,221.46),(.18,-.98,.22)),
     ((22.45,-43.93,213.55),(.34,-.85,.44)),(lastp,(.64,-.73,.1))]
    beltpath=[V(p) for p,n in sv];normalpath=[V(n).normalized() for p,n in sv]
    def beltaxes(t):
        slide=clamp(t)
        tan=norm(spl(beltpath,clamp(slide+.00025))-spl(beltpath,clamp(slide-.00025)))
        out,side=basis(tan,spl(normalpath,slide))
        return out,side,tan
    def belt(t,edge=0,h=0):
        out,side,tan=beltaxes(t)
        return spl(beltpath,clamp(t))+side*edge+out*h
    strap=node('包带    /    WEBBING',bagpivot)
    def breadth(t):return 5.71-.83*(step(.065,0,t)+step(.934,1,t))
    def strapsections(t):
        return loop(16,lambda v:belt(t,breadth(t)*sp(sin(v),.42),.847*sp(cos(v),.42)))
    rings('主背带    /    Webbing', [strapsections(i/170) for i in range(171)],web,strap)
    for s in (-1,1):
        tube('包边    /    Selvedge',along(162,lambda t:belt(t,s*breadth(t),.18)),.33,webedge,strap,7,0)
        stitches('包带明线    /    Edge stitch',along(208,lambda t:belt(t,s*(breadth(t)-.74),.887)),.091,webstitch,strap,1.26)
    for v in range(-5,6):
        pipe=tube('织纹    /    Weave',along(148,lambda t:belt(t,v*.76,.85)),.098,webedge,strap,5,0)
        pipe['类型']='缝线'
    def oblong(name,t,x,y,h,r,ma):
        a,b,d=beltaxes(t);c=belt(t,0,h)
        pts=[]
        for i in range(4):
            for j in range(6):
                t=i*pi/2+j*pi/10
                u=cos(t)*(1.16)+(-1 if i in (1,2) else 1)*(x-1.16)
                v=sin(t)*(1.16)+(-1 if i in (2,3) else 1)*(y-1.16)
                pts.append(c+b*u+d*v)
        tube(name,pts,r,ma,strap,10,2,True,up=a)
    def adjuster(t):
        a,b,d=beltaxes(t)
        c=belt(t,0,1.04)
        oblong('日字扣    /    Slide buckle',t,6.84,5.41,1.14,.761,metal)
        tube('调节横杠    /    Bar',[c-b*6.69,c+b*6.69],.63,bronze,strap,10,2)
        rows=[loop(16,lambda v:c+b*5.54*sp(cos(v),.38)+d*(9.17*f-4.49)+a*(.85+sin(pi*f)*.6+.56*sp(sin(v),.38))) for f in [k/10 for k in range(11)]]
        rings('调节带    /    Tab',rows,web,strap)
        for i in (-1,1):
            stitches('回针    /    Stitch',[c+b*i*4.6+a*1.51-3.84*d,c+b*i*4.6+a*2.09,c+b*i*4.6+a*1.52+3.84*d],.113,webstitch,strap,1.24)
    adjuster(.226)
    oblong('皮环    /    Keeper',.296,5.96,1.05,1.11,.73,rubbed)
    for t in (.115,.137,.187,.263,.952):
        p=belt(t,0,.94)
        pinaxis=beltaxes(t)[0]
        peg('铆钉    /    Rivet',p,pinaxis,.913,.27,metal,strap,.1,18)
        peg('小孔    /    Core',p+pinaxis*.14,pinaxis,.43,.15,bagrim,strap,.035,14)


    root.scale=tuple(a/U for a in piece.d.get('garment_scale',(1.,1.,1.)))
