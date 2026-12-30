from pigment import *
from math import pi
# Skin is painted in head space before deformation. The layer follows all keys.
def cheeks(p,o,sw):
    x,y,z=coords(o).T
    a=abs(x);front=unit((-y-9)/25)
    pal=sw['skin']
    base,chin,rose,nose,temple,lip,shade=map(rgb,pal)
    def f(dx,dz,w,h):return np.exp(-np.minimum(52,(dx/w)**2+(dz/h)**2))
    heat=sw.get('heat',1.)
    sn=sw.get('nose',(1.,25.47))
    c=tint(base,chin,.62*f(x,z-11,40,12.87)*front)
    c=tint(c,temple,.284*front*f(a-32,z-46,.84*21,17))
    c=tint(c,rose,front*heat*(.68*f(a-30,z-23.33,16.43,6.295)+.184*f(a-29,z-25.,22,10.4)+.117*f(x,z-25,19,7)))
    c=tint(c,nose,front*(.784*f(x-sn[0],z-sn[1]+.77,6.45,4.98)+.113*f(x-sn[0],z-sn[1],11.,7.12)))
    c=tint(c,lip,front*.285*f(x-sn[0],z-sn[1]+3.55,5.73,2.16))
    c=tint(c,temple,.165*f(a-3,z-33.7,4.62,8.14)*front)
    for side,(cx,w,ix,iz,ir,up,s,ar,dip) in sw['eyes'].items():
        xx=(x-cx)/w*side;u=np.maximum(0.,1.-xx**2)
        hi=up+s*xx+u**.8*(ar+.13*xx)
        lo=up+s*xx-u**.498*(dip-.32*xx-.91*xx*xx)
        from face_curves import shaded_edges
        hi,lo=shaded_edges(sw,side,xx,hi,lo)
        near=front*unit((1.29-abs(xx))/.34)
        c=tint(c,temple,near*(.68*f(z-hi+1.56,xx,7.53,1.83)+.558*f(z-lo+.34,xx,3.6,1.36)))
        c=tint(c,shade,near*sw.get('shadow',1.)*(.762*f(z-hi+.26,xx,2.457,1.7)+.642*f(z-lo+.12,xx,1.93,1.67)+.42*f(z-lo,xx,5.035,1.14)))
        c=tint(c,rose,.086*near*f(z-lo+2.7,xx,2.32,1.22))
    mouth=sw.get('lipline')
    if mouth:
        mx,mw,lf=mouth
        dz=z-lf(x)
        c=tint(c,lip,front*.677*f(x-mx,dz,mw*.97,.813))
        c=tint(c,rose,front*.213*f(x-mx,dz+.657,mw,.94))
    c=c*(1.+.00385*(np.sin(x*4.8+np.cos(3.1*z))*np.cos(z*6.6))+ .003*np.cos(4.4*x+6*z))[:,None]
    layer(o,c,'Warmth')
    ma=p.wash('01   面部  ·  鼻尖与双颊',pal[0],'skin','body','Warmth',rough=.62,spec=.184,sss=.102)
    principled(ma).inputs['Subsurface Scale'].default_value=.00158
    return ma
def face_colour(p,o,slot,ix,label,orig,j,sw):
    if label.startswith("Face •") or label=='Lid':
        if j==0:return cheeks(p,o,sw)
        return ('01   雀斑',sw['spots'],'skin',dict(spec=.114,sss=.022))
    if label.startswith('Nostril'):return ('01   鼻翼',sw.get('cavity','873D2C'),'lid')
    if label.startswith(('Smile','Lip','Dimple')):return ('01   唇线',sw.get('lips','923529'),'lip')
    if label.startswith('Ear'):return ('01   耳廓',sw.get('ear','ec9879'),'skin',dict(sss=.13,rough=.644))
    if label.startswith('Neck'):return ('01   颈部',sw.get('neck',sw['skin'][0]),'skin',dict(sss=.07))
    if label=='Iris':
        x,y,z=coords(o).T;k=1 if x.mean()>0 else -1
        _,_,cx,cz,r,*_=sw['eyes'][k]
        u,v=(x-cx)/r,(z-cz)/r
        a=np.arctan2(u,v)
        t=np.hypot(u,v)
        lit=.08+.73*unit((-v+.02)*1.026)
        # fine radial striae vary in phase and length
        ray=.149*np.sin(a*43.12+t*7.8+.62*np.sin(a*7.1))+.081*np.cos(79*a-2.28*t)+.065*np.sin(106*a+3.8*t)
        edge=unit((1.-t)/.134)*unit((t-.611)/.213)
        c=tint(rgb(sw.get('limbal','2d150e')),rgb(sw.get('amber','99501e')),edge*(lit+ray))
        layer(o,c,'Amber')
        return p.wash('02   琥珀虹膜',sw.get('amber','99501e'),'iris','iris','Amber',spec=.123,coat=.043,rough=.344)
    if label=='Sclera':
        x,y,z=coords(o).T;k=1 if x.mean()>0 else -1
        cx,w,ix,iz,ir,up,s,ar,dip=sw['eyes'][k]
        xx=(x-cx)/w*k;u=np.maximum(0.,1.-xx**2)
        hi=up+s*xx+u**.8*(ar+.13*xx)
        lo=up+s*xx-u**.488*(dip-.32*xx-.91*xx*xx)
        from face_curves import shaded_edges
        hi,lo=shaded_edges(sw,k,xx,hi,lo)
        w=sw.get('sclera_shade',1.)*(.465*unit((5.+z-hi)/5.)+.236*unit((1.78-(z-lo))/1.8)+.23*abs(xx)**5)
        layer(o,tint(rgb('fff8f5'),rgb('bf8281'),w),'Sclera')
        return p.wash('02   眼白','fff8f5','sclera','white','Sclera',spec=.186,coat=.045,rough=.464)
    if label=='Waterline':return ('02   眼缘',sw.get('waterline','83493b'),'lid')
    if label=='Pin glint':return ('02   瞳光','fff6e5','glint')
    if label=='Limbal line':return ('02   虹膜外环',sw.get('limbal','2d150e'),'iris')
    if label=='Pupil':return ('02   瞳孔','130909','pupil',dict(coat=.061,spec=.115,rough=.234))
    if label in ('Upper arc','Outer lashes'):return ('02   睫毛','290e12','lid')
    if label in ('Tilted brow','Brow filaments'):
        if label=='Tilted brow':return ('03   眉形',sw['brows'][0],'brow')
        return ('03   细眉',sw['brows'][1],'hair')
    return False
