"""Carry the approved procedural sculpture to another workstation, without the reference image.
The bundle contains Python. Rebuilding is opt-in and requires a separate review of that code.
"""
import argparse
import subprocess
import re
import shutil
import sys
import tempfile
from pathlib import Path
import project_io as io
import studio_utils as st
def bake(folder,a):
    """Replay a trusted flat project using only its local builder and the core SDK."""
    import os
    app=st.find_blender(a.blender)
    cmd=[str(app),'-b','--factory-startup','--disable-autoexec','-t',str(a.threads),
         '--python-exit-code','1','-P',str(io.HERE/'replay_job.py'),'--',str(folder),
         a.device,a.looks,str(a.size),str(a.samples),a.views]
    r=subprocess.run(cmd,env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1'))
    need(not r.returncode,'Could not rebuild the trusted model. The diagnostic files remain in the new folder.')
    print('REPLAY' if (folder/'recipe.json').is_file() else 'DEMO',folder/'proof.json')

need=st.need
FORMAT='character-forge-recipe-1'
INFO='recipe.json'

def fresh(folder,origin):
    dest=folder.expanduser().resolve()
    need(not dest.exists() and dest not in (origin,io.SKILL) and origin not in dest.parents and io.SKILL not in dest.parents,
         'Choose a new folder outside the project, recipe and installed Skill')
    return dest

def tree(folder):
    hashes={}
    for p in sorted(folder.rglob('*')):
        n=p.relative_to(folder).as_posix()
        need(not p.is_symlink() and p.resolve()==p,'Localize linked files before exporting')
        if p.is_dir():
            need(n=='model','Only a flat Python project can be rebuilt')
            continue
        if n==INFO:continue
        need(p.is_file() and (n in ('settings.json','surface.json','surface.bin') or re.fullmatch(r'model/[^/\\:]+\.py',n)),
             'A recipe can contain only settings and the model Python files')
        need(n.casefold() not in {s.casefold() for s in hashes},'Case collision')
        hashes[n]=io.sha(p)
    return hashes

def check(root):
    m=io.read(io.child(root,INFO))
    need(m['format']==FORMAT,'Unknown recipe format')
    files=tree(root)
    need(m['files']==files and 'settings.json' in files and m['fingerprint']==io.fingerprint(files),
         'Recipe contents have changed. Use a fresh copy of the exported recipe.')
    data=io.read(root/'settings.json')
    entry=io.child(root,data['builder'])
    need(entry.parent==root/'model' and data['builder'] in files,'Missing builder entry')
    need(('surface.json' in files)==('surface.bin' in files)==m.get('surfaces',False),'Incomplete geometry reference')
    need(m['looks'] in ('clay','both') and data['id']==m['id'],'Invalid character metadata')
    return m,data

def export(a):
    from workflow import audit_history
    j=io.resolve_job(a.job.expanduser(),check=True)
    need(not j.history['pending'],'Finish the review before exporting')
    rows=audit_history(j,complete=True)
    need(len(rows)>=3 and rows[-1][2]['decision']=='accept','Use an accepted project with two real corrections')
    location,report,record=rows[-1]
    need(io.scope(j)==report.get('looks','both'),'Finish the new material stage before exporting')
    snap=io.child(location,'source')
    source=io.child(snap,j.entry.parent.name)
    need(io.current_config(j)==report['config'] and io.tree_hash(source)==io.tree_hash(j.entry.parent)
         and all(io.sha(io.child(snap,f.name))==io.sha(f) for f in (j.job,j.study_file)),
         'Restore the exact reviewed project before exporting')
    target=fresh(a.out,j.folder)
    metadata={k:j.data[k] for k in ('id','height_m','design','measure','brief')}
    study=io.read(j.study_file)
    metadata['study']={k:v for k,v in study.items() if k not in ('contract','source_sha256')}
    metadata['builder']='model/'+j.entry.name
    metadata['lock']={k:report[k] for k in ('rig','plan','detailed')}
    target.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=target.parent,prefix='recipe-') as stage:
        folder=Path(stage)/'package'
        (folder/'model').mkdir(parents=True)
        for p in source.iterdir():
            need(not p.is_symlink() and p.resolve()==p and p.is_file() and p.suffix=='.py',
                 'Only a self-contained, flat Python model directory is supported')
            shutil.copyfile(p,folder/'model'/p.name)
        io.write(folder/'settings.json',metadata)
        inv={look:scene['inventory'] for look,scene in report['scenes'].items()}
        if not a.code_only:
            source_blend=io.child(location,report['scenes']['clay']['file'])
            cmd=[str(st.find_blender(a.blender)),'-b','--factory-startup','--disable-autoexec',
                 '-t',str(report['threads'] or 6),'--python-exit-code','1','-P',
                 str(io.HERE/'surface_proof.py'),'--',str(source_blend),str(folder),inv['clay']['geometry']]
            need(not subprocess.run(cmd).returncode,'Reference capture failed. Use the original Blender version or --code-only.')
        files=tree(folder)
        io.write(folder/INFO,dict(format=FORMAT,id=j.name,original_blender=report['blender'],
            threads=report['threads'],looks=io.scope(j),expected=inv,surfaces=not a.code_only,
            files=files,fingerprint=io.fingerprint(files),source_matches_current_tools=io.session_hash(j)==report['contract']))
        check(folder)
        need(not target.exists(),'Destination changed during export')
        folder.rename(target)
    print('RECIPE',target)
    print('Includes project Python, measurements and brief. Inspect them before sharing. No reference image or prior renders copied.')

