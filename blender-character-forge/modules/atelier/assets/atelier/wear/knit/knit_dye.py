from complexion import *
from textile import pattern,twill,scuff
def dress(p,o,i,n,m):
    if i==9:
        if m=='metal':return ('05   眼镜  ·  黄铜铰链','c78636','brass',dict(rough=.287))
        if m=='trim':return ('05   眼镜  ·  钉头','efbe7a','brass',dict(rough=.261))
        if m=='welt':return ('05   眼镜  ·  鼻托','9b602f','enamel',dict(rough=.213))
        if m=='rib':return ('05   眼镜  ·  镜圈','231915','enamel',dict(rough=.161))
        return tortoise(p)
    if i==18:
        if m=='rubber':
            return scuff(p.mat('07   鞋底  ·  深棕齿底','3e332f','gum'),.341,'a88767',2.31)
        if 'needle' in n: return ('07   沿条  ·  蜡线','edb466','cord')
        if m=='trim':return ('07   沿条  ·  嵌线','7d543b','leather')
        return ('07   沿条  ·  牛皮','4d2819','leather')
    if i==19:
        if 'Laces' in n:
            if m=='trim':return ('08   鞋带  ·  棉股','ae7143','cord')
            if m=='fold':return ('08   鞋带  ·  尾箍','42241e','leather')
            return ('08   鞋带  ·  褐棕','865540','cord')
        if 'Eyelet' in n:
            if m=='rim':return ('09   铜扣眼  ·  内衬','281612','suede')
            if m=='trim':return ('09   铜扣眼  ·  翻边','efae63','brass')
            return ('09   铜扣眼  ·  古铜','a3682b','brass')
        if m=='trim':return ('10   皮鞋  ·  棕色车线','c48456','cord')
        if m=='rib':return ('10   皮鞋  ·  压边','221519','leather')
        if n in ('Boot | last','Toecap | buffed'):
            x,y,z=coords(o).T
            t=.06*sample(n,328).random(len(x))
            t+=.53*unit((-y-19.)/26.)*np.exp(-((z-27.)/8.11)**2)
            t+=.21*np.exp(-((z-51.+x*.36)/12.)**2)
            ma=washout(p,o,'10   皮鞋  ·  油蜡皮','301e1c','715044',t,'leather',rough=.457)
            return patina(o,ma,'toe',.198,'d99c70')
        if m=='cloth':return ('10   皮鞋  ·  鞋舌','36231d','leather')
        return scuff(p.mat('10   皮鞋  ·  皮革','301d1a','leather',rough=.447),.391,'d1946e',1.911)

    if i==26:
        if m=='rib':return ('11   灯芯绒  ·  浅绒','55433f','cotton')
        return ('11   灯芯绒  ·  深绒','241e1d','wool')
    if i==20:
        if n=='Cords | whole cut':
            buf=np.empty(len(o.data.vertices)*3,dtype=np.float32)
            o.data.attributes['Weft'].data.foreach_get('vector',buf)
            w,a,z=buf.reshape(-1,3).T
            q=sample(n,641).uniform(-.094,.107,len(w))
            t=np.clip((w*.92+.134)**1.4*.62+.13*q+.022*np.cos(a*72.+z*1.43)+.041*np.sin(a*7.-z*.135),0.,1.)
            t+=.084*np.sin(9.34*a)*np.exp(-((z-54.)/24.)**2)+.053*np.exp(-((z-133.)/31.)**2)
            return marled(washout(p,o,'11   灯芯绒  ·  深栗色绒条','211c1b','433836',t,'wool',sheen=.089,rough=.841,spec=.153),'151313','332d2b',1.971,.466)
        if m=='trim':return ('11   灯芯绒  ·  车线','65514d','cord')
        if m=='rim':return ('11   灯芯绒  ·  袋口','180f0d','suede')
        return ('11   灯芯绒  ·  压边','2a2022','jersey')
    if i in (10,14) and n.startswith(('Nut','Oak')):
        if m=='trim':return ('12   扣眼  ·  缝线','b08a60' if i==10 else '925827','cord')
        if m=='rim':return ('12   扣眼  ·  里侧','1a0e0c','suede')
        if m=='rib':return ('12   扣眼  ·  内缘','91643a' if i==10 else '2b1b1a','leather')
        if i==10:return ('12   衬衣  ·  浅扣','b88754','enamel',dict(rough=.271))
        if m=='welt':return ('12   果实扣  ·  扣面','392625','enamel',dict(rough=.397))
        return ('12   果实扣  ·  压圈','2d211f','enamel',dict(rough=.279))
    if i==10:
        if m=='trim':return ('13   衬衣  ·  车线','bf966e','cord')
        if m=='rib' or not n.startswith("Check"):return ('13   衬衣  ·  包边','735541','cotton')
        x,y,z=coords(o).T
        if n.startswith('Check | points'):
            u=(x*.737+(z-322)*.653)*.123
            v=(-x*.664+(z-322)*.77+.16*y)*.124
        else:
            u=(x+.128*y+.857*np.sin(.061*z))/8.113
            v=(z+.034*x+.121*np.sin(.263*x))/8.917
        return pattern(p,o,'13   衬衣  ·  栗色细格',('d9ba97','967456','493329'),(u,v),tw=.382)
    if i in (11,12,13,25):
        if i==25:return ('15   针织  ·  毛羽','ebad6a' if m=='rib' else 'a25f1e','mohair')
        if m=='welt':return marled(p.mat('14   开衫  ·  纱线','d78a38','cord',sheen=.123),'a05d22','e2a24e',1.747,.321)
        if m=='rib':return marled(p.mat('14   开衫  ·  罗纹','b97029','jersey',sheen=.108),'8f4d19','dc8b35',1.427,.327)
        if m=='trim':return ('14   开衫  ·  线迹','e69b41','wool')
        if m=='fold':return ('14   开衫  ·  拼片暗边','92501b','jersey')
        return marled(p.mat('14   开衫  ·  姜黄底','af641e','wool',sheen=.127),'834117','d38536',1.417,.41)
    if i==15:return ('15   腕  ·  肤色','eead8d','skin',dict(sss=.074,rough=.574))
    if i==16 or i==21:
        if m=='metal':return ('16   书包  ·  黄铜扣','d29446','brass',dict(rough=.28))
        if m=='trim':return ('16   书包  ·  蜡线','ce8651','cord')
        if m=='welt':return ('16   书包  ·  油边','824221','leather')
        if m=='rib':return ('16   书包  ·  包边','3d1b11','leather')
        if m=='rim':return ('16   书包  ·  内层','2c1715','suede')
        if i==21:ma=p.mat('16   书包  ·  肩带','54281a','leather',rough=.517)
        elif m=='fold':ma=p.mat('16   书包  ·  侧皮','632b19','leather',rough=.451)
        else:ma=p.mat('16   书包  ·  手染植鞣皮','6f3522','leather',rough=.483)
        if not ma.get('Used'):
            ma['Used']=1
            nodes={q.label:q for q in ma.node_tree.nodes}
            nodes['表面细纹'].inputs['Scale'].default_value=2.117
            nodes['斑驳与绒面'].inputs[0].default_value=.316
            nodes['微表面'].inputs['Distance'].default_value=.000646
            low,high=('341616','5d3124') if i==21 else ('3e1e18','713e2e') if m=='fold' else ('452219','804132')
            for item,col,q in zip(nodes['固有色  /  纤维深浅'].color_ramp.elements,[low,high],[.287,.701]):
                item.color=(*rgb(col),1.);item.position=q
        if i==16 and m=='cloth':return patina(o,ma,'flap',.16,'d5986f')
        return scuff(ma,.293,'cb8052',1.176)
    if i==17:
        if m=='metal':
            if 'Pencil' in n:return ('17   铅笔  ·  银色笔箍','ccccce','steel')
            return ('17   记事本  ·  黑铁圈','302d2e','steel',dict(rough=.213))
        if m=='fold':return ('17   记事本  ·  封面','281c1a','leather')
        if m=='welt':return ('17   铅笔  ·  蜜黄色木杆','f1a13b','enamel',dict(rough=.371))
        if m=='rib':return ('17   记事本  ·  横线','af886c','cotton')
        if m=='rubber':return ('17   铅笔  ·  粉色橡皮','d36b52','gum')
        if m=='rim':return ('17   记事本  ·  孔内','150f0e','cotton')
        return ('17   记事本  ·  米白纸','efd6af','cotton',dict(sheen=.027))
    return False
