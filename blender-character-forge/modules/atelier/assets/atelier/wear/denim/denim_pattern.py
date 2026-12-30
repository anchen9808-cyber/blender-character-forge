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
    ct=base=group('00   Pattern • denim',asset)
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
    root=node('Pattern | denim',piece.s.root,size=18)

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
        worn=op('MULTIPLY',(-225,-648),fibers,.184)
        weave=op('ADD',(-375,-417),noi.outputs['Fac'],worn)
        lk.new(weave,bump.inputs['Height']);lk.new(bump.outputs['Normal'],p.inputs['Normal'])
        if not colors:
            dye=nd.new('ShaderNodeTexNoise');dye.location=(-872,184)
            dye.inputs['Scale'].default_value=54;dye.inputs['Detail'].default_value=7
            dye.inputs['Roughness'].default_value=.78
            lk.new(tc.outputs['Object'],dye.inputs[0])
            a=nd.new('ShaderNodeValToRGB');a.location=(-390,224)
            for r,val in enumerate((.253,1.91)):
                a.color_ramp.elements[r].color=(*rgbScale(to_color(swatch),val),1)
            lk.new(dye.outputs[0],a.inputs[0]);lk.new(a.outputs[0],p.inputs['Base Color'])
        # Retain a differentiated woven appearance even when the shirt colour uses a vertex field.
        tex=nd.new('ShaderNodeMixRGB');tex.blend_type='MULTIPLY'
        tex.inputs[0].default_value=.75
        if p.inputs[0].is_linked:lk.new(p.inputs[0].links[0].from_socket,tex.inputs[1])
        else:tex.inputs[1].default_value=p.inputs[0].default_value
        b=nd.new('ShaderNodeMapRange');b.inputs[1].default_value=.18;b.inputs[2].default_value=.82
        b.inputs[3].default_value=.374;b.inputs[4].default_value=1.69
        lk.new(weave,b.inputs[0]);lk.new(b.outputs[0],tex.inputs[2]);lk.new(tex.outputs[0],p.inputs[0])
        return ma

    denim=cloth('牛仔布    /    Washed ink','29292d',.786,.061,.436,1506)
    denimdark=cloth('牛仔布    /    Deep indigo','202023',.826,.037,.311,1823)
    denimedge=cloth('牛仔布    /    Faded edge','39383c',.806,.058,.34,1652)
    beltmat=cloth('牛仔布    /    Shuttle denim','28282b',.793,.052,.305,1727)
    pocketmat=cloth('牛仔布    /    Pocket','302e32',.814,.064,.346,1517)
    dyeLight=dye('烟棕    /    Bartack','8f6945',.817,spec=.137)
    dyeGold=dye('麦穗    /    Stitch','b0824d',.796,spec=.23)
    dyeDark=dye('深棕    /    Back stitch','604638',.87,spec=.173)
    seam=dye('嵌线    /    Fold','110f16',.87,spec=.108)
    vintage=cloth('棉    /    Breton stripes','c9af94',.846,.074,.241,1761,True)
    rib=cloth('棉    /    Ivory rib','e4caaa',.859,.067,.285,1768)
    ribdark=cloth('棉    /    Inside','846755',.916,.055,.261)
    threadcream=dye('棉线    /    Topstitch','ffe7c2',.832,spec=.188)
    threadrusset=dye('枣红    /    Yarn','8b3736',.734,spec=.23)
    lozenge=cloth('标    /    Arm patch','1b1821',.758,.068,.18,1673)
    patina=material('古铜    /    Antique','745339',.45,.774,spec=.441)
    bronze=material('古铜    /    Slide','b68c4b',.336,.687,spec=.464,coat=.129)
    brassy=material('金扣    /    Polished edge','f0c884',.287,.66,spec=.449)
    buff=material('铜扣    /    Satin gold','dcb069',.336,.587,spec=.42)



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
    def pleat(t,z,ang,height,w0,ww,tilt,depth):
        d=ad(t-ang)
        h=z-height-tilt*d
        return depth*exp(- (d/w0)**2)*(g(h/ww)-.67*g((h+ww*.86)/(.72*ww)))
    def dart(t,z,ang,hgt,width,length,bend,depth):
        d=ad(t-ang-bend*(z-hgt))
        return depth*exp(-((z-hgt)/length)**2)*(g(d/width)-.71*g((d+width*.86)/(.59*width)))

    def arange(a,b,n):return [blend(a,b,j/n) for j in range(n+1)]
    def loops(name,slices,segments,func,mat,par,rgb=None,caps=False,inside=0,**kw):
        rr=[];tint=[]
        for z in slices:
            rr.append(loop(segments,lambda a:func(a,z)))
            if rgb:
                tint.extend(loop(segments,lambda a:rgb(a,z)))
        o=rings(name,rr,mat,par,caps=caps,col=tint if rgb else None,**kw)
        if inside:shell(o,inside)
        return o
    def overlock(name,points,r=.113,mat=dyeLight,par=None,pitch=1.41,close=False):
        return stitches(name,points,r,mat,par or root,spacing=pitch,frac=.72,closed=close)
    def twill_axis(t,e=2.28):return (abs(sin(t))**e+abs(cos(t))**e)**(-1/e)
    # The front and back share a continuous striped knit. Stripe boundaries follow the cloth.
    ct=shirtgrp=group('05    条纹短袖    /    BRETON',asset)
    shirt=node('05    /    TEE',root)
    peach=material('手臂    /    Peach tint','eda583',.555,colors=True,spec=.192)
    bsPeach=peach.node_tree.nodes.get('Principled BSDF')
    bsPeach.inputs['Subsurface Weight'].default_value=.091
    bsPeach.inputs['Subsurface Radius'].default_value=(1,.52,.31)
    bsPeach.inputs['Subsurface Scale'].default_value=.00362
    def tubeProfile(name,profile,mat,par):
        return rings(name,[loop(64,lambda t:(x+w*sin(t),y+d*cos(t),z)) for z,x,y,w,d in profile],mat,par,sub=1)
    # neck provided by the measured face

    inkcream=to_color('ead5b9')
    inkstrip=to_color('424354')
    inkred=to_color('93423e')
    inkgold=to_color('cf8726')
    def stripe(x):
        t=x%29.37
        for h,q,c in [(2.06,2.1,inkstrip),(8.19,2.026,inkred),(14.41,2.27,inkstrip),(20.95,1.942,inkgold),(25.672,.94,inkred)]:
            if abs(t-h)<q+.11:return cmix(inkcream,c,step(q+.103,q-.089,abs(t-h)))
        return inkcream
    def band_z(z0,z1,phase,stretch=1.):
        zs=set(round(q,5) for q in arange(z0,z1,round((z1-z0)/1.175)))
        for j in range(-17,18):
            for m,w in [(2.06,2.1),(8.19,2.026),(14.41,2.27),(20.95,1.942),(25.672,.94)]:
                for h in (m+w,m-w):
                    for t in (-.107,.107):
                        z=(29.37*j+h+t)/stretch-phase
                        if z0<z<z1:zs.add(round(z,5))
        plan=[]
        for k in sorted(zs):
            if not plan or k-plan[-1]>.041:plan.append(k)
        return plan
    def minishift(z):return 4.61-6.94*step(206.,284.,z)
    teecut=Profile([
     (201.,19.89,17.8,-1.31),(210.,26.26,21.3,-1.61),(218.,32.29,24.45,-1.68),
     (225.,33.83,25.75,-1.6),(239.,32.53,24.89,-1.5),(250.,31.71,23.23,-1.51),
     (263.,31.19,21.11,-2.15),(274.,32.7,19.96,-2.21),(280.,33.1,18.34,-2.32),
     (284.,30.04,16.28,-2.28),(287.99,23.63,14.57,-2.29),(290.,15.91,12.26,-1.67),(290.65,10.61,10.91,-1.31)])
    def t_body(t,z,puff=0.):
        a,b=sin(t),cos(t);w,d,cy=teecut(z)
        h=step(277.,291.,z);bottom=step(254.,222.,z)
        f=.339*sin(7*t+z*.066)+.282*cos(5*t-z*.074+.15)
        f+=dart(t,z,1.211,253,.151,14,-.033,1.14)+dart(t,z,-.88,247,.13,19,.012,-1.42)
        f+=dart(t,z,-2.118,261,.103,16.1,-.012,-.724)+dart(t,z,2.37,254,.162,18,.029,-1.334)
        for side in (-1,1):
            f+=pleat(t,z,side*1.41,228+side*2.11,.672,2.8,side*7.34,2.02)
            f+=pleat(t,z,side*1.66,241+side*5.79,.764,2.48,-side*12.26,-1.47)
        f+=.344*sin(11*t+.11*z)*bottom
        f*=(1.-h*.823)
        x=minishift(z)
        v=profileLoop(x,cy,z,w+f+puff,d+.7*f+puff,t,2.184-.136*h)
        v.z+=.117*(v.x-x)*step(201.,275.,z)-h*(.46+5.63*smooth(b))*b*b
        v.z+=.534*sin(t*3+z*.093)*step(287,259,z)+.716*cos(2*t+.081*z)*bottom
        return v
    bodybands=band_z(201.,290.65,-269.37,1.064)
    loops('条纹    /    Jersey',bodybands,112,t_body,vintage,shirt,lambda a,z:rgbScale(stripe((z-269.37)*1.064),.982+.027*cos(41*a+.541*z)),inside=1.04)
    def collarP(t,q,off=0):
        a,b=sin(t),cos(t)
        z=290.58-q*(1.13+4.256*b*b)
        p=t_body(t,z,.58+.12*sin(q*pi)+off)
        p.z+=.741+.142*sin(pi*q)+off*.72-.53*q
        p.x+=.569*a
        p.y+=2.52*b*(1.-q*.77)+.569
        return p
    neckRim=rings('领口    /    Neck band',[loop(116,lambda t:collarP(t,j/9)) for j in range(10)],rib,shirt,caps=False)
    shell(neckRim,1.11);roundover(neckRim,.37,3,34)
    for j in (0.,.96):
        path=loop(125,lambda t:collarP(t,j,.07))
        tube('领口罗纹    /    Ribbing',path,.327 if j==0 else .225,rib,shirt,9,0,True)
        overlock('领口走线    /    Chain stitch',loop(152,lambda t:collarP(t,.152 if j==0 else .838,.121)+Z*.11),.106,threadcream,shirt,.84,True)
    # Follow the tilt in the key pose. Sleeve caps flow into the shoulder seam.
    def rolled(s):
        side='L' if s>0 else 'R'
        arm=node('袖山与手臂    /    '+side,shirt)
        elbowX=40.68 if s==1 else -34.62
        endz=255.67+5.71*s
        foot=V((34.17*s-.37,-1.9,endz))
        axis=norm((-.309*s,.044,1.))
        outside=norm((s,0,.314))
        inwards=axis.cross(outside)*s
        sleeve_profile=Profile([(0,15.45,15.91),(4.5,15.9,16.),(9.34,15.49,15.74),(16.53,15.28,15.4),
            (21.37,14.16,14.99),(26.65,11.41,12.41),(29.66,7.68,9.74),(31.88,4.22,6.2),(32.57,.21,.3)])
        def sleeve(t,z,puff=0):
            a,b=sin(t),cos(t)
            w,d=sleeve_profile(z)
            f=.433*sin(5*t+z*.123)+.239*cos(3*t-z*.259)+.31*cos(9*t-.121*z)*step(16,0,z)
            f+=pleat(t,z,1.1,12.41,.63,2.08,8.4,-1.61)
            f+=pleat(t,z,.77,19.94,.67,2.24,-9.6,-1.15)
            f+=dart(t,z,-1.24,11,.231,11,.008,-1.368)
            f+=pleat(t,z,-.41,11.41,.61,2.5,-10.1,.86)
            f+=pleat(t,z,2.46,14.44,.53,2.47,11.49*s,-1.036)
            f*=step(32.5,23,z)
            axial=z+.51*cos(2*t+.093*z+.1*s)*step(30.,14.,z)+.49*sin(3*t)*step(9.,0.,z)
            return foot+axis*axial+outside*(w+f+puff)*a+inwards*(d+f+puff)*b
        loops(side+'    /    短袖',band_z(2.64,32.57,-3.6,1.101),96,sleeve,vintage,arm,lambda a,z:stripe((z-3.6)*1.101),inside=.87)
        loops('翻折袖口    /    Rib cuff',arange(.1,4.19,8),104,lambda a,z:sleeve(a,z,.46+.119*sin(z*.82)),rib,arm,inside=1.38)
        for z in (.34,4.118):
            tube('袖口滚边    /    Cuff',loop(93,lambda t:sleeve(t,z,.55)),.269,rib,arm,n=8,k=0,closed=True)
            overlock('袖口绗线    /    Stitch',loop(128,lambda a:sleeve(a,z+(.48 if z<2 else -.51),.666)),.093,threadcream,arm,.831,True)
        for angle in (1.68,4.68):
            tube('袖骨    /    Seam',along(36,lambda v:sleeve(angle,blend(4.25,29.21,v),.019)),.193,rib,arm,8,0)
        # A woven black patch, with individual glyph strokes sewn on the curved sleeve.
        if s==1 and piece.d.get('sleeve_label',False):
            def logo(x,y,p=.614):
                return sleeve(.826+x/16.41,9.36+y,p)
            panel('袖标    /    Label',lambda u,v:logo(8.88*(u-.5),5.72*(v-.5)),lozenge,arm,37,13,.48,False,.12)
            corners=[(-4.25,-2.64),(4.25,-2.64),(4.25,2.64),(-4.25,2.64),(-4.25,-2.64)]
            runs=flatten([along(11,lambda t:logo(blend(x,x2,t),blend(y,y2,t),.743))[:-1] for (x,y),(x2,y2) in zip(corners,corners[1:])])
            overlock('袖标针脚    /    Label stitch',runs,.048,denimedge,arm,.561,True)
            font=[
            [[(0,0),(0,1),( .73,1),(1,.82),(.96,.62),(.65,.53),(0,.53)],[(.64,.53),(1,.4),(1,.16),(.72,0),(0,0)]],
            [[(0,0),(.44,1),(.57,1),(1,0)],[(.225,.397),(.779,.397)]],
            [[(.01,.948),(.73,.994),(1,.81),(.9,.645),(.5,.515),(.9,.412),(1,.18),(.71,.01),(.01,.083)]],
            [[(.16,.774),(.54,1),(.57,.015)],[(.18,0),(.96,0)]],
            [[(.5,1),(.139,.91),(.009,.64),(.02,.207),(.229,.047),(.542,.0),(.8,.075),(.974,.283),(.95,.72),(.79,.942),(.5,1)]]]
            for j,letter in enumerate(font):
                for stroke in letter:
                    tube('织标字    /    BA310',[logo(-3.24+1.397*j+.931*x,1.648*(y-.5),.884) for x,y in stroke],.099,threadcream,arm,7,0)
            for i in (0,1):
                tube('袖标花线    /    Emblem',[logo(x-4.26,2.43+y,.765) for x,y in ([(-2,-.23),(-1.38,.43),(-1.,.58),(-.62,.52),(0.,-.12)] if i==0 else [(0,0),(.36,.94),(1.,1.41),(1.74,1.57),(2.46,1.12)])],.149,inkcloth,arm,7,5)
        # Continuous skin from the upper arm through the elbow to the tucked hand.
        points=[(0,foot.x-4.63*s,-2.86,endz+16,9.36,9.49),(1,foot.x+.44*s,-2.53,endz+1.,8.71,8.62),
        (2,elbowX-(2.83 if s==1 else .22)*s,-2.97,243.81+s*2.26,8.52,8.41),(3,elbowX,-3.32,232.61+s*2.39,8.26,8.15),
        (4,elbowX+.45*s,-1.18,226.39+s*2.2,8.42,8.12),(5,elbowX+1.18*s,4.26,216.89+s*1.11,8.49,8.06),
        (6,elbowX+1.62*s,9.16,205.9,7.297,7.27),(7,elbowX+1.71*s,11.28,201.5,7.02,7.22),
        (8,elbowX+1.49*s,11.57,196.11,7.39,7.6),(9,elbowX-.43*s,10.4,191.76,6.68,7.14),
        (10,elbowX-2.96*s,8.98,187.73,4.65,5.53),(11,elbowX-4.11*s,7.9,185.33,1.34,1.83)]
        rough_arm=Profile(points)
        def form(u):
            # Cubic guide smoothed over the bend. Keep a narrower wrist.
            return arm_stations[round(u,6)]
        def station(u):
            taps=[(d*.132,exp(-.5*(d/3.8)**2)) for d in range(-10,11)]
            fringe=[(k,rough_arm(u+y)) for y,k in taps]
            return tuple(sum(v[i]*k for k,v in fringe)/sum(k for k,_ in fringe) for i in range(5))
        arm_stations={round(u+b,6):station(u+b) for u in arange(0,11,81) for b in (-.775,.0,.775)}
        def skinpt(t,u):
            x,d,z,w,r=form(u)
            path=norm(V(form(u+.775)[:3])-V(form(u-.775)[:3]))
            path=norm(path.lerp(-Z,.29+.66*step(5.3,7.62,u)))
            a,b=basis(path,X*s)
            f=1.+.054*cos(t+.84)*g((u-4.6)/1.32)+.045*g((u-5.3)/1.05)-.029*g((u-6.66)/.53)+.029*cos(t*2-.42)*g((u-3.52)/1.42)
            return V((x,d,z))+a*(sin(t)*w*f)-b*s*(cos(t)*r*f)
        def tint(t,u):
            return cmix(to_color('f1b494'),to_color('d37265'),.36*g((u-3.65)/1.13)*g((ad(t-3.1))/1.57)+.174*g((u-7.38)/1.38))
        loops(side+'    /    臂与手腕',arange(0,11,81),64,skinpt,peach,arm,tint,caps=True)
    inkcloth=cloth('刺绣    /    Indigo','292a48',.86,.06,.26)
    for side in (-1,1):rolled(side)

    # Each trouser leg opens onto half the waist at the saddle.
    # Endpoints are shared at the fork and up the two rise seams.
    ct=denimgrp=group('06    墨色背带裤    /    DUNGAREES',asset)
    pantroot=node('06    /    SELVEDGE',root)
    saddle=153.
    # Pattern height, leg radius at side and at front, depth offset and allowance.
    legform=Profile([
     (7.1,32.26,41.12,-13.46,.06),(11.1,32.86,42.24,-13.26,.04),(16.73,33.28,42.53,-12.83,.039),
     (22.38,33.14,41.07,-12.69,.057),(27.51,36.69,45.11,-12.22,.216),(33.51,37.418,46.6,-11.24,.306),
     (39.3,35.71,44.53,-10.82,.354),(43.5,35.28,43.02,-10.65,.386),(51.4,37.86,45.39,-10.87,.43),
     (61.9,38.03,46.65,-11.86,.37),(73.,36.12,44.74,-11.08,.32),(83.,34.54,43.24,-9.28,.38),
     (98.,33.43,44.58,-6.31,.35),(114,32.47,44.69,-5.17,.25),(136.,29.85,42.97,-3.13,.18),
     (153.,27.62,39.39,-1.71,.19),(173.,25.94,36.3,-1.93,.28),(195.,23.46,33.22,-1.76,.14),
     (218.,20.,28.04,-1.79,.06)])
    hipform=Profile([(153,53.5,39.38,-1.14),(166.,51.62,38.51,-1.67),(179.,50.1,36.51,-1.96),(192.,48.14,34.62,-1.21),
       (202.,45.91,32.37,-1.72),(210.,40.56,29.53,-1.46),(216.,36.27,27.89,-1.44),(222.,35.48,27.14,-1.53)])
    def riseX(z):return 4.77-7.79*step(171.,23.,z)-.81*step(211,224,z)
    def denim_fold(s,t,z):
        # Long drains below the hand, two shallow reverse knee pleats and free thick folds at the ankle.
        p=.394*sin(t*4.+z*.064+.6*s)+.439*sin(6*t-z*.033+s*1.2)
        p+=.367*cos(t*9+z*.075+.55*s)*g((z-154)/54)
        p+=.168*sin(t*16+sin(.136*z)+s)*g((z-154)/46)
        p+=dart(t,z,.57+.18*s,174,.132,34,.007*s,-1.87)
        p+=dart(t,z,.18,173,.129,30,.006,-1.48)
        p+=dart(t,z,-.82+.25*s,153,.184,36,-.013*s,-1.57)
        p+=dart(t,z,.92,139,.197,54,.008,-2.01)
        p+=dart(t,z,-.11+.118*s,116,.329,56,.0012*s,-2.19)
        p+=dart(t,z,-.84+.148*s,91,.205,48,.008*s,-2.13)
        p+=dart(t,z,.803,73,.263,43,-.0052*s,-1.78)
        p+=dart(t,z,2.61+.34*s,111,.21,67,.0046,-2.02)
        p+=dart(t,z,3.54+s*.197,138,.191,64,.0014,-2.46)
        p+=dart(t,z,-2.71-s*.25,68,.224,40,-.003,-2.53)
        p+=pleat(t,z,.65,109+s*10,.824,9.09,39.2*s,-1.14)
        p+=pleat(t,z,-.77,122-s*6,.806,7.77,31.6,-1.77)
        p+=pleat(t,z,2.87,117-9.32*s,1.07,9.68,-24.36*s,-2.22)
        p+=pleat(t,z,2.53,98+8*s,.92,8.11,23.31,-1.77)
        p+=pleat(t,z,-2.04,128+8.31*s,.68,4.48,22.14,-1.78)
        p+=pleat(t,z,1.747,99+9.34*s,.745,7.48,38.7*s,1.84)
        p+=pleat(t,z,.884,75.3-8.3*s,.873,6.731,31.45*s,-1.54)
        p+=pleat(t,z,-.38,67.3+3*s,.781,8.311,-19.*s,-2.18)
        p+=pleat(t,z,3.44,71+7*s,.938,6.46,-23.31*s,-2.14)
        if z<126:
            # Compression changes phase around the back seam as it drops behind the heel.
            wave=3.06*sin(2*t+.67*s)+2.43*cos(3*t+.026*z+s)+1.43*sin(5*t-.113*z)
            p+=2.18*g((z+wave-50.-3.2*s)/8.3)-2.69*g((z+.76*wave-41.-1.96*s)/4.41)
            p+=1.28*g((z+.7*wave-33.82+1.52*s)/4.91)-1.42*g((z+wave-22.52)/3.4)
            p+=pleat(t,z,.398,50.+3.12*s,1.026,6.74,-8.86*s,3.722)
            p+=pleat(t,z,1.11,42.55-s*7.71,1.01,5.056,14.01*s,-3.413)
            p+=pleat(t,z,-.724,43.81-3.07*s,1.04,6.71,6.87*s,-2.926)
            p+=pleat(t,z,1.821,54.2-s*6.23,.83,6.68,15.28,3.112)
            p+=pleat(t,z,1.302,32.86+s*1.1,.792,6.88,-13.31,2.41)
            p+=pleat(t,z,2.55,52.31-s*2.26,.87,7.26,-13.7*s,3.86)
            p+=pleat(t,z,3.11,31.14+3.1*s,1.04,7.13,-12.2*s,3.29)
            p+=pleat(t,z,-2.366,42.73+s*5.3,.817,5.88,14.24,-3.27)
            p+=pleat(t,z,-2.742,65.81+s*6.77,.87,5.66,-19.77*s,2.642)
            p+=pleat(t,z,-.12,23.34-2.51*s,.913,5.01,8.57*s,-3.16)
            p+=g((z-26.)/17.)*(.49*cos(12*t-.067*z)+.47*cos(7*t+.27*z)+.229*sin(19*t+.086*z))
        return p*blend(.26,.948,step(10.,34.,z))
    def lower_leg(s,t,z,off=0.):
        a,b=sin(t),cos(t)
        w,d,cy,allow=legform(z)
        av=abs(ad(t+pi/2))
        inner=step(1.081,.0,av)
        outer=step(.06,.921,a)
        cx=w+.19+.12*sin(z*.053+s)+.65*g((z-113)/33)
        cx-=3.28*g((z-49.)/49.)+1.81*step(147,170,z)
        v=denim_fold(s,t,z)
        sub=z+step(96,9,z)*(.79*sin(5*t+.041*z)+2.58*sin(2*t-.047*z+s*.71)+1.23*cos(3*t+.124*z))
        sub+=s*(2.665*step(78,31,z)*step(12,39,z)+2.06*sin(t*3+.06*z)*g((z-52.)/32.))
        # The toe pushes up the leading edge, the back falls to a low turn-up.
        nose=step(.0,.981,cos(t-.128-.081*s))
        sub+=(25.48+.21*s)*nose*step(81.,4.,z)
        sub+=(6.45+2.11*b)*step(49.,4.,z)*step(.46,-.72,b)
        sub+=1.57*step(63.,4.,z)*step(.24,-.84,a)
        sub+=5.46*step(63.,4.,z)*step(-.25,-.96,a)*step(-1.13,.03,b)
        sub-=1.22*step(44.,4.,z)*outer*step(-.15,.92,b)
        sub-=1.79*g((z-14.)/6.)*g(ad(t-1.87)/.87)
        sub+=2.32*step(116.,31.,z)*outer*(.48+s*.46)
        aspect=twill_axis(t,2.096+allow)
        x=cx+(w+v)*a*aspect
        # Distribute inward compression over an arc instead of letting the legs intersect.
        k=.056+.126*g((z-118.)/38.)
        x=x+(w+v-cx+k)*inner
        x=.5*(.049+.156*av+x+hypot(x-.049-.156*av,.39))
        x=blend(x,(w+v*step(.375,.96,av))*(1.+a),step(123.,saddle,z)*inner)
        x-=step(40.,5.,z)*step(-.068,.82,a)*(3.63+1.54*s)*step(-.71,.53,b)
        x+=step(50.,8.,z)*step(.09,.69,a)*step(-.37,.56,b)*(1.8-1.46*s)
        sub+=step(57.,6.,z)*step(-.31,.77,b)*(1.96+4.11*step(.44,-.77,a))
        y=cy+(d+.86*v)*b*aspect
        y-=step(58.,4.,z)*step(.13,-.64,b)*(2.06+.55*s)
        y+=1.47*s*step(118.,29.,z)+1.82*step(78.,31.,z)*sin(t+.4*s)-1.87*g((z-47.)/12.)
        lean=(.893*sin(z*.097)+.624*cos(z*.147)+.892*sin(z*.184+.556))*step(145.,123.,z)*step(25.,60.,z)
        x+=.726*step(36.,7.,z)*step(-.553,-.924,a)*step(.39,-.56,b)
        return V((riseX(z)+s*(x+off*a)+lean*(.52+.48*inner),y+off*b,sub))
    def hip(s,a,z,off=0.):
        w,d,cy=hipform(z);sa,sb=sin(a),cos(a)
        f=dart(a,z,.414+s*.21,202,.117,21,.009,-1.26)+dart(a,z,.603-s*.119,209,.099,18,.0098,-1.5)
        f+=dart(a,z,2.757,198,.11,34,-.005,-1.551)+dart(a,z,2.36+s*.092,209,.049,16,-.015,-1.39)
        f+=.55*cos(6*a+.051*z+.3*s)+.24*sin(11*a-.127*z+s*.8)
        f+=pleat(a,z,2.05,185+6*s,.397,3.8,-27.2,-1.35)+pleat(a,z,.616,185-6*s,.416,3.16,20.1,-1.43)
        f+=.33*sin(17*a+.124*z)*g((z-205.)/16.)
        f*=step(.0,.287,abs(sa))
        # Scoop the base into each side opening. The separately sewn bags pass in front of the hands.
        inset=g((a-1.198)/.511)*step(183.,204.,z)*(14.23-1.1*s)
        e=twill_axis(a,2.332)
        x=(w+f)*sa*e-inset
        y=cy+(d+f*.884)*sb*e
        y-=sb*1.46*g((sa/.08))
        y-=g((a-.867)/.389)*step(184.,208.,z)*4.26
        x+=.51*sa*g((z-185.)/23.)
        return V((riseX(z)+s*(max(.0,x)+off*sa),y+off*sb,z))
    def pant(s,t,z,off=0.):
        p=lower_leg(s,t,z,off)
        if z<=saddle:return p
        a=.5*(t+.5*pi);q=hip(s,a,z,off)
        k=clamp((z-saddle)/37.)
        if k>.999:return q
        # Open the two rise curves with a rounded saddle. Preserve the transverse derivative
        # away from the inseam and do not collapse multiple vertices at the crotch.
        dy=p.y-legform(z)[2]
        rad=24.36*sqrt(1.-(1.-k)**3.16)*cos(a)**8
        p.y=legform(z)[2]+copysign(hypot(dy,rad),cos(a))
        return p.lerp(q,smooth(k))
    def sewing():
        n=168
        zs=arange(7.1,25.,28)[:-1]+arange(25.,74.,84)[:-1]+arange(74.,153.,74)[:-1]+arange(153.,220.,67)
        ts=arange(-pi/2,1.5*pi,n)
        v=[];ff=[];join={}
        for s in (-1,1):
            prev=[]
            for j,z in enumerate(zs):
                row=[]
                for k,t in enumerate(ts):
                    if k==n and z<=saddle:idx=row[0]
                    elif z>=saddle and k in (0,n) and (j,k) in join:idx=join[(j,k)]
                    else:
                        idx=len(v)
                        v.append(pant(s,t,z))
                        if z>=saddle and k in (0,n):join[(j,k)]=idx
                    row.append(idx)
                if j:
                    for k in range(n):
                        ff.append((prev[k],prev[k+1],row[k+1],row[k]))
                prev=row
        clothbody=mesh('连续裁片    /    Joined legs',v,ff,denim,pantroot)
        shell(clothbody,.88)
        clothbody.modifiers[-1].use_even_offset=False
    sewing()

    def bands(s):
        side='L' if s==1 else 'R'
        local=node(side+'    /    裤脚与针脚',pantroot)
        # Worn-in hem. The binding stays on the pant surface as it rises over the shoes.
        def edge(t,u,k=0.):
            return pant(s,t,7.1+u*6.26,.6+.19*sin(pi*u)+k)
        cuff=loops('裤脚翻边    /    Facing',arange(.0,1.,8),168,lambda t,v:edge(t,v),beltmat,local,inside=.963)
        for u in (.016,.996):
            linepts=loop(168,lambda a:edge(a,u,.01))
            tube('压边    /    Selvedge',linepts,.347,denimedge,local,8,0,True)
            overlock('裤脚明线    /    Hem stitch',loop(202,lambda a:edge(a,.218 if u<.2 else .796,.134)),.099,dyeLight,local,1.47,True)
        def stitchline(v,x=0,off=.3):
            z=blend(12.,191.,v)
            theta=pi*.5+.103*sin(z*.045+.32*s)+.14*step(180.,108.,z)+.13*s*g((z-51.)/47.)+x
            return pant(s,theta,z,off)
        tube('裤侧骨    /    Outseam',along(187,lambda v:stitchline(v,0,.111)),.419,denimedge,local,11,0)
        for mul in (-1,1):
            k=1. if mul<0 else .75
            overlock('外侧明线    /    Double stitch',along(187,lambda v:stitchline(v,mul*.044*k,.174)),.113,dyeDark if mul==1 else dyeLight,local,1.666)
        # Insertion pocket sewn as a contoured panel from the front waist round the hand to the seat.
        pts=[(20.61,24.8,218.),(25.69,25.84,214.56),(32.,25.95,207.93),(38.1,24.54,202.38),
              (44.89,21.41,196.28),(48.41,16.98,192.61),(49.41,10.76,191.84),
              (48.29,2.8,195.51),(46.4,-4.8,200.18),(42.18,-13.11,207.21),(35.18,-18.72,214.41),(27.82,-21.71,218.43)]
        controls=[V(p) for p in pts]
        def pocket(u,v,inc=0):
            x,y,high=spl(controls,u)
            high+=s*.74*cos(4.89*u)+4.89*g((u-.508)/.252)
            z=blend(159.5+2.95*sin(u*pi),high,v)
            a=blend(.511,2.471,u)
            h=pant(s,2*a-.5*pi,z,.014)
            topAtZ=V((riseX(z)+s*x,y,z))
            normd=norm((s*sin(a),cos(a),.027))
            # Constrain the facing to sit above the leg. Seat the lower turn-in below the surface.
            basep=h.lerp(topAtZ,v**1.76)
            lift=(basep-h).dot(normd)
            delta=.541*sin(pi*v)**.78+.493*step(.18,1.,v)+.19*g((v-.939)/.042)
            delta-=.35*step(.145,0.,v)
            delta+=.12*sin(u*24.+v*3.)*sin(v*pi)
            basep+=normd*(delta+inc+.5*(hypot(lift,.361)-lift))
            return basep
        panel('斜插袋    /    Slant pocket',pocket,denim,local,104,49,.876,s<0,.26)
        topedge=along(113,lambda u:pocket(u,1,.16))
        tube('斜袋粗滚边    /    Folded welt',topedge,.728,beltmat,local,10,0)
        tube('斜袋内翻边    /    Pocket lining',along(91,lambda u:pocket(u,1.,-.65)-Z*.467),.839,seam,local,9,0)
        for j in (.89,.951):
            overlock('斜袋线    /    Pocket stitch',along(97,lambda u:pocket(u,j,.19)),.139,dyeLight if j>.91 else dyeDark,local,1.32)
        # Back patch on the wearer's right. A separate large cargo pocket on the opposite side.
        if s<0:
            def seat(u,v,off=0.):
                a=blend(2.263,2.91,u)
                zbot=151.34+5.96*abs(u-.5)*2
                z=blend(zbot,189.16+.558*cos(u*tau+.3),v)
                p=pant(s,2*a-pi/2,z,1.38+off+.59*sin(pi*u)*sin(pi*v)+.157*sin(7.73*u+v))
                return p
            pocket_detail(local,seat,'后袋    /    Patch',False,s)
        else:
            def cargo(u,v,off=0.):
                a=blend(.449,1.535,u)+.07*(.5-v)
                zlo=111.22+4.88*abs(u-.62)*1.48
                z=blend(zlo,160.36+1.02*cos(u*pi),v)
                swell=1.28+.258*sin(u*8.39+2.77*v)+1.49*sin(pi*u)*(.39+.61*sin(pi*v))
                return pant(s,a,z,swell+off)
            pocket_detail(local,cargo,'工具袋    /    Utility',True,s)
    def pocket_detail(par,fn,nm,tab,s):
        panel(nm,fn,pocketmat,par,43,44,1.11,s<0,.43)
        h=.193 if tab else .144
        panel(nm+' · 袋口',lambda u,v:fn(u,1-h+h*v,.74),beltmat,par,44,13,.936,s<0,.27)
        for zz in (1.-h,1.):
            tube('袋口嵌线    /    Lapped edge',along(46,lambda u:fn(u,zz,.84)),.311,denimedge,par,9,0)
        for j in (0,1):
            t=.031+.036*j
            def stitch(u,v):return fn(u,v,(.987 if v>1.-h else .23))
            pp=along(47,lambda v:stitch(t,1.-.022-v*(.948-j*.036)))
            pp+=along(49,lambda u:stitch(blend(t,1.-t,u),.03+j*.036))[1:]
            pp+=along(47,lambda v:stitch(1.-t,.03+j*.036+v*(.948-j*.036)))[1:]
            overlock('袋底双线    /    Topstitch',pp,.119,dyeLight if j==0 else dyeDark,par,1.376)
        for h0 in (1.-h+.028,.972):
            overlock('袋沿明线    /    Topstitch',along(55,lambda u:fn(.014+.972*u,h0,1.028)),.132,dyeLight,par,1.36)
        for u in (.03,.97):
            for dx in (-.013,.013):
                tube('套结    /    Tack',along(9,lambda v:fn(u+dx,.916+.07*v,.967)),.141,dyeLight,par,7,0)
    for side in (-1,1):bands(side)
    for isback in (0,1):
        def midline(k,shift=0):
            h=blend(160.,219.,k)
            t=pi*1.5 if isback else -pi/2
            return pant(1,t,h,.381)+V((shift,(-1 if isback else 1)*.141,0))
        tube('后裆    /    Rise' if isback else '前裆    /    Rise',along(68,midline),.42,beltmat,pantroot,n=10,k=0)
        overlock('内裆明线    /    Rise stitch',along(54,lambda u:midline(u,.93)),.121,dyeDark,pantroot,1.72)

    ct=bibgroup=group('07    胸兜与背带    /    BIB & BRACES',asset)
    bibroot=node('07    /    BIB',root)
    def waistP(t,v,off=0.):
        a=sin(t);b=cos(t)
        r=.88*sin(13*t+.16*sin(t*6))+.319*sin(t*24+v*.95)+.143*cos(41*t-.1)
        z=210.62+11.31*v+1.12*sin(t+.11)+.58*cos(3*t-1.21)-.87*sin(t*2.)
        w=34.81+3.11*(1.-v)+.647*r-.43*sin(pi*v)
        d=28.62+1.68*(1.-v)+.596*r+.271*sin(11*t+.97)
        x=riseX(z)+a*(w+off-4.83*abs(a)**7)*twill_axis(t,2.24)
        y=-1.41+b*(d+off)*twill_axis(t,2.24)
        return V((x,y,z))
    loops('腰封    /    Waistband',arange(0.,1.,12),208,waistP,beltmat,bibroot,inside=1.371)
    for v in (.026,.968):
        tube('腰缝    /    Edge piping',loop(214,lambda a:waistP(a,v,.041)),.368,denimedge,bibroot,n=9,k=0,closed=True)
        for f in (1.,-1.):
            q=(.181 if v<.5 else .821)+f*.051
            overlock('腰缝线    /    Twin stitch',loop(212,lambda a:waistP(a,q,.173)),.106,dyeLight if f>0 else dyeDark,bibroot,1.38,True)
    for t in (-2.764,-1.97,2.724,1.91,.68,-.68):
        def strap(u,v):
            a=t+.147*(u-.5)+.011*(v-.5)
            return waistP(a,v*1.224-.103,1.08+.62*sin(v*pi))
        panel('袢    /    Keeper',strap,denim,bibroot,11,27,.974,False,.187)
        for u in (.131,.878):
            overlock('袢线    /    Thread',along(28,lambda v:strap(u,v)+V((.12*sin(t),.12*cos(t),0))),.108,dyeLight,bibroot,1.19)
    def bibxyz(u,v,inc=0):
        w=24.22+7.83*(1.-v)**1.67
        baseZ=219.86+47.55*v
        z=baseZ+(1.42+.66*v)*u+.287*sin(3.61*u+v*.6)+.46*cos(7.23*u)*step(.6,.132,v)
        f=.58*g((u+.614+.046*sin(4.*v))/.12)-.419*g((u-.416+.068*cos(6*v))/.104)
        f+=.263*sin(7.441*u+.92*v)*sin(pi*v)+.24*sin(14*u-3.7*v)*g((v-.26)/.37)
        x=3.82-5.07*v+u*w-.144*sin(v*4.617+u)
        r=27.78-5.27*v+1.161*sin(v*pi)
        y=r*sqrt(1.-.635*u*u)+f
        y+=.53*g((v-.08)/.113)*sin(u*17+1.1)+.11*cos(u*24.9+.7*v)*v
        y+=1.33-2.27*step(.17,.0,v)
        n=norm((u*.764,1.,.104))
        return V((x,y,z))+n*inc
    panel('胸前整片    /    Bib',lambda u,v:bibxyz(u*2.-1.,v),denim,bibroot,84,71,1.102,False,.233)
    for side in (-1,1):
        tube('胸兜滚边    /    Binding',along(61,lambda v:bibxyz(.997*side,v,.084)),.476,denimedge,bibroot,9,0)
        for f in (.958,.902):
            overlock('胸兜明线    /    Twin stitch',along(63,lambda v:bibxyz(side*f,v,.263)),.112,dyeLight if f>.95 else dyeDark,bibroot,1.4)
        n=norm((side*.574,.94,.06))
        for i,v in enumerate((.223,.516)):
            p=bibxyz(.923*side,v,.41)
            peg('排扣    /    Rivet',p+n*.141,n,2.488 if i==0 else 1.647,1.14,patina,bibroot,.235,n=48)
            peg('排扣    /    Stud',p+n*.681,n,2.08 if i==0 else 1.273,1.,bronze,bibroot,.321,n=43)
            if i==0:cycle('滚花    /    Lip',p+n*1.151,n,1.624,.157,brassy,bibroot,41,8)
    tube('胸袢上口    /    Edge',along(67,lambda u:bibxyz(2*u-1.,1.,.103)),.36,beltmat,bibroot,8,0)
    for v in (.946,.973):
        overlock('胸袢封口    /    Stitch',along(67,lambda u:bibxyz(u*2.-1.,v,.192)),.111,dyeLight,bibroot,1.379)
    def bibpocket(u,v,off=0):
        l=2*u-1
        width=.552+.077*v
        start=.112+.111*abs(l)**1.91
        t=blend(start,.823,v)
        inc=1.24+.553*sin(v*pi)*sin(pi*u)+.238*cos(7.35*u+.94*v)
        return bibxyz(l*width,t,inc+off)
    pocket_detail(bibroot,bibpocket,'胸袋    /    Bib pocket',False,1)
    # Back panel under the crossed suspenders.
    def rump(u,v,off=0.):
        w=33.41-15.54*v
        x=3.71-v*3.03+u*w
        y=-1.42-(28.32-1.591*v)*sqrt(1.-.771*u*u*(1.-v*.59))
        z=219.5+v*32.56-5.88*u*u*v+.734*u+.13*sin(7*u+.9*v)
        y+=1.78*step(231.,252.,z)*(1.-.29*u*u)
        # Tuck both cloth ends into the waist and keep its topstitch continuous.
        y+=(3.256+1.53*abs(u)**1.9)*step(227.86,218.55,z)
        x-=u*1.81*step(232.,218.,z)
        z-=2.48*step(227.,218.,z)
        return V((x,y-.549-.18*cos(12*u+3*v),z))+norm((.837*u,-1.,.093))*off
    panel('后腰    /    Back yoke',lambda u,v:rump(u*2-1,v),denim,bibroot,64,39,1.31,True,.317)
    for side in (-1,1):
        tube('背片滚边    /    Piping',along(41,lambda v:rump(.9998*side,v,.126)),.37,denimedge,bibroot,8,0)
        overlock('背片线    /    Thread',along(41,lambda v:rump(.93*side,v,.176)),.116,dyeLight,bibroot,1.48)
    for v in (.95,.993):
        overlock('背片压线    /    Thread',along(54,lambda u:rump(u*2.-1.,v,.166)),.109,dyeDark,bibroot,1.47)
    # Brass overall rigging. Shoulder straps, button shanks and bent wire bails can be edited separately.
    def suspend(s):
        lab='L' if s>0 else 'R'
        p=bibxyz(.726*s,.851,.214)
        col=node('背带    /    '+lab,bibroot)
        mounting=node('扣座    /    '+lab,col,p,(-6.45,-5.43,22.24*s),4)
        mat=local_matrix(mounting)
        def local(x,y,z):return V(mat@np.array((x,y,z))+.0)+p
        # Pressed domed button and wire keeper, with a fine rolled outer edge.
        def revolve(nm,specs,ma):
            rings(nm,[loop(66,lambda a:(r*sin(a),d,r*cos(a))) for d,r in specs],ma,mounting)
        revolve('钮脚    /    Shank',[(-.733,3.32),(.17,3.67),(.47,3.65),(.58,2.53),(2.32,2.38)],patina)
        revolve('钮帽    /    Gold cap',[(1.522,2.67),(1.842,3.44),(2.122,3.759),(2.437,3.946),(2.894,3.901),(3.081,3.632),(3.21,3.299),(3.2,2.76),(3.052,2.604),(2.98,2.31)],bronze)
        cycle('外倒角    /    Rim',(0,3.172,0),Y,3.28,.327,brassy,mounting,n=59,m=10)
        cycle('冲压纹    /    Centre',(0,3.071,0),Y,2.57,.162,patina,mounting,n=62,m=8)
        revolve('凸面    /    Boss',[(3.061,2.54),(3.23,2.47),(3.54,2.31),(3.78,1.92),(3.982,1.51),(4.053,.99),(4.092,.16)],buff)
        for i in range(29):
            a=i*tau/29
            path=[(r*sin(t),d,r*cos(t)) for t,r,d in ((a,3.939,2.47),(a+.063,3.937,2.679),(a+.1,3.891,2.807))]
            tube('滚花    /    Knurl',path,.044,brassy,mounting,n=5,k=2)
        bent=[(-7.41,2.,11.64),(7.41,2.,11.64),(8.017,2.,11.46),(8.31,2.,10.93),(8.32,1.916,7.43),(8.06,1.92,6.83),(7.56,1.94,6.65),(5.47,1.97,6.59),(4.98,1.97,6.32),(4.773,1.83,5.979),(4.64,1.621,4.23),(4.46,1.52,3.68),(3.824,1.37,3.213),(2.737,1.161,2.97),(2.49,1.14,1.93),(2.82,1.18,-1.47),(1.94,1.19,-2.94),(0,1.2,-3.432)]
        path=bent+[(-x,y,z) for x,y,z in bent[-2:1:-1]]
        # Keep straight links straight, avoiding Catmull-Rom overshoot on the square corners.
        def bail(coords,depth,ma,nm):
            ring=[]
            for i,a in enumerate(coords):
                prev=V(coords[i-1]);a=V(a);nxt=V(coords[(i+1)%len(coords)])
                a1=a+norm(prev-a)*min(.37,(prev-a).length*.33)
                a2=a+norm(nxt-a)*min(.37,(nxt-a).length*.33)
                ring.extend([a1.lerp(a,t).lerp(a.lerp(a2,t),t) for t in (.0,.22,.553,.8,1.)])
            tube(nm,ring,depth,ma,mounting,n=13,k=0,closed=True,up=Y)
        bail(path,.527,bronze,'葫芦扣    /    Bent loop')
        bail([(-7.19,2.818,15.84),(7.23,2.818,15.84),(7.996,2.577,15.58),(8.26,1.984,15.36),(8.26,.043,12.66),(7.812,-.321,12.28),(-7.83,-.321,12.28),(-8.26,.043,12.66),(-8.26,1.984,15.36),(-7.996,2.577,15.58)],.534,brassy,'调节扣    /    Slider')
        # A turned end beneath the slider.
        def turn(t):
            a=pi*(1.-t)
            return V((0,1.96+.916*cos(a),11.58-sin(a)*.98))
        ribbons=[]
        for n0 in range(14):
            a=pi*(1.-n0/13)
            q=turn(n0/13)
            ribbons.append(loop(24,lambda a1:q+V((6.86*sp(cos(a1),.34),.432*sp(sin(a1),.34)*cos(a),-.432*sp(sin(a1),.34)*sin(a)))))
        rings('穿扣    /    Loop',ribbons,beltmat,mounting)
        # Centre line of the strap from chest to the opposite side of the back.
        ss=s*17.36-2.
        path=[local(0,2.82,11.54),local(0,2.31,13.14),local(0,1.835,15.86),local(0,.963,17.24),
           V((ss,16.76,281.18+2.61*s)),V((ss-.416,12.46,286.71+2.31*s)),V((ss-.69,7.11,289.87+2.49*s)),
           V((ss-.3,1.27,291.57+2.67*s)),V((ss,-6.72,290.73+2.27*s)),V((ss,-13.66,288.1+2.04*s)),
           V((ss,-18.08,282.85+1.96*s)),V((ss-.28*s,-20.57,276.51+1.477*s)),V((s*12.31-1.61,-22.68,268.7+.42*s)),
           V((6.09*s-.2,-24.44-(1.67 if s<0 else 0.),262.43)),V((1.-2.411*s,-27.19-(1.84 if s<0 else 0.),252.61)),
           V((1.5-11.36*s,-29.61,239.43)),V((3.-16.81*s,-27.16,231.43)),V((3.53-23.16*s,-21.26,215.13))]
        pts=track(path,7)
        def basis1(j):
            tangent=norm(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)])
            side=blend(V(mat[:,0]),X,step(11.,41.,j))
            if j>74:
                a=step(74.,101.,j)
                side=norm((1.,-.235*s*a,-.638*s*a))
            x,n=basis(tangent,side)
            return x,n
        def strap(j,u,w=0):
            x,n=basis1(j)
            halfwidth=6.74+.487*step(13.,39.,j)
            thick=.097*cos(j*.318)*cos(u*.71)+.18*sin(6.23*u)*g((j-26.)/22.)-.371*u*u
            p=pts[j]+x*(u*halfwidth)+n*(w+thick)
            if j>=67:
                # Conform the strap across the back to the outer shirt contour.
                z=p.z-.113*(p.x-minishift(p.z))
                z0=clamp(z,201.,290.5)
                w0,d0,cy=teecut(z0)
                cos_back=sqrt(max(.01,1.-((p.x-minishift(z0))/w0)**2))
                surface=cy-d0*cos_back
                k=step(283.,269.,p.z)*step(248.5,256.4,p.z)
                cross=step(278.,263.,p.z)*step(246.,253.,p.z)
                fit=surface-1.29-(1.846*cross if s<0 else 0.)-w-.182*cos(3.*u+j*.12)
                p.y=blend(p.y,fit,.89*k)
                if p.z<255.:
                    # Track the curved yoke at the width and elevation of each stitch.
                    qz=clamp((p.z-219.5)/32.56)
                    for _ in range(3):
                        qx=clamp((p.x-3.71+3.03*qz)/(33.41-15.54*qz),-1.,1.)
                        qz=clamp((p.z-219.5-.734*qx-.13*sin(7*qx+.9*qz))/(32.56-5.88*qx*qx))
                    backy=rump(qx,qz).y
                    seamline=backy-1.12-w+.06*cos(u*5.24+j*.133)+2.33*step(225.,217.,p.z)
                    p.y=blend(p.y,seamline,step(255.,246.5,p.z))
            return p
        rows=[]
        for j in range(len(pts)):
            rows.append(loop(20,lambda a:strap(j,sp(cos(a),.329),.812*sp(sin(a),.58))))
        rings(lab+'    /    斜跨背带',rows,beltmat,col)
        for side in (1,-1):
            tube('背带包边    /    Bound edge',[strap(j,side*.97,.2) for j in range(len(pts))],.34,denimedge,col,8,0)
            for k in (0,1):
                pp=[strap(j,side*(.824-.141*k),.854) for j in range(len(pts))]
                overlock('背带缝线    /    Stitch',pp,.106,dyeLight if k==0 else dyeDark,col,1.352)
        for j in (21,23,106):
            overlock('加固    /    Reinforcement',along(19,lambda v:strap(j,1.72*(v-.5),.875)),.134,dyeDark,col,1.085)
    for side in (-1,1):suspend(side)


    # Rounded yellow trainers. A two-part outsole and the stitched upper remain editable.
    ct=shoes=group('08    柠檬鞋    /    LEMON TRAINERS',asset)
    gum=material('鞋底    /    Wheat gum','cb8a24',.694,spec=.234)
    solemat=material('鞋底    /    Moulded rubber','ebb936',.514,spec=.249)
    solelip=material('鞋底    /    Honey rim','dd9f24',.52,spec=.229)
    leather=material('鞋面    /    Lemon','f4c52e',.381,coat=.119,spec=.314)
    capleather=material('鞋头    /    Custard','f2c123',.34,coat=.136,spec=.303)
    soletrim=material('鞋面    /    Piping','e6ae36',.46,coat=.067,spec=.335)
    solethread=material('鞋线    /    Stitch','ffda69',.695,spec=.271)
    solecrease=material('鞋缝    /    Fold','a76a1c',.731,spec=.159)
    solefoot=material('鞋垫    /    Sockliner','8e5c19',.871)

    darkmats.append(solefoot)
    for mat in (solemat,leather,capleather,gum,solelip):
        tree=mat.node_tree;nd=tree.nodes;link=tree.links.new
        vec=nd.new('ShaderNodeTexCoord');noi=nd.new('ShaderNodeTexNoise')
        noi.inputs['Scale'].default_value=1221.;noi.inputs['Detail'].default_value=1.9
        link(vec.outputs['Object'],noi.inputs[0])
        bump=nd.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.000177
        bump.inputs['Strength'].default_value=.101 if mat==capleather else .182
        link(noi.outputs[0],bump.inputs['Height']);link(bump.outputs['Normal'],nd.get('Principled BSDF').inputs['Normal'])
    def trainer(s):
        label='L' if s==1 else 'R'
        atan=(8.24 if s==1 else -2.47)
        foot=node(label+'    /    Sneaker',root,(-2.53+s*31.64,2.36+s*.227,0),(0,0,atan),12.)
        def edge(t,z,shrink=0):
            a,b=sin(t),cos(t)
            k=twill_axis(t,2.414)
            d=b*k*(50.49-shrink)
            w=26.78+2.38*b-.94*g((b+.43)/.34)-shrink
            x=s*(a*w*k-.673*(b+.15))
            lift=(1.6*step(.21,1.,b)**2+1.009*g((b+.08)/.32)*step(.36,.983,abs(a))+.73*step(-.71,-.99,b))*(1.-.94*step(.1,12.,z))
            z+=lift+.147*cos(2*t)*step(6.,13.,z)
            return V((x,d,z))
        def layer(nm,settings,ma):
            return rings(nm,[loop(128,lambda t:edge(t,h,b)) for h,b in settings],ma,foot)
        layer('防滑底    /    Outsole',[(.631,3.14),(.819,2.273),(1.071,1.53),(1.64,.93),(2.51,.453),(3.42,.369)],gum)
        for j,d in enumerate(arange(-42.21,41.33,14)):
            width=(17.+7.9*(1.-(abs(d)/47.)**2))*(1.039 if d>0 else .937)
            for side in (-1,1):
                x=side*(width*.468+1.17)
                z=.76+1.17*step(20.,46.,d)+.387*step(-31.,-46.,d)
                box('人字底纹    /    Tread',(x,d,z),(width*.863,3.84,1.52),.442,gum,foot,(0,0,-side*8))
        layer('鞋底    /    Midsole',[(2.74,.99),(3.15,.197),(4.127,-.39),(5.118,-.638),(7.642,-.721),(11.995,-.561),(13.104,-.24),(13.69,.183),(13.797,.954),(13.51,1.77)],solemat)
        for z,p,r,ma in [(3.26,.047,.236,solelip),(6.27,-.665,.136,solelip),(13.41,.015,.281,soletrim),(13.88,1.18,.246,solecrease)]:
            tube('围条    /    Foxing',loop(122,lambda t:edge(t,z,p)),r,ma,foot,10,0,True)
        # The padded vamp rises to an elastic tongue, leaving an uninterrupted round toe.
        pf=Profile([(12.56,26.84,48.47,-.47),(14.,26.33,47.36,-.76),(18.,25.48,46.42,-1.43),
          (22.,24.58,44.49,-2.48),(25.,23.19,41.83,-4.66),(28.,21.6,37.43,-7.69),(31.,19.34,31.41,-12.),
          (35.,17.65,26.18,-16.48),(41.,17.29,24.78,-17.43),(44.2,17.44,24.,-17.94),(46.1,16.,22.67,-17.46)])
        def upper(t,z,dz=0):
            w,l,cy=pf(z)
            a,b=sin(t),cos(t)
            k=twill_axis(t,2.288+step(43.,23.,z)*.23)
            x=s*(a*k*(w+1.98*b-.726*g((b+.13)/.32)+dz)-.67*(b+.14))
            return V((x,cy+b*k*(l+dz),z+.384*cos(3*t)*step(20.,36.,z)))
        loops('鞋帮    /    Upper',arange(12.61,46.1,64),120,upper,leather,foot,inside=1.)
        def cap(u,v,off=0):
            theta=(u-.5)*2.
            top=27.35-.09*theta**4
            z=blend(13.33,top,v)
            return upper(theta*(.916+.053*v),z,.481+off+.136*sin(v*pi))
        panel('弧形鞋头    /    Round shell',cap,capleather,foot,72,37,.583,s<0,.18)
        def outline(f,inc=.0):
            if f<.28:return cap(0,f/.28,inc)
            if f<.72:return cap((f-.28)/.44,1.,inc)
            return cap(1.,(1.-f)/.28,inc)
        tube('鞋头嵌线    /    Bound cap',along(128,lambda t:outline(t,.028)),.233,solelip,foot,9,0)
        overlock('鞋头明线    /    Stitch',along(88,lambda t:cap(.031+.938*t,.931,.093)),.099,solethread,foot,1.221)
        for a in (-1,1):
            tube('分区嵌线    /    Quarter panel',along(46,lambda t:upper(a*(1.631+1.063*t),13.68+t*19.27,.176)),.376,soletrim,foot,8,0)
            overlock('后跟线迹    /    Stitch',along(44,lambda t:upper(a*(1.606+1.063*t),13.98+t*19.27,.216)),.083,solethread,foot,1.278)
        for j in range(2):
            def upperstrap(u,v,d=1.):
                z=27.19+j*4.36+v*4.6-1.14*(2*u-1)**2
                return upper((2*u-1)*(.748+j*.077),z,d+.327*sin(v*pi))
            panel('松紧带    /    Strap',upperstrap,leather,foot,54,11,.918,s<0,.225)
            for f in (.047,.953):
                tube('鞋面包边    /    Binding',along(54,lambda u:upperstrap(u,f,1.039)),.334,soletrim,foot,9,0)
        # The collar and ankle are covered in this pose.
        tube('鞋口    /    Footbed',loop(96,lambda t:upper(t,45.1)),1.36,soletrim,foot,11,0,True)
        rings('鞋底内衬    /    Lining',[loop(56,lambda a:upper(a,h,-1.08)) for h in (40.,42.)],solefoot,foot)
    for side in (-1,1):trainer(side)

    root.scale=tuple(a/U for a in piece.d.get('garment_scale',(1.,1.,1.)))
