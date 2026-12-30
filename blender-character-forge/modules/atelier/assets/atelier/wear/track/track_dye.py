from complexion import *
from textile import twill,scuff
from athletic import shoe
def dress(p,o,i,n,m):
    if i==10:
        if m=='metal':return ('05   弹片  ·  镀铬','826c6c','steel')
        if m=='rib':return ('05   发夹  ·  珠边','d9afe3','enamel',dict(rough=.371))
        if m=='fold':return ('05   发夹  ·  铆接','9a77ac','enamel')
        return ('05   发夹  ·  香芋紫','b295c5','enamel',dict(rough=.391))
    if i==13:
        if n.startswith('Star'):
            if m=='trim':return ('06   星星  ·  倒角','f6ece6','steel',dict(rough=.361))
            return ('06   星星  ·  哑银','ccc2b7','steel',dict(rough=.318))
        if m=='metal' or 'ring' in n or 'bridge' in n:return ('06   拉链  ·  银镍','a69d96','steel',dict(rough=.416))
        if 'tape' in n:return ('06   拉链  ·  布带','37212d','cotton')
        if m=='trim':return ('06   拉链  ·  针脚','643651','cord')
        return ('06   拉链  ·  贴边','422036','jersey')
    if i in (11,12,14,15,16):
        if 'Braid' in n:
            if m=='welt':return ('07   织带  ·  明线','c79871','cord')
            return ('07   织带  ·  奶油色','e8cba8','canvas',dict(sheen=.109))
        if m=='trim':return ('08   运动服  ·  缝线','795068','cord')
        if m=='rib':return ('08   运动服  ·  罗纹','543447','jersey',dict(sheen=.107))
        if m=='fold':return ('08   运动服  ·  包边','402333','jersey',dict(sheen=.112))
        if i==12:return ('08   运动服  ·  领口','57384d','jersey')
        return ('08   运动服  ·  梅子绒','59384b','wool',dict(sheen=.187))
    if i==20:
        x,y,z=coords(o).T
        cloud=.144*np.exp(-((z-67.-11.37*np.sin(.114*x))/29.37)**2)+.176*np.exp(-((z-109.+.356*x)/28.)**2)*unit((-y-3.)/27.)
        cloud+=.054*sample(n,189).random(len(x))
        return washout(p,o,'09   绒裤  ·  烟紫','ae90a9','d5bed4',cloud,'jersey',sheen=.173)
    if i==21:
        if m=='trim':return ('09   绒裤  ·  细线','9c6984','cord')
        if m=='rib':return ('09   绒裤  ·  压边','a087a1','jersey')
        return ('09   绒裤  ·  贴条','b594af','cotton')
    if i==22:
        if m=='metal' or n.startswith('Port | lip'):return ('10   裤脚  ·  金属环','806254','steel')
        if m=='cloth':return ('10   裤脚  ·  贴布','936b82','cotton')
        if m=='rim':return ('10   裤脚  ·  内衬','49243a','suede')
        if m=='trim':return ('10   抽绳  ·  股线','ab769a','cord')
        return ('10   抽绳  ·  紫色','936d88','cord')
    if i==19:
        if n.startswith('Trainer'):
            if m=='trim':return ('11   运动鞋  ·  车线','c69f7d','cord')
            return ('11   运动鞋  ·  奶油皮','efd0ae','leather')
        if n.startswith('Toe'):return ('11   运动鞋  ·  翻毛皮','674257','suede')
    return shoe(p,o,i,n,m,base='805568',accent='634056',rubber='efd6b8',sole='ad8969',lace='f9e5c7',stitch='d8ad90',line='e7c7a5',reinforcement='583244',heel='5a384b')
