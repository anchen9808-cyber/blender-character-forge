from complexion import *
def dress(p,o,i,n,m):
    if i==7:
        if n.startswith(('Shearling','Powder')):
            return ('05   羊羔绒  ·  纤维','ffe8d9','mohair') if o.type=='CURVE' else ('05   羊羔绒  ·  内垫','e9cdba','fluff')
        if 'stitch' in n:return ('05   头箍  ·  明线','6b7690','cotton')
        if 'rolled' in n:return ('05   头箍  ·  边','242443','nylon')
        return ('05   头箍  ·  藏蓝','232943','leather')
    if i==8:
        return ('05   发绳  ·  绒布','24243a' if m=='welt' else '2e3351','wool')
    wool=('06   霜蓝  ·  羊圈绒','71809c','fluff')
    loops=('06   霜蓝  ·  绒线','92a2ba','mohair')
    piping=('06   藏蓝  ·  包边','272b40','canvas')
    seam=('06   藏蓝  ·  缝线','414860','cord')
    zipper=('06   藏蓝  ·  拉链','121323','nylon')
    if i==12:
        if 'fleece' in n:return loops
        if 'facing' in n:return ('06   贴边','323754','cotton')
        if 'inner' in n:return ('06   摇粒内衬','31344c','felt')
        if 'Sherpa' in n:return wool
        if m=='trim':return seam
        if n.startswith('Side'):return ('06   侧线','516283','cotton')
        return piping
    if i==13:
        if 'Press stud' in n:
            if 'base' in n:return ('07   暗扣  ·  底','846142','brass')
            return ('07   暗扣  ·  磨砂铜','d0a578','brass',dict(rough=.412))
        if m=='trim':return ('07   口袋  ·  棉线','535877','cord')
        if n.startswith('Patch pocket | canvas'):return ('07   胸袋  ·  帆布','303046','canvas')
        if n.startswith('Patch pocket | flap'):return ('07   胸袋  ·  翻盖','32354e','canvas')
        if n.startswith('Welt | slant'):return ('07   侧袋  ·  夹口','191934','nylon')
        return piping
    if i==14:
        if n.startswith('Pull'):
            if 'saddle' in n:return ('08   橙片  ·  蜡线','a03809','cord')
            if 'turnback' in n:return ('08   橙片  ·  折边','bf4d09','leather')
            return ('08   橙片  ·  植鞣革','ff7909','leather')
        if n.startswith(('Slider','Bottom')):return ('08   拉头  ·  镍','b7ada6','steel')
        if 'teeth' in n:return ('08   拉齿  ·  枪灰','626271','steel',dict(rough=.387))
        return zipper
    if i==15:
        if 'hem' in n:return piping
        if 'yarn' in n:return ('09   领口  ·  花纱','cbb29a','wool')
        return ('09   领口  ·  羊毛','e7ceb4','jersey')
    if i==16:
        if n.startswith('Sleeve'):return loops if 'fleece' in n else wool
        if n.startswith('Cuff | yarn'):return ('09   罗纹  ·  织线','36385b','wool')
        return ('09   罗纹  ·  收口','28293e','jersey')
    if i==17:
        if n.startswith('Sleet'):return ('10   手套  ·  雪粒','f2f6ff','powder')
        if 'stitches' in n:return ('10   手套  ·  针目','414461','cord')
        if 'joined' in n:return ('10   手套  ·  合缝','1b1b2d','wool')
        return ('10   手套  ·  细针织','292b43','wool')
    if i==18:
        if 'bead' in n:return ('11   靴底  ·  磨边','b39784','gum')
        if 'welt' in n:return ('11   靴底  ·  围条','8e8178','gum')
        if 'tread' in n:return ('11   靴底  ·  防滑齿','6d6059','gum')
        return ('11   靴底  ·  橡胶','948782','gum')
    if i==19:
        if n.startswith('Snow |'):return ('12   靴头  ·  积雪','fffaff','powder')
        if n.startswith('Grommet'):
            if 'well' in n:return ('12   鞋眼  ·  底','18121c','leather')
            return ('12   鞋眼  ·  黄铜','d1a574','brass')
        if n.startswith('Lace'):return ('12   鞋带  ·  棉绳','f2c193' if m=='trim' else 'c18b57','cord')
        if m=='trim':return ('12   鞋面  ·  车线','b3825f','cord')
        if n.startswith('Vamp | reinforced'):return ('12   靴头  ·  麂皮','454f68','suede')
        if n.startswith('Boot'):return ('12   靴帮  ·  防水革','30344f','leather')
        if m=='welt':return ('12   鞋舌  ·  压边','272b42','nylon')
        return ('12   鞋面  ·  加固','313550','canvas')
    if i==20:return ('13   雪裤  ·  米白帆布','e8d5c2','canvas')
    if i==21:
        if m=='trim':return ('13   雪裤  ·  明线','edd5b9','cord')
        return ('13   雪裤  ·  压褶','c9b097','cotton')
    if i==22:
        if 'lip' in n:return ('13   口袋  ·  包边','c9ac90','cotton')
        if 'needle' in n:return ('13   口袋  ·  明线','f1e1ce','cord')
        return ('13   口袋  ·  帆布','e4ceb8','canvas')
    return False
