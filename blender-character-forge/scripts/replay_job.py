"""Rebuild any supported project-local builder in an isolated Blender process."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import json
from types import SimpleNamespace
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio_utils as st
import project_io as io
from render_job import load_build

def main(argv):
    st.no_gui()
    output,device,looks,size,samples,views=argv
    folder=Path(output)
    data=json.loads((folder/'settings.json').read_text(encoding='utf-8-sig'))
    entry=io.child(folder,data['builder'])
    ctx=SimpleNamespace(name=data['id'],design=data['design'],height=data['height_m'],
        brief=data['brief'],palette=data['brief']['palette'],measure=data['measure'],
        model_dir=entry.parent,study=data.get('study',{}))
    sys.path.insert(0,str(entry.parent))
    build=load_build(entry)
    replay=(folder/'recipe.json').is_file()
    result=dict(test='rebuilt copy' if replay else 'calibration only',blender=bpy.app.version_string,device_request=device,
                name=ctx.name,samples=int(samples),size=int(size),passes={},rig_check='fresh model, saved and read back',model_hash=io.tree_hash(entry.parent),
                settings_sha256=st.digest(folder/'settings.json'))
    if not replay:
        result.update({key:ctx.design[key] for key in ('seed','hair','outfit','mood') if key in ctx.design})
    lock=data.get('lock') if replay else None
    original=original_coords=None
    for mode in (('clay','color') if looks=='both' else (looks,)):
        coords={}
        scene,asset,cams,rec=st.stage_character(build,ctx,mode,locked=lock,device=device,
                                               samples=int(samples),capture=coords)
        if min(min(v) for v in rec['margins'].values()) < 0:
            raise ValueError('Full view clips figure: '+str(rec['margins']))
        lock={k:rec[k] for k in ('rig','plan','detailed')}
        path=folder/(mode+'.blend')
        st.save_studio(scene,asset,cams,lock['plan'],path,2560,96)
        scene,asset,cams=st.readback(path)
        restored={}
        inv=st.inventory(asset,restored)
        delta=st.verify_shape(rec['inventory'],inv,coords,restored)
        if original is None:
            original,original_coords=inv,restored
        else:
            result['geometry_delta']=st.verify_shape(original,inv,original_coords,restored)
        st.cycles(scene,device=device,samples=int(samples))
        selected=[] if views=='none' else views.split(',')
        if selected:
            st.render_views(scene,cams,lock['plan'],folder,mode,selected,size=int(size),samples=int(samples))
        result['passes'][mode]=dict(readback_delta=delta,blend=path.name,sha256=st.digest(path),triangles=inv['triangles'],
            objects=len(asset.all_objects),materials=len(bpy.data.materials),margins=rec['margins'],
            inventory={k:inv[k] for k in ('vertices','triangles','curves','height','lo','hi','topology','geometry')},
            render_hashes={v:st.digest(folder/(mode+'-'+v+'.png')) for v in selected},
            views=selected,device=scene.cycles.device)
        if replay and (folder/'surface.json').is_file():
            from surface_proof import compare
            expected=io.read(folder/'recipe.json')['expected']['clay']
            result['passes'][mode]['surface_check']=compare(asset,folder,expected)
        print('VERIFIED',mode,inv['triangles'],'triangles, reopen delta',delta,flush=True)
    io.write(folder/'proof.json',result)

if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
