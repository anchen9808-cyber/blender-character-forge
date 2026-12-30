"""Offline integrity checks for this optional style kit."""
from pathlib import Path
import ast,sys
import components
from studio_utils import need
HERE=components.ROOT/'scripts'

def validate_catalog():
    """Resolve all allowed assemblies without importing Blender or executing a builder."""
    from atelier import HAIR, OUTFIT, MOODS, LOWERS, assembly
    RECIPES={}
    if components.present('examples'):
        components.activate('examples')
        from example_sets import RECIPES
        need(RECIPES,'Empty examples module')
    from itertools import product
    need(HAIR and OUTFIT and MOODS,'Check the pattern table')
    for cut,coat,mood in RECIPES.values():
        need(cut in HAIR and coat in OUTFIT and mood in MOODS,'Incomplete recipe')
    cache={}
    known=set(sys.stdlib_module_names)|{'bpy','bmesh','mathutils','numpy','custom'}
    known.update(q.stem for q in HERE.glob('*.py'))
    pairs=[(o,o) for o in OUTFIT]+[(o,q) for o,q in product(LOWERS,repeat=2) if o!=q]
    for h,(o,l) in product(HAIR,pairs):
        sources,generated=assembly({'hair':h,'outfit':o,'lower':l},'TestEntry.py')
        if o!=l:
            need('lower_paint.py' in sources and OUTFIT[l][2]+'.py' in sources and OUTFIT[o][2]+'.py' not in sources,
                 'Lower replacement did not isolate its source or shading')
            need(sources['lower_paint.py'].parent.name==l and sources['cloth_paint.py'].parent.name==o,
                 'Wrong dye source')
        local={Path(n).stem for n in (*sources,*generated)}
        for name in (*sources,*generated):
            key=sources[name] if name in sources else generated[name]
            if key not in cache:
                tree=ast.parse(sources[name].read_text(encoding='utf-8') if name in sources else generated[name],feature_version=(3,10))
                parents=set()
                for node in ast.walk(tree):
                    if isinstance(node,ast.ImportFrom) and node.module:parents.add(node.module.split('.')[0])
                    if isinstance(node,ast.Import):parents.update(n.name.split('.')[0] for n in node.names)
                cache[key]=parents
            # Imports in the optional branches of these shared utilities are lazy.
            # Each dependency must exist in precisely the applicable combinations.
            guarded=set()
            if Path(name).stem=='character' and o!='knit':guarded.add('weight')
            if Path(name).stem=='tresses' and h!='pony':guarded.add('wind')
            if Path(name).stem=='ice' and h!='curls':guarded.add('shield')
            if Path(name).stem=='dye' and not HAIR[h][2]:guarded.add('groom_paint')
            if Path(name).stem=='dye' and not OUTFIT[o][2]:guarded.add('cloth_paint')
            missing=cache[key]-known-local-guarded
            need(not missing,f'Missing import for {h}/{o}/{l}: {name} {sorted(missing)}')
    print('PATTERNS',len(HAIR)*len(pairs),'assemblies resolved offline. Geometry requires Blender.')
