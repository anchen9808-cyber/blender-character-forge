"""Make a job-owned, editable stylised scaffold or a self-contained installation exercise."""
from pathlib import Path
import argparse, hashlib, json, math, os, shutil, subprocess, sys
import project_io as io
import studio_utils as st
HERE=Path(__file__).resolve().parent
LIB=HERE.parent/'assets'/'atelier'
need=st.need
# Local design grid. Pair the neck datum with the jacket, not with a hairstyle.
HAIR={'bob':('bob','groom','track',158.,4),'knots':('chignon','hair','rain',184.,1),
      'cap':('rufous','hair','varsity',147.,2),'shag':('ink','tousle','knit',161.,6),
      'curls':('powder','hair','puffer',162.,7),
      'pony':('wind','hair','fleece',174.,8),
      'spikes':('spikes_pattern','assemble',None,149.,3),
      'waves':('waves_pattern','assemble',None,154.,5)}
OUTFIT={'track':('tracktop','plum','balloon','balloon',342.),
        'rain':('mac','coat','puddle','jeans',313.),
        'varsity':('varsity','jacket','khaki','cargo',346.),
        'knit':('mustard','cardigan','corduroy','brown',342.),
        'puffer':('downcoat','parka','ridge','cargo',321.),
        'fleece':('parka','coat','winter','gear',326.),
        'field':('field_pattern','assemble',None,None,314.),
        'denim':('denim_pattern','assemble',None,None,308.)}
MOODS={'neutral':(.0,3.65,8.95,.0,.0),'wary':(1.82,.41,11.1,-1.8,.51),'dry':(.55,.66,10.4,-.73,.26),
       'curious':(.36,4.02,13.12,.32,.11),'smirk':(1.27,1.05,11.4,1.62,.7),
       'cross':(3.67,.28,12.2,-2.1,1.2)}
# Authored waist elevations in the local drafting grid, plus the lower pattern's private imports.
# These are attachment datums for interchangeable parts, never measurements of a reference.
LOWERS={'track':(204.,('court',)), 'varsity':(233.,('court',)),
        'rain':(161.,()), 'knit':(231.,('derby','nap')),
        'puffer':(211.,()), 'fleece':(211.,())}

def align_lower(upper,lower):
    need(upper in LOWERS and lower in LOWERS,
         'This suit is integrated. Choose two separable patterns or customize this project by hand.')
    return {'width':1.,'depth':1.,'height':round(LOWERS[upper][0]/LOWERS[lower][0],6)}

# Fitting pairs use local pattern colors unless the new job supplies measured swatches.
import components
from transfer import bake

def recipe_data(name):
    if not name:return None,()
    components.activate('examples')
    from example_sets import RECIPES, EXTRAS
    need(name in RECIPES,'Choose a named recipe from the optional examples module: '+', '.join(RECIPES))
    return RECIPES[name],EXTRAS.get(name,())

