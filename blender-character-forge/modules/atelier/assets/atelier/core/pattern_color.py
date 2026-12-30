"""Swatch controls for patterns that already carry sewing, weave and fibre shaders."""
import numpy as np
from pigment import rgb

def guide_pigment(piece,color):
    if 'hair' not in piece.ctx.palette:return color
    a=np.array(color)
    l=float(a@np.array([.2126,.7152,.0722]))
    return tuple(np.minimum(1.,rgb(piece.swatches['tress'][0])*max(.55,min(l/.00925,1.54))))

def pattern_swatch(piece,name,source):
    pal=piece.ctx.palette
    if not isinstance(source,str):return source
    if name in piece.d.get('chips',{}):return piece.d['chips'][name].lstrip('#')
    if name.startswith('发根'):return piece.swatches['tress'][1]
    if name.startswith('发束'):return piece.swatches['tress'][0]
    if name.startswith('发丝'):
        return piece.swatches['threads'][(0,1,2,0,1)[int(name[-1])-1]]
    if name.startswith('耳机') and any(k in name for k in ('Butter','Glaze','Honey')):role='headset' if 'headset' in pal else 'accent'
    elif name.startswith(('华夫底','鞋底','围条')):role='sole'
    elif name.startswith(('鞋带','棉绳')):role='laces'
    elif name.startswith(('衬衫','棉    /')):role='inner' if 'inner' in pal else 'outer' if piece.d['outfit']=='denim' else 'inner'
    elif name.startswith(('牛仔布','裤装','裤脚','裤子')):role='bottom'
    elif name.startswith(('夹克','衬衣','运动衫')):role='outer'
    elif name.startswith(('背带','包布','挎包','背包','帆布包','斜挎','黑布','皮边')):role='bag'
    elif name.startswith(('鞋面','鞋头','柠檬','黄鞋','皮面','鞋帮','鞋舌','包头')):role='shoes'
    elif name.startswith(('手臂','手指')):role='skin'
    else:return source
    if role not in pal:return source
    src=rgb(source)
    scale=max(.72,min(1.36,((np.mean(src)+.04)/(.51 if role in ('headset','accent') else .085))**.34))
    return tuple(np.minimum(1.,src*.065+rgb(pal[role])*.935*scale))
