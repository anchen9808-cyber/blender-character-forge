"""Declare optional capabilities. The neutral workflow never chooses a character or recipe."""
from __future__ import annotations
from pathlib import Path, PurePosixPath
import argparse
import json
import os
import shutil
import sys
import tempfile
import zipfile
import project_io as io
from studio_utils import need

ROOT=Path(__file__).resolve().parents[1]
VERSION='2.2-rc3'
# The order is also the dependency order. Only explicitly supported local code can be activated.
PACKS={
    'face':    ((), '同角度面部复核、取点引导及兼容曲面校准'),
    'atelier': (('face',), '风格化双眼人形的可编辑头部、发型、服装与着色起点'),
    'examples':(('atelier',), '明确点名才使用的整套示例、演示和校准图'),
    'studio':  (('atelier',), '兼容人形工程的精细 Forma 展台适配器'),
    'host':    ((), '可选本地会话环境工具')
}
COMMANDS={'facefit':'face','faceproof':'face','atelier':'atelier','demo':'examples',
          'studio':'studio','astra':'host'}

def folder(key):
    need(key in PACKS,'Unknown component '+str(key))
    return ROOT/'modules'/key

def present(key):
    return (folder(key)/'module.json').is_file()

def closure(wanted):
    selected=set()
    def add(key):
        if key in selected or key=='core':return
        need(key in PACKS,'Unknown component '+str(key))
        for other in PACKS[key][0]:add(other)
        selected.add(key)
    for name in wanted:add(name)
    return [key for key in PACKS if key in selected]

def ensure(key):
    for part in closure([key]):
        need(present(part),f'{key} requires modules/{part}. Select it from the modular distribution. The core remains available.')
    return folder(key)

def activate(key):
    """Use a fixed registry and add only the script search paths selected by the caller."""
    ensure(key)
    for part in closure([key]):
        path=folder(part)/'scripts'
        if path.is_dir() and str(path) not in sys.path:
            # Core imports take precedence over optional names.
            sys.path.insert(1,str(path))

def catalog(key='core'):
    root=ROOT if key=='core' else folder(key)
    descriptor='assets/core-files.json' if key=='core' else 'module.json'
    item=io.read(root/descriptor)
    need(item.get('id')==key and item.get('api')==VERSION,'Incompatible or misplaced catalog for '+key)
    expected=list(PACKS[key][0]) if key!='core' else []
    need(item.get('requires')==expected,'Incorrect dependencies in '+key)
    files=item.get('files')
    need(isinstance(files,list) and len(files)==len(set(files)) and descriptor not in files,'Bad file list for '+key)
    names=set()
    for name in [descriptor,*files]:
        path=io.child(root,name)
        need(name==PurePosixPath(name).as_posix() and path==root/name and path.is_file() and not path.is_symlink(),
             f'Missing or linked file in {key}: {name}')
        need(name.split('/',1)[0]!='modules','Nested dependencies are not portable')
        need(key=='core' or Path(name).name.lower()!='skill.md','An optional component cannot register a second skill')
        names.add(path.relative_to(ROOT).as_posix())
    return names

def all_files():
    packs=ROOT/'modules'
    if packs.exists():
        need(packs.is_dir() and not packs.is_symlink(),'Unexpected modules path')
        for item in packs.iterdir():
            if item.name in ('.DS_Store','Thumbs.db','__pycache__') or item.name.startswith('._'):continue
            need(item.name in PACKS and item.is_dir() and not item.is_symlink() and present(item.name),
                 'Incomplete or unexpected component '+item.name)
    names=catalog()
    for key in PACKS:
        if present(key):
            ensure(key)
            names.update(catalog(key))
    return names

def status():
    rows=[]
    for key in ['core',*PACKS]:
        installed=key=='core' or present(key)
        missing=[n for n in closure([key]) if not present(n)]
        dep,desc=PACKS.get(key,((),'通用量图、造型、评审、复建和交付'))
        files=catalog(key) if installed else []
        rows.append(dict(id=key,installed=installed,available=installed and not missing,
            requires=list(dep),missing=missing,files=len(files),bytes=sum((ROOT/n).stat().st_size for n in files),
            description=desc,guide=('SKILL.md' if key=='core' else '/'.join(('modules',key,'GUIDE.md'))) if installed else None))
    return rows

def split(destination,requested):
    """Create a new, independently installable skill directory or ZIP. Do not mutate the source."""
    from portable_check import scan
    scan()
    selection=[s.strip() for s in requested.split(',') if s.strip()]
    need(bool(selection),'Select core, all, or comma-separated component names')
    if selection==['all']:selection=[x for x in PACKS if present(x)]
    keys=closure(selection)
    names=catalog()
    for key in keys:
        ensure(key)
        names.update(catalog(key))
    dest=destination.expanduser().resolve()
    need(dest!=ROOT and ROOT not in dest.parents and not dest.exists() and not destination.expanduser().is_symlink(),
         'Choose an unused location outside the source Skill')
    package='blender-character-forge'
    archive=dest.suffix.lower()=='.zip'
    need(archive or dest.name==package,'Choose a new .zip file or a new directory named '+package)
    dest.parent.mkdir(parents=True,exist_ok=True)
    source={n:io.sha(ROOT/n) for n in sorted(names)}
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='forge-split-') as temp:
        target=Path(temp)/('package.zip' if archive else package)
        if archive:
            with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=8) as z:
                for n in sorted(names):
                    info=zipfile.ZipInfo(package+'/'+n,date_time=(2026,1,1,0,0,0))
                    info.create_system=3
                    info.external_attr=(0o100755 if n.endswith('.sh') else 0o100644)<<16
                    z.writestr(info,(ROOT/n).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=8)
            with zipfile.ZipFile(target) as z:
                need(z.testzip() is None and len(z.namelist())==len(names),'Package CRC or inventory mismatch')
                for n in names:need(z.read(package+'/'+n)==(ROOT/n).read_bytes(),'Copy mismatch '+n)
        else:
            for n in sorted(names):
                dst=target/n
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(ROOT/n,dst)
            need(io.tree_hash(target)==io.fingerprint(source),'Directory copy mismatch')
        need(not dest.exists() and all(io.sha(ROOT/n)==v for n,v in source.items()),'Input or target changed')
        if archive:
            with target.open('rb') as src,dest.open('xb') as tmp:
                shutil.copyfileobj(src,tmp)
        else:target.rename(dest)
    print('EXPORTED',dest,'+'.join(['core',*keys]),len(names),'files',io.fingerprint(source))

def entry(argv):
    p=argparse.ArgumentParser(prog='workflow.py '+argv[0])
    if argv[0]=='split':
        p.add_argument('--with',dest='parts',default='core',help='core, all, or comma-separated '+','.join(PACKS))
        p.add_argument('--out',type=Path,required=True)
        a=p.parse_args(argv[1:])
        return split(a.out,a.parts)
    p.add_argument('--json',action='store_true')
    args=p.parse_args(argv[1:])
    all_files()
    rows=status()
    if args.json:
        print(json.dumps(dict(version=VERSION,components=rows),ensure_ascii=False,indent=2))
        return
    print('Character Forge',VERSION)
    for r in rows:
        print('READY' if r['available'] else 'OPTIONAL',r['id'],r['description'],
              'requires '+','.join(r['requires']) if r['requires'] else '',r['guide'] or '')