def limit(x,a,b):return round(min(b,max(a,float(x))),5)
def plan(ctx,hair,outfit,mood,earphones,glasses,clips,seed):
    pts=ctx['measure']['points']
    m=ctx['measure'];right,left=pts['eye_r'],pts['eye_l']
    need(right[0]>left[0],"Use the viewer's left and right eye centres, not the character's")
    height=m['bottom']-m['top'];part=(pts['chin'][1]-m['top'])/height
    need(.19<part<.53,'Check the chin mark. For other proportions use the free-form builder.')
    g0,g1,tone,hair_h,profile=HAIR[hair]
    z0=OUTFIT[outfit][-1]
    s=limit(z0*part/((1-part)*hair_h),.76,1.29)
    unit=z0/(height*(1.-part))/s
    axis=math.degrees(math.atan2(right[1]-left[1],right[0]-left[0]))
    cant=limit(axis,-19,19)
    separation=limit(.5*math.dist(left,right)*unit,20.7,27.95)
    scale_x=limit(separation/25.4,.926,1.059)
    half=limit(separation/scale_x,23.,26.5)
    w=limit(.651*half,14.4,17.4)
    slant,crown,drop,smile,glower=MOODS[mood]
    mx=(left[0]+right[0])*.5;my=(right[1]+left[1])*.5
    nose=pts.get('nose',pts.get('nose_tip'))
    if nose:
        delta=nose[0]-mx+math.sin(math.radians(cant))*(nose[1]-my)
        yaw=limit(math.degrees(math.atan2(delta*unit,22.)),-18,18)
    else:yaw=0.
    pos=limit((pts['chin'][0]-m['axis_x'])*unit-60*math.sin(math.radians(yaw)),-8,8)
    nose_z=limit((pts['chin'][1]-nose[1])*unit,22,30) if nose else 26.25
    mouth=pts.get('mouth') or pts.get('lip')
    mouth_z=limit((pts['chin'][1]-mouth[1])*unit,12.4,18.4) if mouth else 15.63
    eye_z=limit((pts['chin'][1]-my)*unit,34.,40.)
    pupils={};brows={}
    for k,pt,suffix in [(-1,left,'l'),(1,right,'r')]:
        iris=pts.get('iris_'+suffix)
        off=limit((iris[0]-pt[0])*unit,-.56*w,.56*w) if iris else 0.
        iz=limit((pt[1]-iris[1])*unit,-1.65,4.47) if iris else 0.
        x=k*half;top=eye_z+(drop-crown)*.48
        pupils[str(k)]=[x,w,x+off,eye_z+iz,6.81,top,slant+(.18*k if mood!='neutral' else 0.),crown,drop]
        brow_z=top+10.2+(0. if mood=='neutral' else (.93 if k>0 else -.32))+(2.7 if k>0 and mood in ('curious','smirk')else 0.)
        arc=[(-1.08,1.43,.032),(-1.,-.33,.92),(-.854,-1.,1.84),(-.51,-.27,1.48),
             (.15,2.68+.96*glower,1.29),(.65,3.95+.51*glower,1.05),(.96,3.2,.637),(1.17,1.39,.051)]
        if mood=='neutral':
            arc=[(-1.,0.,.12),(-.85,.25,1.12),(-.34,.84,1.42),(.28,1.12,1.23),(.78,.67,.83),(1.,0.,.04)]
        curve=[[x+k*u*w,brow_z+v,r] for u,v,r in arc]
        brows[str(k)]=curve if k>0 else curve[::-1]
    face=dict(org=[pos,-1.,z0],tilt=[.8,cant,yaw],scale=[scale_x,.975,1.],
              jaw=.07,jaw_blend=1.,volume=.974,neck=1.,neck_x=pos*.67,
              ear=[54.58,-5.86,27.,13.03,12.6,39.5],nose=[0.,nose_z,.908,.946,.929],
              dots=0,lip=[0. if mood=='neutral' else .18,mouth_z,8.28,smile,1.17 if mood=='smirk' else 0.,0. if mood=='neutral' else .111],
              glower=glower,lip_width=.282,lid_width=.814,gaze=pupils,eyebrow=brows)
    # The short lock guides were drawn on a fixed local drafting plane.
    plane=[127.09,624.,342.43,[3.21,-16.34,5.21]] if hair=='shag' else [140.01,610.,320.67,[.36,-16.93,13.47]]
    def detail(x,y,z,span,az,el):return [[round(x,4),round(y,4),round(z,4)],round(span,4),az,el]
    cams={'portrait':detail(pos,-4,z0+62*s,276*s,17,5),
          'eyes':detail(pos,-53*s,z0+37*s,146*s,-4,0),
          'rear':detail(pos,25*s,z0+74*s,248*s,-155,16),
          'contact':detail(0,-32,z0-69,166,-14,11),
          'mouth':detail(pos,-60*s,z0+17*s,76*s,0,0),
          'crown':detail(pos,-12,z0+113*s,200*s,24,26),
          'boots':detail(0,-10,53,235,-17,8)}
    body=dict(width=1.,depth=1.)
    if 'body_l' in pts and 'body_r' in pts:
        a,c=pts['body_l'],pts['body_r']
        need(c[0]>a[0] and abs(a[1]-c[1])<height*.07,'Mark opposite points of the widest garment line')
        body['outline_width']=round((c[0]-a[0])*unit*s,4)
    result=dict(body=body,seed=seed,hair=hair,outfit=outfit,mood=mood,face=face,head_scale=[s]*3,
        groom_plane=plane,finish=True,finish_profile=profile,chips={},earphones=earphones,
        glasses=glasses,clips=clips,span=1.16,cameras=cams,
        limits=[[113,304],[82,288],[z0+.64*s*hair_h,z0+1.49*s*hair_h]],lighting='neutral')
    from face_targets import initial
    if m.get('face_mode')=='off':return result
    return initial(result,m,unit)
