"""Create a deterministic Skill zip and a separate source archive, offline, without Git."""
from pathlib import Path
import argparse
import hashlib
import stat
import sys
import zipfile
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
REPO=HERE.parent
SKILL=REPO/'blender-character-forge'
sys.path.insert(0,str(SKILL/'scripts'))
import portable_check as check
import components
from studio_utils import need

VERSION='2.2.0-rc.3'

def package(path,pairs):
    need(not path.exists(),'Do not replace an existing archive')
    names=set()
    with zipfile.ZipFile(path,'x') as z:
        for p,arc in sorted(pairs,key=lambda row:row[1]):
            need(p.is_file() and not p.is_symlink() and p.resolve()==p,'Not a regular file')
            need(arc.casefold() not in names and '..' not in Path(arc).parts,'Ambiguous path')
            names.add(arc.casefold())
            info=zipfile.ZipInfo(arc,date_time=(2026,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(stat.S_IFREG|(0o755 if p.suffix=='.sh' else 0o644))<<16
            z.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(path) as z:
        need(z.testzip() is None and len(z.infolist())==len(pairs),'ZIP validation failed')
        for p,name in pairs:
            need(z.read(name)==p.read_bytes(),'Changed archive member')
    print('ZIP',path.name,len(pairs),'files',path.stat().st_size,'bytes SHA256',hashlib.sha256(path.read_bytes()).hexdigest())

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    out=a.out.expanduser().resolve()
    need(out!=REPO and REPO not in out.parents,'Choose an unused output folder outside the repository')
    count,_=check.scan()
    check.virtual_paths()
    check.validate_catalog()
    sources=[p for p in SKILL.rglob('*') if p.is_file()
             and '__pycache__' not in p.parts and not p.name.startswith('._')
             and p.name not in ('.DS_Store','Thumbs.db')]
    need(len(sources)==count,'Wrong inventory')
    root='blender-character-forge-'+VERSION+'/'
    extra=[REPO/f for f in ['README.md','.gitattributes','.gitignore','install.ps1','install.sh','docs/GUIDE.zh-CN.md',
        'docs/xiaoxue.png','tests/README.md','tests/test_release.py','tests/package.py']]
    extra.extend(REPO/'docs'/'cases'/'xiaoxue'/f for f in
        ['README.md','clay-front.jpg','color-front.jpg','clay-portrait.jpg','color-portrait.jpg'])
    need(all(f.is_file() for f in extra),'Missing source file')
    out.mkdir(parents=True)
    components.split(out/'blender-character-forge.zip','all')
    package(out/('blender-character-forge-v'+VERSION+'-source.zip'),
        [(f,root+f.relative_to(REPO).as_posix()) for f in sources+extra])

if __name__=='__main__':
    main()