def colour_locks(ob,sections,title,no,sw):
    # A lengthwise colour profile is edited per lock rather than per object.
    if not ob or not sections:return
    rng=sample(title,no*123)
    base,root,tip=map(rgb,sw['tress'][:3])
    boost=sw.get('bounce',1.)
    out=[]
    for j,arr in enumerate(sections):
        n,k,_=np.shape(arr)
        t=np.linspace(0,1,n)[:,None]
        a=2*pi*np.arange(k)[None,:]/k
        # Keep long veins running WITH the groom even where it bends back upon itself.
        vein=.065*np.sin(a*5+t*.98+j)+.113*np.cos(a*7.-t*.68+1.17*j)
        vein+=.091*np.cos(a*9+t*1.58)+.091*np.sin(a*13+t*.78+3.66)
        tail=unit((t-.12)/.945)
        gloss=.24*np.cos(2.7*t+1.34*j+no)+.34
        grain=rng.normal(0,.112,(1,k))
        fade=.61*unit(1.-t/.245)
        if 'root' in title.lower() or 'core' in title.lower():fade=.38+fade*.65
        m=tint(base,root,fade)
        m=tint(m,tip,(.286*tail+.178*gloss)*boost)
        value=rng.uniform(.76,1.235) if k>12 else rng.uniform(.767,1.427)
        c=m*np.maximum(.53,(1.+vein+grain))[:,:,None]*value
        out.append(c.reshape(-1,3))
    layer(ob,np.concatenate(out),'Root to tip','BYTE_COLOR')
def hair_colour(p,o,slot,ix,label,orig,j,sw):
    if o.type=='MESH' and o.data.color_attributes.get('Root to tip'):
        return p.wash('04   发束  ·  根梢渐色',sw['tress'][0],'hair','hair','Root to tip',spec=.264,rough=.48,sheen=.036)
    if o.type=='CURVE' and ('filament' in label.lower() or 'flyaway' in label.lower() or 'curl' in label.lower()):
        colors=sw['threads']
        mats=[p.mat('04   单丝  ·  '+a,c,'hair',role='hair',spec=.274,rough=.46) for a,c in zip(('暗','中','浅','亮'),colors)]
        rng=sample(label,85)
        slot.material=mats[0]
        for mat in mats[1:]:o.data.materials.append(mat)
        rr=rng.choice(4,size=len(o.data.splines),p=(.205,.319,.363,.113))
        for a,i in zip(o.data.splines,rr):a.material_index=int(i)
        return None
    return ('04   胎发底',sw['tress'][1],'hair',dict(spec=.168))
def colour_pass(b,sw,dress,extra=None):
    sw=sw.copy()
    sw['eyes']=b.user['gaze'];sw['nose']=b.user['nose'][:2]
    sw['eye_knots']=b.user.get('eye_knots',{})
    sw['sclera_shade']=b.user.get('sclera_shade',1.)
    mx,mz,mw,mr,ma,md=b.user['lip']
    def line(x):
        u=np.clip((x-mx)/mw,-1.62,1.62)
        return mz+mr*u*u+ma*u+md*u**3
    sw['lipline']=(mx,mw,line)
    def shade(p,o,slot,i,n,m,j):
        if extra:
            mat=extra(p,o,slot,i,n,m,j)
            if mat is not False:return mat
        if i in (1,2,3,4):return face_colour(p,o,slot,i,n,m,j,sw)
        if m in ('hair','silk'):return hair_colour(p,o,slot,i,n,m,j,sw)
        return dress(p,o,i,n,m)
    return visit(b,shade)