def assembly(d,entry):
    # Never mutate a module in the installed Skill or overwrite a hand-written job.
    hmod,hfun,paint,*_=HAIR[d['hair']]
    umod,ufun,lmod,lfun,_=OUTFIT[d['outfit']]
    upper=d['outfit']
    lower=d.get('lower') or upper
    mix=lower!=upper
    omit=set()
    if mix:
        align_lower(upper,lower)
        # Keep shared wool fibres for the cardigan. The two court.py variants are distinct.
        omit={lmod,*(v for v in LOWERS[upper][1] if v!='nap')}
        lmod,lfun=OUTFIT[lower][2:4]
    sources={'face_curves.py':components.ensure('face')/'assets'/'face_curves.py'}
    for directory in [LIB/'core',LIB/'cuts'/d['hair'],LIB/'wear'/d['outfit']]:
        for f in directory.glob('*.py'):
            if f.name.endswith('_dye.py') or f.stem in omit:continue
            need(f.name not in sources,'Duplicate module '+f.name)
            sources[f.name]=f
    if mix:
        for dep in (lmod,*LOWERS[lower][1]):
            src=LIB/'wear'/lower/(dep+'.py')
            need(src.is_file() and src.name not in sources,'Missing or duplicate lower-body dependency '+dep)
            sources[src.name]=src
        sources['lower_paint.py']=LIB/'wear'/lower/(lower+'_dye.py')
    if lmod:sources['cloth_paint.py']=LIB/'wear'/d['outfit']/(d['outfit']+'_dye.py')
    if paint:sources['groom_paint.py']=LIB/'wear'/paint/(paint+'_dye.py')
    need(entry.casefold() not in {n.casefold() for n in list(sources)+['parts.py','custom.py']},
         'Choose an ID that differs from the module names, e.g. Figure01')
    spec=f'from {hmod} import {hfun} as hair\nfrom {umod} import {ufun} as outerwear\n'
    spec+=f'from {lmod} import {lfun} as legwear\n' if lmod else 'legwear=None\n'
    if mix:spec+='from lower_paint import dress as paint_lower\n'
    return sources,{'parts.py':spec,entry:'from character import build\n'}

def copy_parts(target,d,entry):
    sources,generated=assembly(d,entry)
    for name in (*sources,*generated):
        need(not (target/name).exists(),'Cannot replace existing model code')
    for name,f in sources.items():shutil.copyfile(f,target/name)
    for name,content in generated.items():(target/name).write_text(content,encoding='utf-8',newline='\n')

MOTIFS={'star-pull':'track','sleeve-label':'denim','shoe-mark':'field'}

def motifs(outfit,extras,chosen=None,disable=False):
    chosen=set(chosen or ())
    need(not (chosen and disable),'Choose specific motifs or disable the recipe motifs')
    for mark in sorted(chosen):
        need(MOTIFS.get(mark)==outfit,'Incompatible outfit for motif '+mark)
    return {mark.replace('-','_'):not disable and outfit==owner and
            (mark in chosen or mark.replace('-','_') in extras) for mark,owner in MOTIFS.items()}

def embellishments(hair,outfit,recipe,*,earmuffs=False,earphones=False,clips=False,
                   bolt=False,no_headset=False,no_clips=False,no_bolt=False,
                   bag=False,no_bag=False,goggles=False,no_goggles=False):
    """Only the named set asks for its signature accessory. Mix-and-match starts plain."""
    need(not ((earmuffs or earphones) and no_headset),'Conflicting headwear options')
    need(not (clips and no_clips),'Conflicting clip options')
    need(not (bolt and no_bolt),'Conflicting jacket options')
    need(not earmuffs or hair=='pony','--earmuffs applies to pony')
    need(not no_headset or hair in ('waves','pony','bob','shag'),'--no-headset applies to hair compatible with headphones or earmuffs')
    need(not (clips or no_clips) or hair=='bob','--clips and --no-clips apply to bob')
    need(not (bolt or no_bolt) or outfit=='varsity','--bolt and --no-bolt apply to varsity')
    need(not (bag and no_bag),'Conflicting bag options')
    need(not (goggles and no_goggles),'Conflicting goggle options')
    need(not (bag or no_bag) or outfit in ('knit','field'),'This bag belongs to knit or field')
    need(not (goggles or no_goggles) or hair=='curls','Goggles use the curls attachment')
    _,extras=recipe_data(recipe)
    return dict(earmuffs=hair=='pony' and (earmuffs or 'earmuffs' in extras) and not no_headset,
                headset=hair=='waves' and (earphones or 'headset' in extras) and not no_headset,
                clips=hair=='bob' and (clips or 'clips' in extras) and not no_clips,
                varsity_bolt=outfit=='varsity' and (bolt or 'varsity_bolt' in extras) and not no_bolt,
                bag=outfit in ('knit','field') and (bag or 'bag' in extras) and not no_bag,
                goggles=hair=='curls' and (goggles or 'goggles' in extras) and not no_goggles)

