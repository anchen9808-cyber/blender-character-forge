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
MOODS={'wary':(1.82,.41,11.1,-1.8,.51),'dry':(.55,.66,10.4,-.73,.26),
       'curious':(.36,4.02,13.12,.32,.11),'smirk':(1.27,1.05,11.4,1.62,.7),
       'cross':(3.67,.28,12.2,-2.1,1.2)}
# Fitting pairs use local pattern colors unless the new job supplies measured swatches.
RECIPES={
    'rain':('knots','rain','wary'),
    'skate':('cap','varsity','smirk'),
    'street':('spikes','field','cross'),
    'sport':('bob','track','dry'),
    'stereo':('waves','denim','dry'),
    'study':('shag','knit','wary'),
    'alpine':('curls','puffer','cross'),
    'frost':('pony','fleece','smirk')}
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
        off=limit((iris[0]-pt[0])*unit,-.56*w,.56*w) if iris else (-4.65 if mood!='curious' else 3.2)
        iz=limit((pt[1]-iris[1])*unit,-1.65,4.47) if iris else 2.76
        x=k*half;top=eye_z+(drop-crown)*.48
        pupils[str(k)]=[x,w,x+off,eye_z+iz,6.81,top,slant+.18*k,crown,drop]
        brow_z=top+10.2+(.93 if k>0 else -.32)+(2.7 if k>0 and mood in ('curious','smirk')else 0.)
        arc=[(-1.08,1.43,.032),(-1.,-.33,.92),(-.854,-1.,1.84),(-.51,-.27,1.48),
             (.15,2.68+.96*glower,1.29),(.65,3.95+.51*glower,1.05),(.96,3.2,.637),(1.17,1.39,.051)]
        curve=[[x+k*u*w,brow_z+v,r] for u,v,r in arc]
        brows[str(k)]=curve if k>0 else curve[::-1]
    face=dict(org=[pos,-1.,z0],tilt=[.8,cant,yaw],scale=[scale_x,.975,1.],
              jaw=.07,jaw_blend=1.,volume=.974,neck=1.,neck_x=pos*.67,
              ear=[54.58,-5.86,27.,13.03,12.6,39.5],nose=[0.,nose_z,.908,.946,.929],
              dots=151,lip=[.18,mouth_z,8.28,smile,1.17 if mood=='smirk' else .03,.111],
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
    return dict(body=body,seed=seed,hair=hair,outfit=outfit,mood=mood,face=face,head_scale=[s]*3,
        groom_plane=plane,finish=True,finish_profile=profile,chips={},earphones=earphones,
        glasses=glasses,clips=clips,span=1.16,cameras=cams,
        limits=[[113,304],[82,288],[z0+.64*s*hair_h,z0+1.49*s*hair_h]],lighting='neutral')
def assembly(d,entry):
    # Never mutate a module in the installed Skill or overwrite a hand-written job.
    hmod,hfun,paint,*_=HAIR[d['hair']]
    umod,ufun,lmod,lfun,_=OUTFIT[d['outfit']]
    sources={}
    for directory in [LIB/'core',LIB/'cuts'/d['hair'],LIB/'wear'/d['outfit']]:
        for f in directory.glob('*.py'):
            if f.name.endswith('_dye.py'):continue
            need(f.name not in sources,'Duplicate module '+f.name)
            sources[f.name]=f
    if lmod:sources['cloth_paint.py']=LIB/'wear'/d['outfit']/(d['outfit']+'_dye.py')
    if paint:sources['groom_paint.py']=LIB/'wear'/paint/(paint+'_dye.py')
    need(entry.casefold() not in {n.casefold() for n in list(sources)+['parts.py','custom.py']},
         'Choose an ID that differs from the module names, e.g. Figure01')
    spec=f'from {hmod} import {hfun} as hair\nfrom {umod} import {ufun} as outerwear\n'
    spec+=f'from {lmod} import {lfun} as legwear\n' if lmod else 'legwear=None\n'
    return sources,{'parts.py':spec,entry:'from character import build\n'}

def copy_parts(target,d,entry):
    sources,generated=assembly(d,entry)
    for name in (*sources,*generated):
        need(not (target/name).exists(),'Cannot replace existing model code')
    for name,f in sources.items():shutil.copyfile(f,target/name)
    for name,content in generated.items():(target/name).write_text(content,encoding='utf-8',newline='\n')

def prepare(a):
    picked=RECIPES[a.recipe] if a.recipe else ('shag','varsity','wary') if a.op=='demo' else (None,None,'wary')
    a.hair=a.hair or picked[0]
    a.outfit=a.outfit or picked[1]
    a.mood=a.mood or picked[2]
    need(a.hair and a.outfit,'Choose either --recipe or both --hair and --outfit')
    if a.recipe=='study' and a.hair=='shag' and not a.no_glasses:a.glasses=True
    need(not(a.glasses and a.no_glasses),'Conflicting glasses options')
    need(not(a.earphones and a.no_headset),'Conflicting headphone options')
    need(not a.no_headset or a.hair=='waves','--no-headset applies to waves')
    need(not a.no_clips or a.hair=='bob','--no-clips applies to bob')
    if a.earphones and a.hair not in ('bob','shag','waves'):
        raise ValueError("Start with bob/shag for earphones, or fit the bridge and pads by hand in monitors.py.")
    if a.glasses and a.hair!='shag':raise ValueError("The round frame is fitted to shag. For another hairline fit a custom frame.")
    if a.op=='demo':
        out=a.out.expanduser().resolve()
        need(not out.exists() and HERE.parent not in out.parents,'Choose a fresh demo directory outside this package')
        ctx=dict(id='StudioTest',height_m=1.0,builder='model/sculpt.py',measure=dict(axis_x=180,top=0,bottom=500,
             points=dict(chin=[179,166],eye_l=[149,134],eye_r=[202,126],iris_l=[145,132],iris_r=[198,124],nose=[180,141],mouth=[180,151])),
             brief=dict(pose='静态造型测试，检查正面和背面。',scale_source='示范尺寸为一米，未使用客户照片。',
                 palette=dict(outer='20564f',bottom='647884',accent='e6a551',shoes='643d31',hair='391f1e',iris='654329')))
        if a.recipe:ctx['brief']['palette']={}
        if a.palette:
            for code in a.palette:
                key,sep,v=code.partition('=')
                need(sep and key in {'outer','bottom','shoes','bag','accent','hair','root','tip','iris','skin','lip','freckle','inner','headset','rib','clip','laces','sole','drawstring'},'Use --palette outer=225044')
                st.linear(v)
                ctx['brief']['palette'][key]=v.lstrip('#')
        if a.recipe=='stereo':
            ctx['measure']['points'].update(eye_l=[147,123],eye_r=[200,134],iris_l=[141,122],iris_r=[195,132],nose=[171,141],mouth=[170,151],chin=[170,166])
        if a.recipe=='street':
            ctx['measure']['points'].update(eye_l=[144,137],eye_r=[196,122],iris_l=[148,137],iris_r=[197,123],nose=[176,141],mouth=[177,151],chin=[179,166])
    else:
        j=io.resolve_job(a.job.expanduser(),check=True);ctx=j.data
        need(not j.history['done'] and not j.history['pending'],'Create the scaffold before R0. Edit later rounds in your own model folder.')
        need(not ctx.get('design'),'Atelier requires an empty design. Existing builders and controls are protected.')
        need(j.entry.read_bytes()==(LIB.parent/'starter.py').read_bytes(),'Starter was modified. Preserve the project and use a new job.')
        need(set(p.name for p in j.entry.parent.iterdir())=={j.entry.name},'Use a fresh starter for atelier')
        need(all(k in ctx['measure']['points'] for k in ('chin','eye_l','eye_r')),'Measure chin, eye_l, eye_r on the same primary view')
    seed=a.seed if a.seed is not None else int(hashlib.sha256(ctx['id'].encode()).hexdigest()[:7],16)
    d=plan(ctx,a.hair,a.outfit,a.mood,a.earphones and a.hair!='waves',a.glasses,not a.no_clips,seed)
    if a.board:
        d['board']=dict(at=[-85.,-59.,.14],tilt=[0.,4.,-12.],scale=1.0)
        d['cameras']['deck']=[[-84.,-61.,182.],112.,-22.,7.]
        d['limits'][0]=[131.,350.]
    if a.hair=='waves':d['headset']=not a.no_headset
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
def bake(folder,a):
    app=st.find_blender(a.blender)
    cmd=[str(app),'-b','--factory-startup','--disable-autoexec','-t',str(a.threads),
         '--python-exit-code','1','-P',str(HERE/'atelier_test.py'),'--',str(folder),
         a.device,a.looks,str(a.size),str(a.samples),a.views]
    r=subprocess.run(cmd,env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1'))
    need(not r.returncode,'Test build failed. Keep the output directory for diagnosis.')
    print('REPLAY' if (folder/'recipe.json').is_file() else 'DEMO',folder/'proof.json')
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
    p.add_argument('--recipe',choices=tuple(RECIPES))
    p.add_argument('--hair',choices=tuple(HAIR))
    p.add_argument('--outfit',choices=tuple(OUTFIT))
    p.add_argument('--mood',choices=tuple(MOODS))
    p.add_argument('--no-glasses',action='store_true')
    p.add_argument('--earphones',action='store_true')
    p.add_argument('--board',action='store_true',help='include the editable maple deck, wheels and trucks')
    p.add_argument('--glasses',action='store_true')
    p.add_argument('--no-headset',action='store_true',help='remove the fitted headset from the waves pattern')
    p.add_argument('--no-clips',action='store_true')
    p.add_argument('--seed',type=int)
    a=p.parse_args(argv[1:]);a.op=argv[0]
    if a.op=='demo':
        need(128<=a.size<=8192 and 1<=a.samples<=2048 and 1<=a.threads<=512,'Check size, samples and threads')
    return prepare(a)
