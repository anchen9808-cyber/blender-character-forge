"""Compare a measured orthographic view against actual geometry at reference scale.
Uniform backgrounds or genuine alpha only. Numeric mask estimates need visual checks.
Use via a fresh Blender process, after --. No changes to source files.
"""
from pathlib import Path
import sys,argparse,math,base64,json
import bpy
import numpy as np
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio_utils as st,project_io as io
need=st.need


def pixels(file):
    im=bpy.data.images.load(str(file),check_existing=False)
    try:
        im.colorspace_settings.name="Non-Color"
        im.alpha_mode="CHANNEL_PACKED"
        w,h=map(int,im.size)
        arr=np.empty((h,w,4),np.float32)
        im.pixels.foreach_get(arr.ravel())
        return arr[::-1]
    finally:
        bpy.data.images.remove(im)


def measure(ref,observed,scale):
    area=int(np.logical_or(ref,observed).sum())
    hit=int(np.logical_and(ref,observed).sum())
    need(area and ref.any() and observed.any(),"Empty mask. Check threshold, clipping, view and registration.")
    heights=ref.any(1)&observed.any(1)
    def bounds(mask):
        return np.column_stack((mask.argmax(1),mask.shape[1]-1-mask[:,::-1].argmax(1)))
    a,b=bounds(ref),bounds(observed)
    err=np.abs(b-a)[heights]
    bands=[]
    for index,ix in enumerate(np.array_split(np.arange(len(heights)),16)):
        ix=ix[heights[ix]]
        if not len(ix):continue
        delta=(b[ix]-a[ix]).mean(0)
        bands.append(dict(band=index,y_range=[int(ix[0]),int(ix[-1])],
                          left_shift_px=float(delta[0]),right_shift_px=float(delta[1])))
    return dict(iou=hit/area,source_area_px=int(ref.sum()),model_area_px=int(observed.sum()),
                model_only_px=int((observed&~ref).sum()),source_only_px=int((ref&~observed).sum()),
                rows_compared=int(heights.sum()),boundary_median_px=float(np.median(err)) if err.size else None,
                boundary_p95_fraction=float(np.percentile(err,95)/scale) if err.size else None,
                model_clipped=bool(observed[[0,-1]].any() or observed[:,[0,-1]].any()),
                source_border_px=int(ref[[0,-1]].sum()+ref[:,[0,-1]].sum()),bands=bands)


