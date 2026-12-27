"""Install this unpacked skill. Retain every replaced version outside the live skill tree."""
from pathlib import Path
import argparse
import os
import re
import shutil
import sys
import tempfile
import time
import uuid

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from portable_check import scan,validate_catalog,virtual_paths
import project_io as io
from studio_utils import need

NAME="blender-character-forge"
SOURCE=HERE.parent

def choose_root(explicit):
    if explicit:return explicit.expanduser().resolve()
    home=Path.home()
    roots=[home/'.agents'/'skills',Path(os.environ.get('CODEX_HOME') or home/'.codex')/'skills',home/'.codex'/'skills']
    existing=list(dict.fromkeys(p.resolve() for p in roots if (p/NAME).exists()))
    need(len(existing)<2,'Multiple installations detected. Choose the active skills folder with --root.')
    return existing[0] if existing else roots[0].resolve()

def install(root,upgrade=False,plan=False):
    count,fingerprint=scan()
    virtual_paths()
    validate_catalog()
    root=choose_root(root)
    dest=root/NAME
    need(not dest.is_symlink() and dest.resolve()==dest,'Install into a normal folder, not a linked destination')
    need(root!=SOURCE and SOURCE not in root.parents and dest not in SOURCE.parents,
         'Extract the package outside the destination first')
    print("BUNDLE",count,fingerprint)
    print("DESTINATION",dest)
    current=False
    if dest.exists():
        path=dest/'SKILL.md'
        need(path.is_file() and re.search('(?m)^name: *'+NAME+' *$',path.read_text(encoding='utf-8-sig')),
             'Not an existing Character Forge installation. No changes made.')
        current=io.tree_hash(dest)==io.tree_hash(SOURCE)
        if current:
            print('ALREADY INSTALLED')
            return
        need(not (dest/'.git').exists(),'This directory is a source checkout. Upgrade it through its own version control.')
        print('Previous version will be moved intact to a sibling backups folder.')
        need(plan or upgrade,'Use --upgrade to back up the current package and install this release.')
    if plan:
        print('PLAN ONLY')
        return
    root.mkdir(exist_ok=True,parents=True)
    saved=None
    with tempfile.TemporaryDirectory(dir=root.parent,prefix='stage-forge-') as work:
        stage=Path(work)/NAME
        shutil.copytree(SOURCE,stage,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.DS_Store','._*','Thumbs.db'))
        need(io.tree_hash(stage)==io.tree_hash(SOURCE),'Copy verification failed')
        if dest.exists():
            need(upgrade and not dest.is_symlink() and dest.resolve()==dest,'Destination changed')
            backup_dir=root.parent/'backups'/'character-forge'
            backup_dir.mkdir(exist_ok=True,parents=True)
            need(backup_dir.resolve()==backup_dir and root not in backup_dir.parents,'Choose a normal backup directory')
            saved=backup_dir/(time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8])
            saved.mkdir()
            saved=saved/NAME
            dest.rename(saved)
            print('BACKUP',saved)
        try:
            need(not dest.exists(),'Target changed during installation')
            stage.rename(dest)
        except BaseException:
            if saved and saved.is_dir() and not dest.exists():saved.rename(dest)
            raise
    print('INSTALLED',dest/'SKILL.md')
    print('Open a new Codex conversation to load the updated skill. The global model configuration was not changed.')

def entry(argv):
    p=argparse.ArgumentParser(prog='install_forge.py',description=__doc__)
    p.add_argument('--root',type=Path,help='skills directory, not a path ending in the skill name')
    p.add_argument('--upgrade',action='store_true',help='back up the old installation, then replace it')
    p.add_argument('--plan',action='store_true',help='check the bundle and show the path without installing')
    a=p.parse_args(argv)
    if a.root:need(a.root.name.lower()!=NAME,'--root must be the parent of the skill directory')
    install(a.root,a.upgrade,a.plan)

if __name__=='__main__':
    try:
        entry(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    except (ValueError,RuntimeError,OSError) as e:
        print('ERROR',e,file=sys.stderr)
        sys.exit(2)
