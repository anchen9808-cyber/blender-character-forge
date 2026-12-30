"""Editable project entry. All dimensions here use the local sculpt grid, not source pixels."""
from studioart import Study, bpy
from features import face
from dye import colours, paint

def build(ctx):
    d=ctx.design
    shape=dict(d['face'])
    for key in ('gaze','eyebrow'):
        shape[key]={int(k):v for k,v in shape[key].items()}
    shape['name']=ctx.name
    b=Study(ctx,shape)
    b.swatches=colours(ctx)
    b.head.scale=d['head_scale']
    face(b)
    # All three entry points are local Python functions. Replace a module when the drawing
    # needs another silhouette, accessory or pose. A kit selection is not a likeness test.
    from parts import hair,outerwear,legwear
    hair(b,'all')
    before=set(b.s.asset.all_objects)
    outerwear(b,'all')
    if legwear:
        mixed=bool(d.get('lower') and d['lower']!=d['outfit'])
        if mixed:
            upper=set(b.s.asset.all_objects)
            b.set('00   Controls')
        legwear(b,'all')
        if mixed:
            from fit import mount_lower
            mount_lower(b,upper)
    if d['outfit']=='knit' and d.get('bag',False):
        from weight import cushion
        cushion(b)
    from fit import mount
    mount(b,before)
    if d.get('board'):
        from deck import attach
        attach(b)
    if d.get('earphones'):
        from monitors import pads
        pads(b)
    if (ctx.model_dir/'custom.py').is_file():
        from custom import sculpt
        sculpt(b)
    bpy.context.view_layer.update()
    paint(b)
    bpy.context.view_layer.update()
    return b.s.finalize(d['cameras'],notes=ctx.brief['pose']+' '+ctx.brief['scale_source'],span=d['span'])
