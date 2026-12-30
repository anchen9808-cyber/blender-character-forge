"""Per-job facial, hair and garment shading. No reference image is used as a texture."""
import math
import numpy as np
from complexion import colour_pass
from hues import sw
from pigment import rgb

def hexsrgb(v):
    x=np.maximum(0.,np.asarray(v))
    s=np.where(x<.0031308,x*12.92,1.055*x**(1/2.4)-.055)
    return ''.join('%02x'%int(z) for z in np.rint(np.clip(s,0.,1.)*255))

def colours(ctx):
    p=ctx.palette
    colors=sw.copy()
    if 'hair' in p:
        base=rgb(p['hair'])
        root=rgb(p['root']) if 'root' in p else np.maximum(.001,base*.32)
        tip=rgb(p['tip']) if 'tip' in p else base*1.69+np.array([.032,.023,.021])
        colors['tress']=[hexsrgb(x)for x in (base,root,tip)]
        colors['threads']=[hexsrgb(x)for x in (root*.71,base*.88,tip,tip*1.55+.025)]
        colors['brows']=(hexsrgb(root),hexsrgb(.42*(tip+base)))
    if 'skin' in p:
        a=rgb(p['skin'])
        old=np.array([rgb(c) for c in sw['skin']])
        v=old*np.power((a+.012)/(old[0]+.012),.91)
        colors['skin']=[hexsrgb(x) for x in v]
        for k in ('ear','neck','spots','lips'):
            if k in sw:colors[k]=hexsrgb(rgb(sw[k])*(a+.025)/(old[0]+.025))
    for role,k in [('iris','amber'),('lip','lips'),('freckle','spots')]:
        if role in p:colors[k]=p[role].lstrip('#')
    return colors

def paint_chip(b,title,hexcol,medium):
    """Keep weave, wear and stitch contrast around a measured sRGB swatch."""
    p=b.ctx.palette
    if title in b.d.get('chips',{}):return b.d['chips'][title].lstrip('#')
    if medium in ('skin','brow','hair','lip','steel','chrome','silver','powder') or title.startswith(('01 ','02 ','03 ','04 ')):
        return hexcol
    # A contrast stripe should never bleach the clips, shoe soles or matching rib knit.
    if '发夹' in title:key='clip'
    elif '运动服' in title:
        key='rib' if 'rib' in p and ('罗纹' in title or '包边' in title) else 'outer'
    elif '抽绳' in title:
        key='drawstring' if 'drawstring' in p else ('bottom' if b.d.get('lower',b.d['outfit'])=='track' else 'accent')
    elif '鞋带' in title:key='laces'
    elif '鞋底' in title or '大底' in title:key='sole'
    elif '耳机软垫' in title:return hexcol
    elif '耳机' in title:key='headset' if 'headset' in p else 'accent'
    elif any(t in title for t in ('发圈','帽冠','棒球帽','帽檐','徽章','闪电','星星','镜框','镜带','手套','臂章')):
        key='accent'
    elif any(t in title for t in ('书包','挎包','皮革','肩带','书本','记事本','背带','皮带','笔记','书脊')):
        key='bag'
    elif any(t in title for t in ('鞋','靴','乳胶','鞋底','大底','系带')):
        key='shoes'
    elif any(t in title for t in ('裤','斜纹','牛仔','灯芯绒','裤脚','伞裤','工装袋','翻边')):
        key='bottom'
    elif '开衫' in title:key='outer'
    elif 'inner' in p and any(t in title for t in ('内搭','衬衫','条纹')):key='inner'
    elif any(t in title for t in ('条纹','包边','罗纹','抽绳','衬衫','徽标','织带','扣子','袖筒','领带','格纹','纽扣','内搭','滚边')):
        key='accent'
    elif any(t in title for t in ('服','雨衣','外套','门襟','雨帽','袖','羽绒','帽沿','领口','开衫','羊毛','羊圈绒','霜蓝','针织','毛衣','夹克','翻盖','帽兜','运动','布料')):
        key='outer'
    else:return hexcol
    if key not in p:return hexcol
    src=rgb(hexcol);dst=rgb(p[key])
    lum=src@np.array([.2126,.7152,.0722])
    ratio=np.clip(((lum+.045)/.185)**.36,.49,1.48)
    weight=.92 if key in ('outer','bottom')else .855
    return hexsrgb((1-weight)*src+dst*weight*ratio)

def paint(b):
    d=b.d
    def pick(p,o,i,n,m):
        if i==29:
            if m=='rubber':return ('05   耳机软垫','3b3331','rubber')
            if m=='metal':return ('05   耳机转轴','807874','steel')
            return ('05   耳机外壳',b.ctx.palette.get('headset',b.ctx.palette.get('accent','f5b323')).lstrip('#'),'enamel',dict(rough=.33))
        if i>=30:
            from custom import assign
            return assign(p,o,i,n,m)
        # The wardrobe itself can have a group 10. Test actual ownership, not its number alone.
        node=o.parent
        while node is not None:
            if node==b.head:
                import groom_paint
                return groom_paint.dress(p,o,i,n,m)
            node=node.parent
        if o in getattr(b,'lower_members',()):
            from parts import paint_lower
            return paint_lower(p,o,i,n,m)
        import cloth_paint
        return cloth_paint.dress(p,o,i,n,m)
    accessory=None
    if d.get('board'):
        from deck import paint as accessory
    colour_pass(b,b.swatches,pick,extra=accessory)
    if d.get('finish',True):
        import shadecast as art
        from lookmaterial import dress
        profile=d['finish_profile']
        art.landmarks[str(profile)]={'nose':b.user['nose'],'lip':b.user['lip'],
            'gaze':{str(k):v for k,v in b.user['gaze'].items()}}
        art.strands[profile]=b.swatches['threads']
        stats=dress(b.s.asset,profile,b.ctx.height)
        b.s.root['Finish | pigments']=str(stats)