def prepare(a):
    picked,extras=recipe_data(a.recipe)
    default_dots=0
    if a.op=='demo' or a.recipe:
        components.activate('examples')
        from example_sets import DEMO_DEFAULT,FRECKLES
        picked=picked or DEMO_DEFAULT
        default_dots=FRECKLES
    picked=picked or (None,None,'neutral')
    a.hair=a.hair or picked[0]
    a.outfit=a.outfit or picked[1]
    a.mood=a.mood or picked[2]
    need(a.hair and a.outfit,'Choose either --recipe or both --hair and --outfit')
    if 'glasses' in extras and a.hair=='shag' and not a.no_glasses:a.glasses=True
    need(not(a.glasses and a.no_glasses),'Conflicting glasses options')
    choices=embellishments(a.hair,a.outfit,a.recipe,earmuffs=a.earmuffs,earphones=a.earphones,
              clips=a.clips,bolt=a.bolt,bag=a.bag,no_bag=a.no_bag,goggles=a.goggles,no_goggles=a.no_goggles,no_headset=a.no_headset,no_clips=a.no_clips,no_bolt=a.no_bolt)
    choices.update(motifs(a.outfit,extras,a.motif,a.no_motifs))
    if a.earphones and a.hair not in ('bob','shag','waves'):
        raise ValueError("Start with bob/shag for earphones, or fit the bridge and pads by hand in monitors.py.")
    if a.glasses and a.hair!='shag':raise ValueError("The round frame is fitted to shag. For another hairline fit a custom frame.")
    if a.op=='demo':
        out=a.out.expanduser().resolve()
        need(not out.exists() and out!=io.SKILL and io.SKILL not in out.parents,'Choose a fresh demo directory outside this package')
        components.activate('examples')
        from example_sets import context
        ctx=context(a)
    else:
        j=io.resolve_job(a.job.expanduser(),check=True);ctx=j.data
        need(not j.history['done'] and not j.history['pending'],'Create the scaffold before R0. Edit later rounds in your own model folder.')
        need(not ctx.get('design'),'Atelier requires an empty design. Existing builders and controls are protected.')
        need(j.entry.read_bytes()==(io.SKILL/'assets'/'starter.py').read_bytes(),'Starter was modified. Preserve the project and use a new job.')
        need(set(p.name for p in j.entry.parent.iterdir())=={j.entry.name},'Use a fresh starter for atelier')
        need(all(k in ctx['measure']['points'] for k in ('chin','eye_l','eye_r')),'Measure chin, eye_l, eye_r on the same primary view')
    seed=a.seed if a.seed is not None else int(hashlib.sha256(ctx['id'].encode()).hexdigest()[:7],16)
    d=plan(ctx,a.hair,a.outfit,a.mood,a.earphones and a.hair!='waves',a.glasses,not a.no_clips,seed)
    if a.lower and a.lower!=a.outfit:
        d['lower_fit']=align_lower(a.outfit,a.lower)
        d['lower']=a.lower
    if a.board:
        d['board']=dict(at=[-85.,-59.,.14],tilt=[0.,4.,-12.],scale=1.0)
        d['cameras']['deck']=[[-84.,-61.,182.],112.,-22.,7.]
        d['limits'][0]=[131.,350.]
    d.update(choices)
    d['forge_builder']='atelier'
    dots=a.freckles if a.freckles is not None else default_dots
    need(0<=dots<=800,'Use a nonnegative freckle attempt count up to 800 per cheek')
    d['face']['dots']=dots
    if a.op!='demo':
        missing=[x for x in ('iris_l','iris_r','brow_l','brow_r','corner_l','corner_r') if x not in ctx['measure']['points']]
        if missing:print('UNMEASURED',', '.join(missing),'- review these features, do not infer them from another character.')
        print('PROFILE',a.hair,a.outfit,a.mood,'extras',[k for k,v in choices.items() if v],'freckles',dots)
    if a.hair in ('waves','spikes'):
        d['groom_origin']=[0.,-.45,53.1];d['groom_scale']=[1.034,1.035,1.012];d['density']=1.
    ctx['design']=d
    if a.op=='demo':
        st.find_blender(a.blender)
        out.mkdir(parents=True);folder=out/'model';folder.mkdir()
        copy_parts(folder,d,'sculpt.py')
        io.write(out/'settings.json',ctx)
        return bake(out,a)
    import tempfile
    with tempfile.TemporaryDirectory(dir=j.folder,prefix='forge-') as scratch:
        tmp=Path(scratch)
        copy_parts(tmp,d,j.entry.name)
        created=[];orig=j.entry.read_bytes()
        try:
            for f in tmp.glob('*.py'):
                if f.name==j.entry.name:continue
                dest=j.entry.parent/f.name
                need(not dest.exists(),'Reserved module name')
                shutil.copyfile(f,dest);created.append(dest)
            os.replace(tmp/j.entry.name,j.entry)
            io.replace(j.job,ctx)
        except Exception:
            j.entry.write_bytes(orig)
            for f in created:f.unlink(missing_ok=True)
            raise
    print('SCAFFOLD',j.entry.parent,'\nPARAMETERS',j.job,'\nEdit before probe. No review was created.')
