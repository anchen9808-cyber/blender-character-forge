from complexion import *
def shield(p,o):
    x,y,z=coords(o).T
    # The ski lens has bands of different neutral densities across its silver coating.
    q=x+.083*(z-105)-.0009*(z-104)**2
    color=tint(rgb('1f1719'),rgb('706b84'),.721*unit((x+49)/93.)+.19*unit((z-87)/31.))
    light=unit((x+12.)/33.)*.19+.31
    for x0,x1,val in [(-43,-38,.098),(-32,-25,.37),(-22,-18,.135),(-12,-7.31,.111),(11,20,.123),(32,36,.38),(37,41,.176)]:
        w=unit((q-x0)/1.23)*unit((x1-q)/1.83)
        color=tint(color,rgb('a5a4bf'),w*val*light)
    color=tint(color,rgb('786373'),.23*unit((105.-z)/17.))
    layer(o,color,'Polar')
    return p.wash('05   护目镜  ·  偏光镀膜','514452','enamel','satin','Polar',rough=.271,metal=.153,coat=.091,spec=.173)
def dress(p,o,i,n,m):
    bronze=('05   滑扣  ·  古铜','c5a385','steel',dict(rough=.364))
    snow=('05   初雪  ·  晶粒','f6f7ff','powder')
    navy=('06   夜色  ·  防风布','323042','canvas',dict(rough=.664,sheen=.087))
    main=('06   橙色  ·  羽绒服','c65c2c','canvas',dict(rough=.691,sheen=.067))
    seam=('06   橙色  ·  滚边','a33f16','cotton')
    thread=('06   橙色  ·  车线','f7803a','cord')
    cuff=('07   低袖口  ·  罗纹','282636','jersey')
    if i==9:
        if n.endswith('face'):return shield(p,o)
        if 'moulded' in n:return ('05   镜框  ·  橘红','ff7617','enamel',dict(coat=.244))
        if 'foam' in n:return ('05   镜框  ·  海绵','21181c','felt')
        if 'lip' in n:return ('05   镜框  ·  内沿','903508','gum')
        return ('05   镜框  ·  防水圈','2a1d25','gum')
    if i==10:
        if 'stripe' in n:return ('05   镜带  ·  桔色条纹','e08435','jersey')
        if 'Hinge' in n:return ('05   镜框  ·  软胶','271d23','gum')
        if n.startswith('Slide') and m=='metal':return bronze
        if 'lockstitch' in n:return ('05   镜带  ·  缝线','695f65','cord')
        if 'reinforced' in n:return ('05   镜带  ·  锁边','252135','jersey')
        return ('05   镜带  ·  编织','3e394b','jersey')
    if i==11 or i==16:return snow
    if i==12:
        if 'Yoke' in n:
            if m=='trim':return ('06   过肩  ·  车线','605565','cord')
            return navy
        if m=='welt':return seam
        if m=='trim':return thread
        if n.startswith('Hem'):return ('06   紧口  ·  弹力布','bf5119','canvas')
        return main
    if i==13:
        if n.startswith('Sweater'):
            if 'loop' in n:return ('07   打底  ·  纱线','b99271','cord')
            return ('07   打底  ·  羊毛','e2c8a9','wool')
        if n.startswith('Coat zipper'):
            if m in ('welt','fold'):return ('07   拉链  ·  尼龙','181528','nylon')
            if 'seam' in n:return ('07   拉链  ·  压线','473845','cord')
            if 'teeth' in n:return ('07   拉链  ·  链齿','99836f','brass')
            return ('07   拉链  ·  铜扣','beaa93','brass')
        if m=='trim':return thread
        if m=='welt':return seam
        return ('07   斜插袋  ·  包布','c4511e','canvas')
    if i==14:
        if n.startswith('Pocket'):return cuff
        if m=='fold':return navy
        if m=='welt':return seam
        if m=='trim':return thread
        return main
    if i==15:
        if n.startswith('Cinch'):
            if 'metal ring' in n:
                return bronze if m!='rim' else ('07   绳孔  ·  底','251b1e','leather')
            if 'toggle' in n:return ('07   绳尾  ·  木色扣','bf9266','suede')
            return ('07   抽绳  ·  棉','d0a680' if m=='trim' else '99724d','cord')
        if 'lining' in n:return ('07   风帽  ·  内衬','943913','cotton')
        if m=='welt':return seam
        if m=='trim':return thread
        return main
    if i==18:
        if 'bead' in n:return ('08   靴沿  ·  油边','695248','gum')
        if 'welt' in n:return ('08   靴沿  ·  围条','483437','gum')
        if 'tread' in n:return ('08   靴底  ·  齿纹','2b2223','gum')
        return ('08   靴底  ·  橡胶','392e32','gum')
    if i==19:
        if 'Snow' in n:return snow
        if n.startswith('Grommet'):
            if 'well' in n:return ('09   鞋眼  ·  沉孔','24141d','leather')
            return ('09   鞋眼  ·  磨砂镍','c6aca0','steel')
        if n.startswith('Lace'):return ('09   鞋带  ·  编织','dfac75' if 'grain' in n else 'bc824d','cord')
        if m=='trim':return ('09   鞋面  ·  车线','edc38d','cord')
        if 'Vamp | reinforced' in n:return ('09   靴头  ·  磨砂皮','c2844d','suede')
        if 'Ridge' in n:return ('09   靴筒  ·  包口','693b23','leather')
        if 'Quarter | outer' in n:return ('09   侧帮  ·  牛皮','ad6a3c','leather')
        if 'Eyestay' in n:return ('09   鞋眼  ·  植鞣革','c6894d','leather')
        if m in ('welt','rib'):return ('09   鞋面  ·  包边','87502c','leather')
        return ('09   鞋面  ·  防水革','aa6938','suede')
    if i in (20,21,22):
        if 'traces' in n:return snow
        if m=='rib':return ('10   工装裤  ·  压线','191a2a','cotton')
        if m=='trim':return ('10   工装裤  ·  棕色明线','a57554','cord')
        if i==22:return ('10   风琴袋  ·  帆布','393646','denim')
        x,y,z=coords(o).T
        worn=.46*np.exp(-((z-94.)/14.2)**2-((abs(x+2.)-41.)/21.8)**2)*unit((-y-3.)/42.)
        worn+=.136*np.exp(-((z-66.-6.*np.sin(.081*x))/16.)**2)*(.37+.53*np.sin(.116*y-.056*z)**2)
        worn+=.074*np.exp(-((z-99.)/53.)**2)*(.5+.467*np.sin(.631*y+.28*z))
        return washout(p,o,'10   工装裤  ·  旧丹宁','33313f','4c4a5a',worn)
    return False
