"""Canvas shoes. A little dust in the grooves, pale rims, plied cotton laces,
and contrasting individual shoe panels. All wear remains editable."""
from textile import *
def shoe(p,o,i,n,m,base='221f21',accent='2a2529',rubber='e2cbae',sole='613e31',lace='fae9cf',stitch='bc9463',line='754b38',reinforcement='302824',toe=None,heel=None):
    if i==18:
        if n.startswith('Sole'):
            return ('13   大底  ·  橡胶',sole,'gum')
        if 'stripe' in n:return ('13   鞋沿  ·  滚线',line,'gum')
        if n.startswith('Bumper | diamonds'):return ('13   鞋沿  ·  菱格',rubber,'rubber',dict(rough=.768))
        if n.startswith('Bumper | toe') or n.startswith('Foxing | pale'):
            x,y,z=coords(o).T
            amt=.463*unit((10.5-z)/7.)*(.43+np.cos(.845*x+.319*z)**4*.42+.18*np.sin(.66*y+.921*z)**2)
            amt+=.274*unit((-39-y)/14.)*unit((9.-z)/9.)*(.71+.291*np.sin(1.11*x+z*.2))
            return scuff(washout(p,o,'13   鞋沿  ·  橡胶磨色',rubber,'975e3e',amt,'gum'),.573,'99745a',1.43)
        return ('13   鞋沿  ·  包边',rubber,'gum')
    if i==19:
        if n.startswith('Toe'):
            return scuff(p.mat('14   包头  ·  磨砂',toe or rubber,'gum',role='fabric',rough=.624),.51,'a97455',1.62)
        if n.startswith('Grommet') or n.startswith('Vent'):
            if m in ('rim','welt'):return ('14   鞋眼  ·  内侧','221a1a','leather')
            return ('14   鞋眼  ·  金属','bda27c','steel')
        if n.startswith('Lace'):return ('14   鞋带  ·  细棉织带',lace,'cord')
        if 'needle' in n or 'thread' in n:return ('14   鞋帮  ·  缝线',stitch,'cord')
        if n.startswith('Heel'):return ('14   后跟  ·  贴皮',heel or reinforcement,'suede')
        if m=='welt':return ('14   鞋帮  ·  包边条',reinforcement,'leather')
        if 'Quarter' in n:return ('14   鞋帮  ·  侧片',accent,'canvas')
        return ('14   鞋面  ·  帆布',base,'canvas')
    return False