def rebuild(a):
    root=a.source.expanduser().resolve(strict=True)
    m,ctx=check(root)
    print('RECIPE',m['id'],m['original_blender'],m['looks'],len(m['files']),'files',m['fingerprint'],flush=True)
    if not m['source_matches_current_tools']:
        print('Exported from a project signed with another tool revision. Compare the new result to the approved masters.')
    if a.check:return
    need(a.out and a.trust_code,'Inspect the exported Python files first, then use --trust-code --out NEW_DIRECTORY to run them')
    dest=fresh(a.out,root)
    a.threads=int(m['threads'] or 6)
    a.looks=m['looks']
    if not a.views:
        plan=ctx['lock']['plan']
        detail='portrait' if 'portrait' in plan else io.detail_views(plan)[0]
        a.views=','.join(('front',detail,'back'))
    need(128<=a.size<=8192 and 1<=a.samples<=2048 and 1<=a.threads<=1024,'Invalid render settings')
    st.find_blender(a.blender)
    shutil.copytree(root,dest)
    check(dest)
    bake(dest,a)
    result=io.read(dest/'proof.json')
    rows={}
    need(result['test']=='rebuilt copy' and set(result['passes'])==set(m['expected']),'Missing look')
    for mode,p in result['passes'].items():
        actual=p['inventory']
        expected=m['expected'][mode]
        # Face order and floating point geometry can change across Blender / Python releases.
        row={k:actual[k]==expected[k] for k in ('geometry','topology','vertices','triangles','curves')}
        row['extent_drift_m']=max(abs(x-y) for key in ('lo','hi') for x,y in zip(actual[key],expected[key]))
        row['exact']=all(row[k] for k in ('geometry','topology','vertices','triangles','curves'))
        row['surface']=p.get('surface_check')
        row['compatible']=row['surface']['compatible'] if row['surface'] else row['exact']
        rows[mode]=row
        print('COMPARE',mode,'exact' if row['exact'] else 'within tolerance' if row['compatible'] else 'changed',row)
    same=all(v['exact'] for v in rows.values())
    portable=all(v['compatible'] for v in rows.values())
    io.write(dest/'comparison.json',dict(compatible=portable,id=m['id'],original_blender=m['original_blender'],
        local_blender=result['blender'],passes=rows,exact_geometry=same,
        note='This replay is not a signed art review. Inspect color, framing, and materials separately.'))
    print('REBUILT',dest/'comparison.json')
    need(portable,'Geometry differs from the approved inventory. Inspect comparison.json and use the same Blender build to retest.')
    need(not a.strict or same,'Raw geometry hashes differ. Compare within-tolerance results in comparison.json.')

def entry(argv):
    op=argv[0]
    p=argparse.ArgumentParser(prog='workflow.py '+op,description=__doc__)
    if op=='bundle':
        p.add_argument('--job',type=Path,required=True)
        p.add_argument('--code-only',action='store_true',help='smaller recipe, keeps hash comparison but omits per-vertex tolerance test')
        p.add_argument('--blender')
        p.add_argument('--out',type=Path,required=True)
    else:
        p.add_argument('--source',type=Path,required=True)
        p.add_argument('--strict',action='store_true',help='also require identical raw geometry and index hashes')
        p.add_argument('--out',type=Path)
        p.add_argument('--check',action='store_true',help='only check the manifest and hashes, do not execute any recipe code')
        p.add_argument('--trust-code',action='store_true',help='run the reviewed Python model with your account permissions')
        p.add_argument('--blender')
        p.add_argument('--device',default='auto')
        p.add_argument('--size',type=int,default=896)
        p.add_argument('--samples',type=int,default=16)
        p.add_argument('--views',help='comma-separated saved camera names, or none')
    a=p.parse_args(argv[1:])
    return export(a) if op=='bundle' else rebuild(a)