def entry(argv):
    p=argparse.ArgumentParser(prog='workflow.py '+argv[0],description=__doc__)
    if argv[0]=='atelier':
        p.add_argument('--job',required=True,type=Path)
    else:
        p.add_argument('--blender');p.add_argument('--out',type=Path,required=True)
        p.add_argument('--threads',type=int,default=6);p.add_argument('--device',default='auto')
        p.add_argument('--looks',choices=('clay','color','both'),default='both')
        p.add_argument('--size',type=int,default=720);p.add_argument('--samples',type=int,default=8)
        p.add_argument('--views',default='hero,portrait')
        p.add_argument('--palette',action='append',metavar='ROLE=RRGGBB',help='repeat for more swatches')
    p.add_argument('--recipe',help='explicitly choose a recipe from the optional examples pack')
    p.add_argument('--motif',action='append',choices=tuple(MOTIFS),help='explicit optional trim on track, denim or field')
    p.add_argument('--no-motifs',action='store_true',help='omit the original motif of an example')
    p.add_argument('--bag',action='store_true',help='add a satchel for knit or field')
    p.add_argument('--no-bag',action='store_true')
    p.add_argument('--goggles',action='store_true',help='add ski goggles and snow details for curls')
    p.add_argument('--no-goggles',action='store_true')
    p.add_argument('--freckles',type=int,metavar='COUNT',help='attempts per cheek, plain mix-and-match jobs default to zero')
    p.add_argument('--hair',choices=tuple(HAIR))
    p.add_argument('--outfit',choices=tuple(OUTFIT),help='upper pattern with matching lower, or integrated suit')
    p.add_argument('--lower',choices=tuple(LOWERS),help='replace the trousers and footwear of a separable outfit')
    p.add_argument('--mood',choices=tuple(MOODS))
    p.add_argument('--no-glasses',action='store_true')
    p.add_argument('--earphones',action='store_true')
    p.add_argument('--board',action='store_true',help='include the editable maple deck, wheels and trucks')
    p.add_argument('--glasses',action='store_true')
    p.add_argument('--no-headset',action='store_true',help='omit the fitted waves headphones or pony earmuffs')
    p.add_argument('--earmuffs',action='store_true',help='include shearling earmuffs with pony')
    p.add_argument('--clips',action='store_true',help='include the standard pair of clips with bob')
    p.add_argument('--bolt',action='store_true',help='add the embroidered lightning patch to varsity')
    p.add_argument('--no-bolt',action='store_true',help='omit the varsity lightning patch')
    p.add_argument('--no-clips',action='store_true')
    p.add_argument('--seed',type=int)
    a=p.parse_args(argv[1:]);a.op=argv[0]
    if a.op=='demo':
        need(128<=a.size<=8192 and 1<=a.samples<=2048 and 1<=a.threads<=512,'Check size, samples and threads')
    return prepare(a)