def run(args):
    st.no_gui()
    j=io.resolve_job(args.job)
    m=j.data["measure"]
    x,y,w,h=args.box or m["main"]
    top,bottom,axis=args.register or (m["top"],m["bottom"],m["axis_x"])
    need(0<min(w,h) and 16<=min(w,h) and y<=top<bottom<=y+h and x<=axis<x+w,"Invalid crop or registration")
    need(args.threshold>0 and 1<=args.samples<=64,"Choose a threshold and 1..64 alpha samples")
    if args.box:
        need(args.register,"A secondary view needs its own top, bottom and axis")
    dst=st.new_dir(args.out.expanduser().resolve())
    scene,asset,_=st.readback(args.input)
    im=pixels(j.picture)
    io.check_box([x,y,w,h],im.shape[1],im.shape[0])
    ref=im[y:y+h,x:x+w,:]
    rgb=ref[:,:,:3]*255
    corners=np.concatenate((rgb[:3,:3],rgb[:3,-3:],rgb[-3:,:3],rgb[-3:,-3:]),axis=0)
    bg=np.asarray(args.background,float) if args.background else np.median(corners.reshape(-1,3),0)
    fg=ref[:,:,3]>.5
    diff=np.max(np.abs(rgb-bg),2)
    if not args.alpha:
        fg=fg&(diff>=args.threshold)
    group=set(asset.all_objects)
    for ob in scene.objects:
        if ob not in group and ob.type in st.RENDER_TYPES:
            ob.hide_render=True
    theta=math.radians(args.azimuth)
    right=Vector((math.cos(theta),math.sin(theta),0))
    forward=Vector((math.sin(theta),-math.cos(theta),0))
    size=(bottom-top)/j.height
    target=right*((x+w/2-axis)/size)+Vector((0,0,(bottom-y-h/2)/size))
    cam=bpy.data.cameras.new("Registration")
    cam.type="ORTHO"
    cam.sensor_fit="HORIZONTAL"
    cam.ortho_scale=w/size
    cam.clip_start=.0001*j.height
    cam.clip_end=100*j.height
    ob=st.link_object(scene.collection,"Registration",cam)
    ob.location=target+forward*5*j.height
    ob.rotation_euler=(-forward).to_track_quat("-Z","Y").to_euler()
    scene.camera=ob
    st.cycles(scene,samples=args.samples,device=args.device,denoise=False)
    render=scene.render
    render.resolution_x,render.resolution_y,render.resolution_percentage=w,h,100
    render.pixel_aspect_x=render.pixel_aspect_y=1.
    render.film_transparent=True
    render.use_border=False
    render.use_compositing=False
    render.use_sequencer=False
    render.image_settings.file_format="PNG"
    render.image_settings.color_mode="RGBA"
    render.image_settings.color_depth="8"
    render.filepath=str(dst/(j.name+"-projection.png"))
    st.private_output(scene)
    bpy.context.view_layer.update()
    need(bpy.ops.render.render(write_still=True)=={"FINISHED"},"Projection render failed")
    observed=pixels(Path(render.filepath))[:,:,3]>.5
    stats=measure(fg,observed,bottom-top)
    stats.update(box=[x,y,w,h],top=top,bottom=bottom,axis_x=axis,azimuth=args.azimuth,
                 background=bg.tolist(),threshold=args.threshold,alpha=args.alpha,
                 reference_sha256=st.digest(j.picture),scene_sha256=st.digest(args.input),
                 threshold_sensitivity={})
    if not args.alpha:
        for level in (args.threshold*.8,args.threshold*1.2):
            tmp=(ref[:,:,3]>.5)&(diff>=level)
            if tmp.any():
                stats["threshold_sensitivity"][str(level)]=measure(tmp,observed,bottom-top)["iou"]
    st.write_json(dst/(j.name+"-alignment.json"),stats)
    # A standalone local canvas shows which pixels were counted. Do not distribute
    # this project-only report if the source image is private.
    data=dict(w=w,h=h,box=[x,y,w,h],iou=round(stats["iou"],4))
    for k,mask in (("source",fg),("model",observed)):
        data[k]=base64.b64encode(np.packbits(mask).tobytes()).decode("ascii")
    page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>投影边界复核</title><style>body{background:#f7f6f3;color:#202624;font:16px/1.7 system-ui;margin:4vw}
    canvas{display:block;max-width:100%;max-height:80vh;image-rendering:pixelated}p{max-width:50em}</style>
    <h2>等比例正交投影</h2><p id="result"></p><canvas></canvas>
    <script>const d=PLACEHOLDER;
    const c=document.querySelector('canvas');c.width=d.w;c.height=d.h;const ctx=c.getContext('2d'),a=ctx.createImageData(d.w,d.h);
    const s=atob(d.source),m=atob(d.model),get=(s,i)=>s.charCodeAt(i>>3)>>(7-i%8)&1;
    for(let i=0;i<d.w*d.h;i++)a.data.set([[242,239,232,255],[28,159,180,255],[232,112,58,255],[44,52,55,255]][2*get(s,i)+get(m,i)],4*i);
    ctx.putImageData(a,0,0);document.getElementById('result').textContent='灰黑为重合，橙色仅在参考图，蓝色仅在模型。轮廓交并比 '+d.iou+'。先检查分割和对位，勿将数值当作人物相似度。'</script></html>"""
    (dst/(j.name+"-alignment.html")).write_text(page.replace("PLACEHOLDER",json.dumps(data)),encoding="utf8")
    print("ALIGN",stats["iou"],"source border pixels",stats["source_border_px"],"model clipped",stats["model_clipped"])


def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("job","input","out"):p.add_argument("--"+arg,type=Path,required=True)
    p.add_argument("--box",nargs=4,type=int,metavar=("X","Y","W","H"))
    p.add_argument("--register",nargs=3,type=float,metavar=("TOP","BOTTOM","AXIS"))
    p.add_argument("--azimuth",type=float,default=0.)
    p.add_argument("--alpha",action="store_true")
    p.add_argument("--background",type=float,nargs=3)
    p.add_argument("--threshold",type=float,default=36)
    p.add_argument("--samples",type=int,default=4)
    p.add_argument("--device",default="auto")
    run(p.parse_args(argv))


if __name__=="__main__":
    main(sys.argv[sys.argv.index("--")+1:])
