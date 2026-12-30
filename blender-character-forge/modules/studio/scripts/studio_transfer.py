"""Export a signed atelier project or a successfully rebuilt recipe to an offline Forma gallery."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import project_io as io
import studio_utils as st

need=io.need
STUDIO=Path(__file__).resolve().parents[1]/'assets'/'studio'

def companion(path):
    if path:return path.expanduser().resolve(strict=True)
    root=io.SKILL.parent/'blender-forma'
    manifest=root/'SHA256SUMS'
    need(manifest.is_file() and not root.is_symlink() and io.sha(manifest)=='9d0f613ec8249e6cfec980655c1973454a8cdba5cbbc197c31d2f5dbcc5915a4',
         'Use the matched sibling blender-forma, or provide --forma with a trusted install')
    files={line[66:]:line[:64] for line in manifest.read_text(encoding='utf8').splitlines()}
    for rel,checksum in files.items():
        need(io.sha(io.child(root,rel))==checksum,'Changed companion file '+rel)
    for sub in ('scripts','assets/viewer'):
        for f in (root/sub).rglob('*'):
            need(not f.is_symlink() and (not f.is_file() or f.relative_to(root).as_posix() in files),
                 'Unexpected companion component '+str(f.name))
    return root.resolve()

def project(job):
    from workflow import audit_history
    j=io.resolve_job(job,check=True)
    rows=audit_history(j)
    need(rows and not j.history['pending'],'Complete and sign the art review before export')
    folder,r,review=rows[-1]
    need(review['decision']=='accept' and io.current_config(j)==r['config'] and
         io.sha(j.picture)==r['source'],'The current job is no longer the accepted revision')
    io.check_evidence(folder,r)
    need('color' in r['scenes'],'Use an approved color scene for the three-mode stage')
    scene=r['scenes']['color']
    return j.data,r['plan'],scene['inventory'],io.child(folder,scene['file']),io.child(folder,r['renders']['color.front']['file'])

def rebuilt(folder):
    manifest=io.read(folder/'recipe.json')
    files=manifest['files']
    need('settings.json' in files and io.fingerprint(files)==manifest['fingerprint'],'Invalid recipe manifest')
    for name,digest in files.items():
        need(io.sha(io.child(folder,name))==digest,'Changed recipe component '+name)
    data=io.read(folder/'settings.json')
    proof=io.read(folder/'proof.json')
    comp=io.read(folder/'comparison.json')
    need(comp['compatible'] and comp['id']==data['id']==manifest['id'] and proof['test']=='rebuilt copy'
         and proof['settings_sha256']==files['settings.json'],'Rebuild the recipe and run its geometry comparison first')
    need('color' in proof['passes'] and comp['passes']['color']['compatible'],'Need the verified color scene')
    info=proof['passes']['color']
    model=io.child(folder,info['blend'])
    need(io.sha(model)==info['sha256'],'Changed rebuilt scene')
    for k in ('vertices','triangles','curves'):
        need(info['inventory'][k]==manifest['expected']['color'][k],'Changed inventory '+k)
    expected=manifest['expected']['color']
    if any(info['inventory'][k]!=expected[k] for k in ('topology','geometry')):
        test=info.get('surface_check') or {}
        need(manifest.get('surfaces') and test.get('compatible') and test.get('checked_vertices')==expected['vertices']
             and test==comp['passes']['color']['surface'] and test['max_vertex_error_m']<=test['tolerance_m']
             and not test['different_parts'],'A differing mesh needs a full surface comparison')
        print('Using a within-tolerance rebuild. Confirm small details visually.')
    return data,data['lock']['plan'],info['inventory'],model,folder/'color-front.png'

def source(inputs,label):
    data,plan,inv,file,_poster=inputs
    design=data['design']
    ident=data['id']
    need(re.fullmatch(r'[A-Za-z0-9_-]+',ident) and 'finish_profile' in design,
         'This display shader is for Character Forge atelier projects')
    palette=data['brief']['palette']
    dyes=[palette.get(key,palette['hair']).lstrip('#') for key in ('root','hair','tip','tip')]
    need(all(re.fullmatch(r'[A-Fa-f0-9]{6}',d) for d in dyes),'Use six digit hair colors')
    marks={k:design['face'][k] for k in ('nose','lip','gaze')}
    return dict(id=1,key=ident,name=label or ident,collection='Character · '+ident,
        source=str(file),faces=inv['triangles'],height=inv['height'],hash=io.sha(file),
        plan=plan,profile=int(design['finish_profile']),marks=marks,dyes=dyes)

def detail_views(plan,metadata,centers,anchors):
    lo=metadata['lo']
    hi=metadata['hi']
    height=hi[1]-lo[1]
    views=[]
    for key,title,scale in [('eyes','眼神',.93),('mouth','嘴角',.97),('crown','发顶',1.04),
                            ('rear','后发',1.18),('contact','衣料',.94),('boots','鞋履',1.06)]:
        if key not in plan:continue
        shot=plan[key]
        x,y,z=shot['target']
        anchor={'mouth':'mouth','crown':'pin'}.get(key)
        if anchor and anchor in anchors:
            need(isinstance(anchors[anchor],list) and len(anchors[anchor])==3,'Malformed focus entry')
            label,part,_method=anchors[anchor]
            need(part in centers,'Unknown detail target '+part)
            x,y,z=centers[part]
            if anchor=='pin':
                title,scale=label,1.80
        elif key=='mouth' and 'Lip crease' in centers:
            x,y,z=centers['Lip crease']
        elif key=='crown':
            z-=height*.064
        elif key=='boots':
            z=max(z,height*.105)
        center=[round(min(1.,max(0.,(v-l)/(h-l))),6) for v,l,h in zip((x,z,-y),lo,hi)]
        views.append(dict(name=title,center=center,zoom=round(max(1.,min(11.,height/shot['span']*scale)),3),
                          angles=[shot['az'],shot['el']]))
    return views

def adapt(html):
    # Fail explicitly if the companion viewer's interface has changed.
    pos=html.rfind('<script>')
    need(pos>=0,'Unsupported Forma single file layout')
    head,tail=html[:pos],html[pos:]
    shader=(STUDIO/'lighting.js').read_text(encoding='utf8')
    # Use the in-project neutral clay stage and keep the strands sampled on standard-DPI monitors.
    old='#83919a 0%,#50616e 58%,#293745'
    head=head.replace(old,'#536e7a 0%,#304b59 70%,#233e4a 100%')
    supersample='''const context=renderer.getContext(),dbg=context.getExtension('WEBGL_debug_renderer_info');
 const software=dbg&&/SwiftShader|llvmpipe|Microsoft Basic Render/.test(context.getParameter(dbg.UNMASKED_RENDERER_WEBGL));
 const budget=software?1540000:(W<700?3900000:8500000);
 renderer.setPixelRatio(Math.min(Math.max(devicePixelRatio||1,software?1:2),Math.sqrt(budget/(W*H))));'''
    begin,end=tail.find('function lights(){'),tail.find('function modeTo(value){')
    need(0<=begin<end and tail[begin:end].count('function ')==1,'Unsupported Forma lighting block')
    tail=tail[:begin]+'function lights(){setupStudioLights()}\n'+tail[end:]
    bindings=[
        ('renderer.setPixelRatio(Math.min(devicePixelRatio||1,2,Math.sqrt(4000000/(W*H))));',supersample),
        ('function materialPair(m){',shader+'\nfunction materialPair(m){'),
        ('cache.set(mat,materialPair(mat))','cache.set(mat,studioPair(mat,ob))'),
        ("renderer.toneMappingExposure=mode==='clay'?1.03:.99;","stageMode(mode);"),
        ('const enabled=items.length<=8&&items.reduce((n,c)=>n+c.triangles,0)<=1450000;',
         'const enabled=false;') ]
    for pattern,value in bindings:
        need(tail.count(pattern)==1,'Unsupported Forma viewer. Missing hook '+pattern[:36])
        tail=tail.replace(pattern,value,1)
    return head+tail

def invoke(app,script,threads,*args):
    subprocess.run([str(app),'-b','--factory-startup','--disable-autoexec','-t',str(threads),
        '--python-exit-code','1','-P',str(script),'--',*map(str,args)],check=True,
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1'))

def publish(folder,app,forma,out,poster,sheet,glb,threads,anchors):
    item=io.read(folder/'sources.json')[0]
    mesh=folder/'glb'/'studio'/'1.glb'
    metadata=io.read(mesh.with_suffix('.json'))
    need(io.sha(mesh)==metadata['sha'],'Incomplete studio export')
    centers={e['name']:e['center'] for e in io.read(folder/'meta'/'1.json')['work']}
    asset=dict(name=item['name'],source=str(mesh),details=detail_views(item['plan'],metadata,centers,anchors))
    if item.get('note'):asset['note']=item['note']
    if poster.is_file():asset['poster']=str(poster)
    if sheet:asset['reference']=str(sheet)
    conf=folder/'exhibit.json'
    io.write(conf,dict(title=item['name']+' · 角色展台',assets=[asset]))
    raw=folder/'offline.html'
    invoke(app,forma/'scripts'/'forma.py',threads,'build','--config',conf,'--single',raw)
    text=adapt(raw.read_text(encoding='utf8'))
    with out.open('x',encoding='utf8',newline='\n') as target:
        target.write(text)
    if glb:
        with mesh.open('rb') as src,glb.open('xb') as dst:shutil.copyfileobj(src,dst)
    print('STUDIO',out,metadata['tri'],'triangles',metadata['materials'],'materials',metadata['tex'],'textures')

def entry(argv):
    p=argparse.ArgumentParser(description=__doc__)
    args=p.add_mutually_exclusive_group(required=True)
    args.add_argument('--job',type=Path)
    args.add_argument('--source',type=Path,help='Directory produced by rebuild, not the original recipe')
    p.add_argument('--label')
    p.add_argument('--note',help='Optional short caption for the viewer')
    p.add_argument('--anchors',type=Path,help='Optional match anchors for a precise pin or mouth target')
    p.add_argument('--forma',type=Path,help='Trusted local blender-forma Skill root')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--sheet',type=Path)
    p.add_argument('--glb',type=Path)
    p.add_argument('--blender')
    p.add_argument('--samples',type=int,default=64)
    p.add_argument('--device',default='auto',choices=('auto','cpu','cuda','optix','metal','hip','oneapi'))
    p.add_argument('--threads',type=int,default=min(10,os.cpu_count() or 1))
    p.add_argument('--quality',type=float,default=1.98,help='Web mesh density scale, 0.8 to 3.0')
    a=p.parse_args(argv)
    need(8<=a.samples<=512 and .8<=a.quality<=3 and 1<=a.threads<=1024,'Invalid lighting or mesh settings')
    app=st.find_blender(a.blender)
    forma=companion(a.forma)
    anchors=io.read(a.anchors.expanduser()) if a.anchors else {}
    need(isinstance(anchors,dict),'Expected an object in the anchor file')
    need((forma/'scripts'/'forma.py').is_file(),'Provide the companion blender-forma directory')
    inputs=project(a.job.expanduser()) if a.job else rebuilt(a.source.expanduser().resolve(strict=True))
    item=source(inputs,a.label)
    if a.note:item['note']=a.note
    sheet=a.sheet.expanduser().resolve(strict=True) if a.sheet else None
    if sheet:need(sheet.is_file() and sheet.suffix.lower() in ('.jpg','.jpeg','.png','.webp'),'Expected a sheet image')
    out=a.out.expanduser().resolve()
    glb=a.glb.expanduser().resolve() if a.glb else None
    for path,ext in ((out,'.html'),(glb,'.glb')):
        if not path:continue
        need(path.suffix.lower()==ext and not path.exists() and io.SKILL not in path.parents and forma not in path.parents,
             'Choose a fresh '+ext+' path outside both Skills')
        path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='studio-',dir=out.parent) as tmp:
        folder=Path(tmp)
        io.write(folder/'sources.json',[item])
        invoke(app,STUDIO/'run_stage.py',a.threads,folder,a.device,a.samples,a.quality)
        publish(folder,app,forma,out,inputs[-1],sheet,glb,a.threads,anchors)