def tortoise(p):
    ma=p.mat('05   眼镜  ·  玳瑁醋酸纤维','312122','enamel',rough=.218,coat=.503,spec=.396)
    if ma.get('Shell'):return ma
    ma['Shell']=True
    gr=ma.node_tree;P=principled(ma);ln=gr.links.new
    def node(k,x,y,s):
        g=gr.nodes.new('ShaderNode'+k);g.label=s;g.location=x,y;return g
    tex=node('TexCoord',-1052,483,'镜架局部')
    s=node('VectorMath',-820,418,'片状纹');s.operation='MULTIPLY'
    ln(tex.outputs['Object'],s.inputs[0]);s.inputs[1].default_value=(.79,.581,.98)
    n=node('TexNoise',-589,428,'琥珀斑块');ln(s.outputs[0],n.inputs['Vector'])
    n.inputs['Scale'].default_value=.256;n.inputs['Detail'].default_value=1.163;n.inputs['Roughness'].default_value=.434
    c=node('ValToRGB',-353,477,'醋酸板材');r=c.color_ramp;r.interpolation='EASE'
    r.elements.remove(r.elements[1])
    for j,(t,h) in enumerate([(.26,'0b0909'),(.49,'180f0c'),(.542,'331711'),(.609,'a3491a'),(.686,'dc842c'),(.759,'51200f')]):
        e=r.elements.new(t) if j else r.elements[0]
        e.color=(*rgb(h),1.);e.position=t
    ln(n.outputs[0],c.inputs[0]);ln(c.outputs[0],P.inputs['Base Color'])
    return ma
