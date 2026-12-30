"""Offline orbital proof from verified masters. Optional explicit bridge to an installed Blender Forma."""
from pathlib import Path
import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
import project_io as io
import studio_utils as st

HERE=Path(__file__).resolve().parent
need=st.need

def decode(folder,calibration):
    directory=folder.expanduser().resolve(strict=True)
    need(directory.is_dir(),"Use a final delivery directory or a demo folder with --calibration")
    items={}
    if calibration:
        d=io.read(directory/'proof.json')
        need(d['test']=='calibration only','Expected a separate demo')
        for mode,p in d['passes'].items():
            path=io.child(directory,p['blend'])
            need(p.get('sha256')==io.sha(path) and p['readback_delta']<=1.e-6,'Changed or outdated demo. Recreate it with demo.')
            items[mode]=path
        name=' · '.join(str(d[k]) for k in ('hair','outfit') if k in d) or d.get('name','Calibration')
        report=None
    else:
        from workflow import verify
        verify(directory)
        checks=io.read(next(directory.glob('*-checksums.json')))
        report=io.child(directory,next(k for k in checks if k.endswith('-result.json')))
        d=io.read(report)
        name=d['name']
        items={k:io.child(directory,v['file']) for k,v in d['scenes'].items()}
    need(items and set(items)<=set(io.MODES) and all(p.suffix.lower()=='.blend' for p in items.values()),
        'Missing master')
    return name,items,report

def guard(path):
    dest=path.expanduser().resolve()
    need(dest!=io.SKILL and io.SKILL not in dest.parents,'Keep files outside the installed package')
    return dest

def run_forma(opts,records,labels,modes,out,app):
    folder=opts.forma.expanduser().resolve(strict=True)
    tool=folder/'scripts'/'forma.py'
    need(tool.is_file() and (folder/'SKILL.md').is_file(),"Pass a trusted blender-forma skill directory")
    sources=[]
    for _,items,doc in records:
        # The v1 capture reader expects both masters. Send just the clay .blend for clay jobs.
        if doc and len(modes)==2:sources.append(str(doc))
        else:sources.append(str(items['color' if 'color' in modes else 'clay']))
    cmd=[str(app),'-b','--factory-startup','--disable-autoexec','--python-exit-code','1',
         '-P',str(tool),'--','build','--input',*sources,'--name',*labels,
         '--title',opts.title,'--blender',str(app),'--budget',str(opts.budget),'--single',str(out)]
    if opts.forma_original:
        need(subprocess.run(cmd).returncode==0 and out.is_file(),"Check the Blender Forma log and glTF exporter")
    else:
        from forma_output import collect,apply_view
        with tempfile.TemporaryDirectory(prefix='forge-live-',dir=out.parent) as stage:
            stage=Path(stage)
            raw=stage/'live.html'
            cmd[-1]=str(raw)
            files=[items[modes[-1]] for _,items,doc in records]
            table=collect(app,files,modes,stage/'swatches.json')
            need(subprocess.run(cmd).returncode==0 and raw.is_file(),"Check the Blender Forma log and glTF exporter")
            apply_view(raw,out,table)
    print('FORMA',out)

def orbit(path,mode,work,opts,app):
    source_hash=st.digest(path)
    key=io.fingerprint(dict(blend=source_hash,mode=mode,steps=opts.steps,size=opts.size,samples=opts.samples,
                          renderer=st.digest(HERE/'turntable.py'),studio=st.digest(HERE/'studio_utils.py'),
                          device=opts.device,binary=app.name,version=app.stat().st_mtime_ns))
    dest=io.child(work,key)
    finished=dest/'finished.json'
    if not finished.is_file():
        # A private temporary folder keeps interrupted renders separate from verified output.
        with tempfile.TemporaryDirectory(dir=work,prefix='orbit-') as td:
            frames=Path(td)/'frames'
            frames.mkdir()
            cmd=[str(app),'-b','--factory-startup','--disable-autoexec','-t',str(opts.threads),
                 '--python-exit-code','1','-P',str(HERE/'turntable.py'),'--',str(path),str(frames),
                 opts.device,str(opts.steps),str(opts.size),str(opts.samples),mode]
            need(subprocess.run(cmd).returncode==0 and source_hash==st.digest(path),'Turntable failed, or master changed')
            need(not dest.exists(),'Unexpected cache directory. Choose a fresh --cache folder.')
            frames.rename(dest)
    report=io.read(finished)
    need(report['mode']==mode and len(report['frames'])==opts.steps+2,'Incomplete turntable')
    images=[]
    for f in report['frames']:
        p=io.child(dest,f['file'])
        need(st.digest(p)==f['sha256'],'Changed frame. Choose a fresh --cache folder.')
        images.append(base64.b64encode(p.read_bytes()).decode('ascii'))
    return dict(fill=report['fill'],frames=images)

