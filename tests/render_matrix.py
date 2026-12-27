"""End-to-end Blender checks. Choose eight fully lit defaults or 64 unrendered combinations.
This is a developer test; run it with Python 3.10+, outside a Blender scene.
"""
import argparse
import itertools
import os
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode=True
SCRIPTS=Path(__file__).resolve().parents[1]/'blender-character-forge'/'scripts'
sys.path.insert(0,str(SCRIPTS))
from atelier import RECIPES, HAIR, OUTFIT
import project_io as io
import studio_utils as st

def inspect(folder,modes,views,selection):
    summary=io.read(folder/'proof.json')
    st.need(summary['test']=='calibration only','Wrong kind of output')
    st.need([summary['hair'],summary['outfit']]==list(selection),'Unexpected assembly')
    st.need(summary['settings_sha256']==io.sha(folder/'settings.json') and
            summary['model_hash']==io.tree_hash(folder/'model'),'Settings or code changed')
    st.need(set(summary['passes'])==set(modes),'Missing material pass')
    if len(modes)==2:st.need(summary['geometry_delta']<1.e-6,'Geometry mismatch across looks')
    for look in modes:
        p=summary['passes'][look]
        st.need(p['readback_delta']<1.e-6 and p['triangles']>0 and p['materials']>0,'Readback failed')
        st.need(io.sha(io.child(folder,p['blend']))==p['sha256'],'Changed scene')
        st.need(set(p['render_hashes'])==set(views),'Missing view')
        for role,h in p['render_hashes'].items():
            st.need(h==io.sha(io.child(folder,f'{look}-{role}.png')),'Changed render')
    return summary['passes'][modes[0]]['triangles']

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('family','matrix'),default='family')
    p.add_argument('--device',default='auto')
    p.add_argument('--size',default=896,type=int)
    p.add_argument('--samples',default=12,type=int)
    p.add_argument('--threads',default=6,type=int)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--blender')
    p.add_argument('--resume',action='store_true',help='re-verify completed output directories, never overwrite')
    a=p.parse_args()
    root=a.out.expanduser().resolve()
    app=st.find_blender(a.blender)
    st.need(io.SKILL!=root and io.SKILL not in root.parents,'Use a new scratch directory outside this package')
    root.mkdir(exist_ok=a.resume,parents=True)
    if a.mode=='family':
        todo=[(name,v[:2],['--recipe',name]+(['--board'] if name=='skate' else [])) for name,v in RECIPES.items()]
        views=['front','side','back','portrait','mouth','contact','rear','boots']
        modes=['clay','color']
    else:
        todo=[(h+'-'+o,(h,o),['--hair',h,'--outfit',o]) for h,o in itertools.product(HAIR,OUTFIT)]
        views=[]
        modes=['color']
    for num,(label,selection,options) in enumerate(todo,1):
        t=time.monotonic()
        folder=root/label
        if not (a.resume and (folder/'proof.json').is_file()):
            cmd=[sys.executable,'-I','-X','utf8','-B',str(SCRIPTS/'workflow.py'),'demo','--blender',str(app),
                '--device',a.device,'--views',','.join(views) or 'none','--out',str(folder),
                '--size',str(a.size),'--threads',str(a.threads),'--samples',str(a.samples),
                '--looks','both' if len(modes)==2 else modes[0],*options]
            log=root/(label+'.log')
            with log.open('xb') as f:
                rc=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT).returncode
            st.need(not rc,'Read '+str(log))
        tris=inspect(folder,modes,views,selection)
        print(f'CHECKED {num:02}/{len(todo)} {label} {tris} triangles {time.monotonic()-t:.1f}s',flush=True)
    print('CHECKED all. Manual comparisons are still required.')

if __name__=='__main__':
    main()
