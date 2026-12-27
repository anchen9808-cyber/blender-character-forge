"""Headless, read-only Cycles turntable for a stored master. The project .blend is never saved."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import bpy
from mathutils import Vector
import math, json, os
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio_utils as st

def main(argv):
    st.no_gui()
    source,folder,device,steps,size,samples,mode=argv
    steps,size,samples=int(steps),int(size),int(samples)
    folder=Path(folder)
    scene,asset,cams=st.readback(Path(source))
    backend=st.cycles(scene,device=device,samples=samples)
    st.private_output(scene)
    # Keep the cyclorama for bounced light and leave it out of the camera.
    keep=set(asset.all_objects)
    for ob in scene.objects:
        if ob not in keep and ob.type not in ('CAMERA','LIGHT','EMPTY'):
            ob.visible_camera=False
    r=scene.render
    r.film_transparent=True
    r.image_settings.file_format='WEBP'
    r.image_settings.color_mode='RGBA'
    r.image_settings.quality=91
    r.resolution_x=int(round(size*.8));r.resolution_y=size
    r.use_persistent_data=True
    inv=st.inventory(asset)
    target=Vector([(a+b)/2 for a,b in zip(inv['lo'],inv['hi'])])
    full=inv['height']
    spread=math.hypot(*[inv['hi'][i]-inv['lo'][i] for i in range(2)])
    scale=max(full*1.115,spread*1.35)
    spec=dict(target=list(target),span=scale,aspect=[r.resolution_x,size],az=0.,el=0.)
    mount=st.camera(scene.collection,"orbit",spec)
    scene.camera=mount
    views=[(360*i/steps,1.5) for i in range(steps)]+[(0.,23.),(0.,-14.)]
    frames=[]
    try:
        for i,(yaw,elev) in enumerate(views):
            a=math.radians(yaw);e=math.radians(elev)
            ray=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
            mount.location=target+ray*scale*5
            mount.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
            bpy.context.view_layer.update()
            dest=folder/f'{i:03d}.webp'
            st.need(not dest.exists(),'Use a new frame directory')
            r.filepath=str(dest)
            ok=bpy.ops.render.render(write_still=True)
            st.need(ok=={'FINISHED'} and dest.is_file() and dest.stat().st_size>128,'Incomplete frame')
            with dest.open('rb') as f:
                header=f.read(12)
            st.need(header[:4]==b'RIFF' and header[8:12]==b'WEBP','Expected a WebP image')
            frames.append(dict(file=dest.name,sha256=st.digest(dest)))
    finally:
        r.use_persistent_data=False
    st.write_json(folder/'finished.json',dict(backend=backend,mode=mode,frames=frames,
                blender=bpy.app.version_string,fill=full/scale))
    print('TURNTABLE',mode,len(frames),backend,flush=True)

if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