def marled(ma,low,high,fr,bump):
    if ma.get('Tweedy'):return ma
    ma['Tweedy']=1
    g=ma.node_tree;ln=g.links.new
    by={q.label:q for q in g.nodes}
    by['表面细纹'].inputs['Scale'].default_value=fr
    by['微表面'].inputs['Strength'].default_value=bump
    by['微表面'].inputs['Distance'].default_value=.00131
    by['斑驳与绒面'].inputs[0].default_value=.767
    for q,hexcode,a in zip(by['固有色  /  纤维深浅'].color_ramp.elements,(low,high),(.342,.683)):
        pigment=rgb(hexcode)
        if ma.get('Measured swatch'):
            strength=np.mean(pigment)/max(.002,np.mean(rgb(ma['Pattern base'])))
            pigment=np.clip(rgb(ma['Measured swatch'])*np.clip(strength,.48,1.68),0.,1.)
        q.color=(*pigment,1.);q.position=a
    return ma

def patina(o,ma,kind,amount,pale):
    """Local wear mask follows the caps and flap as separate objects."""
    x,y,z=coords(o).T
    if kind=='toe':
        mask=unit((-y-26.)/21.)*unit((z-14.17)/3.87)*unit((39.81-z)/8.43)
        mask*=.09+.9*np.exp(-((z-22.71-2.7*np.cos(x*.317))/5.97)**2)
        mask+=.48*unit((-y-35.)/12.)*np.exp(-((z-30.73-x*.093)/4.31)**2)
    else:
        edge=np.minimum(20.696-abs(x),np.minimum(z+.11,26.41-z))
        mask=.14+.87*np.exp(-((edge-.74)/2.14)**2)+.37*np.exp(-((z-19.71+.111*x)/3.81)**2)
        mask*=.76+.24*np.sin(x*.646+z*.347)
    layer(o,np.repeat(unit(mask)[:,None],3,axis=1),'Patina','BYTE_COLOR')
    if ma.get('PullUp'):return ma
    ma['PullUp']=True
    ma=scuff(ma,.436 if kind=='toe' else .273,pale,1.181)
    tree=ma.node_tree;link=tree.links.new
    bs=principled(ma);u,v=bs.location[:]
    def mk(kind,x,y,label):
        q=tree.nodes.new('ShaderNode'+kind);q.location=(u+x,v+y);q.label=label;return q
    mask=mk('VertexColor',-80,813,'易磨损的部位');mask.layer_name='Patina'
    tex=mk('TexCoord',-947,-579,'皮革局部')
    lean=mk('VectorRotate',-721,-588,'擦痕方向')
    lean.rotation_type='Y_AXIS'
    lean.inputs['Angle'].default_value=.429 if kind=='toe' else -.637
    link(tex.outputs['Object'],lean.inputs['Vector'])
    stretch=mk('VectorMath',-532,-581,'拉长纤维');stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(.316,.411,1.94)
    link(lean.outputs[0],stretch.inputs[0])
    noise=mk('TexNoise',-321,-578,'毛糙边缘')
    noise.inputs['Scale'].default_value=1.316 if kind=='toe' else 1.87
    noise.inputs['Detail'].default_value=2.714;noise.inputs['Roughness'].default_value=.529
    link(stretch.outputs[0],noise.inputs['Vector'])
    r=mk('MapRange',-101,-538,'保留短划痕');r.clamp=True
    for nm,w in [('From Min',.511),('From Max',.76),('To Min',0.),('To Max',amount)]:r.inputs[nm].default_value=w
    link(noise.outputs[0],r.inputs[0])
    prod=mk('Math',133,256,'表层磨色');prod.operation='MULTIPLY'
    link(r.outputs[0],prod.inputs[0]);link(mask.outputs[0],prod.inputs[1])
    mix=mk('MixRGB',365,277,'露出底皮')
    link(prod.outputs[0],mix.inputs[0]);link(bs.inputs['Base Color'].links[0].from_socket,mix.inputs[1])
    mix.inputs[2].default_value=(*rgb(pale),1.)
    link(mix.outputs[0],bs.inputs['Base Color'])
    bs.location.x+=626
    for q in tree.nodes:
        if q.type=='OUTPUT_MATERIAL':q.location.x+=626
    return ma
