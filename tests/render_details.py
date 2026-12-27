"""Render original close-ups from the calibration scenes. Run with Blender -b -P this_script -- FAMILY NEW_FOLDER DEVICE."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'blender-character-forge'/'scripts'))
import bpy
import project_io as io
import studio_utils as st
VIEWS={
    'rain':('color-contact','color-portrait'),
    'skate':('color-boots','color-portrait'),
    'street':('clay-rear','color-portrait'),
    'sport':('color-contact','color-portrait'),
    'stereo':('clay-rear','color-portrait'),
    'study':('color-contact','color-portrait'),
    'alpine':('clay-contact','color-portrait'),
    'frost':('clay-mouth','color-portrait'),
}

def main(argv):
    source,output,device=argv
    source=Path(source).resolve(strict=True)
    output=Path(output).resolve()
    st.need(output!=io.SKILL and io.SKILL not in output.parents,'Use an empty temporary location')
    output.mkdir(parents=True)
    for name,views in VIEWS.items():
        root=source/name
        data=io.read(root/'proof.json')
        st.need(data['test']=='calibration only' and data['geometry_delta']<=1.e-6,'Use a verified calibration build')
        loaded=''
        for ident in views:
            mode,key=ident.split('-')
            if mode!=loaded:
                f=root/(mode+'.blend')
                st.need(st.digest(f)==data['passes'][mode]['sha256'],'Changed master')
                scene,_,cams=st.readback(f)
                st.cycles(scene,device=device,samples=18)
                st.private_output(scene)
                r=scene.render
                r.resolution_x=r.resolution_y=880
                r.image_settings.file_format='WEBP'
                r.image_settings.color_mode='RGB'
                r.image_settings.quality=91
                loaded=mode
            dest=output/(name+'-'+ident+'.webp')
            scene.camera=cams[key]
            r.filepath=str(dest)
            bpy.context.view_layer.update()
            st.need(bpy.ops.render.render(write_still=True)=={'FINISHED'} and dest.is_file(),'Incomplete shot')
            print('DETAILED',dest.name,st.digest(dest),flush=True)

if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
