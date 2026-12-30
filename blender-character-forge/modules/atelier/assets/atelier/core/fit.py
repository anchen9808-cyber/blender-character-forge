"""Body-only fitting. The face, groom, camera and any loose props keep independent transforms."""
import math
import bpy
from studio_utils import evaluated,need

def mount_lower(b,before):
    """Keep the lower assembly replaceable. Scale from the ground, leaving the upper untouched."""
    b.lower_members=set(b.s.asset.all_objects)-before
    roots=[o for o in b.lower_members if o.parent==b.s.root]
    need(roots and all(o.parent in b.lower_members or o.parent==b.s.root for o in b.lower_members),
         'The lower assembly must start at the character root')
    b.set('00   Controls')
    pivot=b.ctrl('Fit | lower assembly',(0.,0.,0.),size=8)
    options=b.d['lower_fit']
    factors=[options.get(key,1.) for key in ('width','depth','height')]
    need(all(math.isfinite(x) and x>0 for x in factors),'Use finite positive lower-body scales')
    for o in roots:o.parent=pivot
    pivot.scale=factors
    bpy.context.view_layer.update()

def mount(b,before):
    cfg=b.d.get('body',{})
    body=set(b.s.asset.all_objects)-before
    roots=[o for o in body if o.parent==b.s.root]
    need(bool(roots),'Clothing has no root under the character')
    b.set('00   Controls')
    mount=b.ctrl('Fit | wardrobe',(0.,0.,0.),size=10)
    sx=cfg.get('width',1.)
    sy=cfg.get('depth',1.)
    if cfg.get('outline_width'):
        # Only use a clearly annotated maximum span. Measure the outfit in the front projection.
        # Keep normalisations and mesh ownership local to this project.
        lo=math.inf;hi=-lo
        for ob,mesh,xyz in evaluated(b.s.asset):
            if ob in body:
                lo=min(lo,float(xyz[:,0].min()))
                hi=max(hi,float(xyz[:,0].max()))
        need(hi>lo,'No garment to fit')
        ratio=cfg['outline_width']/(hi-lo)
        sx*=max(.84,min(1.16,ratio))
        mount['Requested width factor']=ratio
    need(.72<sx<1.38 and .7<sy<1.4,'Use another body pattern for proportions beyond the fitting range')
    for part in roots:part.parent=mount
    mount.scale=(sx,sy,1.)
    bpy.context.view_layer.update()