def entry(argv):
    p=argparse.ArgumentParser(prog='workflow.py show',description=__doc__)
    p.add_argument('--source',type=Path,action='append',required=True,help='one directory per character, repeat to add more')
    p.add_argument('--label',action='append',help='optional display name, repeat in source order')
    p.add_argument('--calibration',action='store_true',help='accept only separate demo results, never a pending project')
    p.add_argument('--title',default='角色工坊')
    p.add_argument('--looks',default='auto',choices=('auto','clay','color','both'))
    p.add_argument('--steps',type=int,default=16,choices=[8,12,16,24,32,36,48,72])
    p.add_argument('--size',type=int,default=900)
    p.add_argument('--samples',type=int,default=12)
    p.add_argument('--device',default='auto')
    p.add_argument('--threads',type=int,default=6)
    p.add_argument('--blender')
    p.add_argument('--out',type=Path,required=True,help='new standalone .html file')
    p.add_argument('--cache',type=Path,help='reuse complete frame sets after a checked render')
    p.add_argument('--forma',type=Path,help='use the specified trusted blender-forma package for live geometry')
    p.add_argument('--forma-original',action='store_true',help='keep the optional Forma renderer and default materials unmodified')
    p.add_argument('--budget',type=int,default=2600000,help='per-asset Forma mesh budget')
    a=p.parse_args(argv)
    need(not a.forma_original or a.forma,'--forma-original also needs --forma')
    out=guard(a.out)
    need(not out.exists() and out.suffix.lower()=='.html','Choose a new .html file')
    need(1<=len(a.source)<=8 and 256<=a.size<=4096 and 1<=a.samples<=2048 and
         1<=a.threads<=512 and a.budget>=0,'Check source count, resolution, samples, budget and thread count')
    records=[decode(v,a.calibration) for v in a.source]
    labels=a.label or [v[0] for v in records]
    need(len(labels)==len(records)==len(set(labels)) and all(x.strip() and len(x)<=45 for x in labels),
         'Give each source its own --label, in the same order')
    common=[k for k in io.MODES if all(k in items for _,items,_ in records)]
    modes=common if a.looks=='auto' else list(io.MODES) if a.looks=='both' else [a.looks]
    need(modes and set(modes)<=set(common),'Every selected look must exist for every source')
    app=Path(st.find_blender(a.blender))
    out.parent.mkdir(parents=True,exist_ok=True)
    if a.forma:return run_forma(a,records,labels,modes,out,app)
    data=dict(title=a.title,steps=a.steps,looks=modes,calibration=a.calibration,cast=[])
    with tempfile.TemporaryDirectory(prefix='turns-') as scratch:
        work=guard(a.cache) if a.cache else Path(scratch).resolve()
        work.mkdir(parents=True,exist_ok=True)
        for name,(_,items,_) in zip(labels,records):
            row=dict(label=name)
            for mode in modes:
                row[mode]=orbit(items[mode],mode,work,a,app)
            data['cast'].append(row)
    template=(io.SKILL/'assets'/'turntable.html').read_text(encoding='utf8')
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    need(template.count('__FORGE_DATA__')==1,'Invalid HTML template')
    with out.open('x',encoding='utf8',newline='\n') as handle:
        handle.write(template.replace('__FORGE_DATA__',payload))
    print('OFFLINE',len(records),'characters',modes,a.steps,'directions + high and low',out)
