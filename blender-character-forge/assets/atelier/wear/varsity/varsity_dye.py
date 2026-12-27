from complexion import *
from athletic import shoe
from textile import scuff,twill
def dress(p,o,i,n,m):
    thread=('07   明线  ·  茶色','bf8c4f','cord')
    green=('07   帽子  ·  深绿包边','30372b','canvas')
    wool=('08   棒球服  ·  墨绿呢绒','233328','wool',dict(sheen=.086))
    edge=('08   棒球服  ·  压边','1b271f','wool',dict(sheen=.048))
    if i==8:
        if 'pore' in n:return ('06   鼻贴  ·  透气孔','bc7750','suede')
        if m=='welt':return ('06   鼻贴  ·  软边','e3aa7a','suede')
        return ('06   鼻贴  ·  织物','ffd59b','canvas',dict(rough=.837))
    if i in (9,10):
        if m=='rim':return ('07   帽子  ·  孔内','27211a','felt')
        if m=='metal':return ('07   帽子  ·  旧铜','956640','brass')
        if m=='trim':return thread
        if m=='welt':return green
        if 'Fastener' in n:
            if m=='fold':return green
            return ('07   帽扣  ·  皮带','636550','leather')
        if 'Bill' in n:return ('07   帽檐  ·  斜纹布','30392c','denim',dict(sheen=.085))
        if 'Ballcap' in n:
            x,y,z=coords(o).T
            hem=unit((75.-z-.336*y)/18.)
            worn=.183*hem+.017*sample(n,81).random(len(x))+.009*np.cos(x+.53*y)
            return scuff(washout(p,o,'07   帽冠  ·  水洗帆布','283529','737052',worn,'canvas',sheen=.072),.42,'c89363',1.63)
        return ('07   帽扣  ·  棉麻','3e4333','canvas')
    if i==11:
        if m=='trim':return ('08   内搭  ·  米色线','d9bea3','cord')
        if m=='rib':return ('08   内搭  ·  领口','e7d3b9','jersey')
        return ('08   内搭  ·  原色棉','f7e6d1','cotton')
    if i in (12,13,16):
        if n.startswith('Snap'):
            if m=='rim':return ('09   揿扣  ·  孔眼','3e261a','leather')
            if 'dome' in n:return ('09   揿扣  ·  烟灰色','635548','steel',dict(rough=.54))
            return ('09   揿扣  ·  古铜','af936e','steel',dict(rough=.47))
        if 'Welt pocket' in n:
            if m=='trim':return ('09   口袋  ·  明线','bd8b53','cord')
            if m=='welt':return edge
            return ('09   口袋  ·  棉布','e5c999','canvas')
        if m=='welt':return edge
        if m=='trim':
            if 'stripe' in n:return ('09   撞色织带  ·  奶油','ebcf9e','jersey')
            return thread
        if m=='rib':return ('09   搭边罗纹  ·  深绿','192d21','jersey',dict(sheen=.053))
        return wool
    if i==14:
        if n.startswith('Shoulder'):
            if m=='trim':return thread
            return edge
        if m=='rib':return ('09   袖子  ·  接线','caa879','cord')
        return ('09   袖子  ·  燕麦色','dfc3a1','wool')
    if i==15:
        if m=='trim':return ('10   闪电  ·  缎边','fbc359','cord')
        if m=='fold':return ('10   闪电  ·  平针','ffbd42','cord')
        return ('10   闪电  ·  底布','d08426','canvas')
    if i==17:return ('01   手背  ·  暖调','eaa172','skin',dict(rough=.633,sss=.167))
    if i==20:
        x,y,z=coords(o).T
        e=.311*np.exp(-((z-86.+.18*x)/24.)**2)*unit((-y-4.)/28.)
        e+=.412*unit((31-z)/17.)+.069*sample(n,572).random(len(x))
        e+=.103*np.exp(-((z-68.)/22.)**2)*np.sin(.317*z-.194*x+.13*y+1.37*np.sin(.093*y-.124*x-.151*z))**2
        return twill(washout(p,o,'11   工装裤  ·  水洗卡其','715f4a','b29f83',e,'canvas'),'5d483a',(4.36,4.13,-5.3),.151)
    if i in (21,22):
        if m=='trim':return ('11   工装裤  ·  金棕色线','c28a4b','cord')
        if m=='rib':return ('11   工装裤  ·  厚边','89704f','canvas')
        if m=='fold':return scuff(p.mat('11   工装裤  ·  袋盖','80674c','canvas',role='fabric'),.34,'d2a06d',1.23)
        return ('11   工装裤  ·  风琴袋','736047','canvas')
    return shoe(p,o,i,n,m,base='232124',accent='272427',rubber='e6d0b1',sole='795132',lace='f7e3bf',stitch='b08752',line='aa8c64',reinforcement='302727')
