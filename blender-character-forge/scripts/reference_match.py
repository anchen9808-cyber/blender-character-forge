"""Inspect a reference-based build and compare saved geometry in its actual orthographic front camera."""
import sys,base64,argparse,json,math,subprocess,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import studio_utils as st
import project_io as io
need=st.need

def pixels(scene,camera,asset,mapping,norm):
    """Measure projected proxies. A named centre/point is never an automated likeness score."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    select={}
    for k,(label,obj,method) in mapping.items():
        need(method in ('mean','front','top','bottom','midbox'),"Bad sampling rule "+str(method))
        select.setdefault(obj,[]).append((k,method))
    found={}
    for obj,mesh,xyz in st.evaluated(asset):
        for key,method in select.get(obj.name,[]):
            if method=='mean':v=xyz.mean(axis=0)
            elif method=='midbox':v=(xyz.min(axis=0)+xyz.max(axis=0))*.5
            elif method=='front':v=xyz[xyz[:,1].argmin()]
            elif method=='top':v=xyz[xyz[:,2].argmax()]
            elif method=='bottom':v=xyz[xyz[:,2].argmin()]
            p=world_to_camera_view(scene,camera,Vector(v))
            found[key]=[round(norm[0]+p.x*norm[2],3),round(norm[1]+(1.-p.y)*norm[3],3)]
    return found

def inspect(args):
    spec,dst=map(Path,args)
    state=io.read(spec)
    frames=[]
    for row in state['rows']:
        need(io.sha(row['file'])==row['hash'],"Model changed while measuring")
        scene,asset,cams=st.readback(row['file'])
        cam=cams['front']
        scene.render.resolution_x,scene.render.resolution_y=row['size']
        scene.render.resolution_percentage=100
        need(cam.data.type=='ORTHO',"Use an orthographic front pass for proof")
        scene.camera=cam
        st.bpy.context.view_layer.update()
        norm=row['frame']
        frames.append(pixels(scene,cam,asset,state['mapping'],norm))
    io.write(dst,frames)

def picture(p):
    p=Path(p)
    b=p.read_bytes()
    kind='png' if b.startswith(b'\x89PNG\r\n\x1a\n') else 'jpeg' if b.startswith(b'\xff\xd8\xff') else 'webp' if b[:4]==b'RIFF' and b[8:12]==b'WEBP' else ''
    need(kind,"Use PNG, JPEG or WebP reference images")
    return "data:image/"+kind+";base64,"+base64.b64encode(b).decode('ascii')

def entry(argv):
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('job','sheet','out','anchors','blender'):
        p.add_argument('--'+key,type=Path,required=key in ('job','out'))
    p.add_argument('--title')
    a=p.parse_args(argv)
    dst=a.out.expanduser().resolve()
    need(dst.suffix.lower()=='.html' and not dst.exists() and io.SKILL not in dst.parents,
         "Choose a new output HTML outside the skill")
    j=io.resolve_job(a.job.expanduser(),check=True)
    need(j.entry.parent not in dst.parents,"Keep proofs outside the model source")
    cases=[*j.history['done']]
    if j.history['pending']:cases.append(j.history['pending'])
    need(cases,'Generate a preview before comparison')
    s=io.read(j.study_file)
    need(io.sha(j.picture)==s['source_sha256'],"Reference no longer matches the study")
    x=s['axis_x'];top=s['top'];bottom=s['bottom'];height=bottom-top
    need(height>0,'Invalid reference height')
    mapping=io.read(a.anchors.expanduser()) if a.anchors else {}
    need(isinstance(mapping,dict),"Expected a landmark dictionary")
    for key,row in mapping.items():
        need(key in s['points'] and isinstance(row,list) and len(row)==3 and all(isinstance(t,str) and t.strip() for t in row),
             "Use annotated key and [label,object,sampling method] for each landmark")
    sheet=None
    if a.sheet:
        f=a.sheet.expanduser().resolve(strict=True)
        need(f.is_file() and io.sha(f)!=s['source_sha256'],"Supply the separate sheet, or omit --sheet for single image work")
        sheet=picture(f)
    summary=dict(title=a.title or j.name,axis=x,top=top,bottom=bottom,size=s['size'],main=s['main'],
         source=picture(j.picture),sheet=sheet,identity=j.data['brief']['identity'],unknown=j.data['brief']['unknown'],
         landmarks={k:dict(label=row[0],obj=row[1],method=row[2],target=s['points'][k]['px']) for k,row in mapping.items()},
         frames=[],source_sha256=s['source_sha256'])
    tasks=[]
    for which in ([cases[0],cases[-1]] if len(cases)>1 else cases):
        folder,r=io.evidence(j,which)
        need(r['source']==s['source_sha256'],"Revision belongs to a different reference")
        scene=r['scenes']['clay']
        size=r['renders']['clay.front']['size']
        plan=r['plan']['front'];span=plan['span'];tx,_,tz=plan['target']
        h=span*height/j.height;w=h*size[0]/size[1]
        rect=[x+tx*height/j.height-w*.5,bottom-tz*height/j.height-h*.5,w,h]
        tasks.append(dict(file=str(io.child(folder,scene['file'])),hash=scene['sha256'],size=size,frame=rect))
        views={}
        for k,row in r['renders'].items():
            if which==cases[-1] or k=='clay.front':
                views[k]=picture(io.child(folder,row['file']))
        if len(r['scenes'])==2:
            need(r['clay_color_vertex_error_m']<=j.height*1e-6,"Color sculpt changed")
        summary['frames'].append(dict(index=r['iteration'],signed=bool(which.get('signed')),rect=rect,views=views,
                                    triangles=scene['inventory']['triangles'],geometry=scene['inventory']['geometry']))
    latest=summary['frames'][-1]
    if mapping:
        with tempfile.TemporaryDirectory(prefix='projection-') as root:
            spec=Path(root)/'work.json';out=Path(root)/'pixel.json'
            io.write(spec,dict(rows=tasks,mapping=mapping))
            cmd=[str(st.find_blender(a.blender)),'-b','--factory-startup','--disable-autoexec','-t','6','--python-exit-code','1','-P',str(Path(__file__).resolve()),'--',str(spec),str(out)]
            need(subprocess.run(cmd).returncode==0 and out.is_file(),'Projection failed')
            for fr,points in zip(summary['frames'],io.read(out)):
                fr['samples']=points
                for key,q in points.items():
                    d=math.dist(q,summary['landmarks'][key]['target'])
                    print('PROJECT',fr['index'],key,q,round(d,2),'px')
        missing=set(mapping)-set(latest['samples'])
        need(not missing,'Missing mapped objects in latest scene for '+', '.join(sorted(missing)))
    payload=json.dumps(summary,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    payload=payload.replace('<',r'\u003c').replace('&',r'\u0026').replace('>',r'\u003e')
    page=(io.SKILL/'assets'/'reference-match.html').read_text(encoding='utf8')
    need(page.count('@@FIGURE_DATA@@')==1,'Missing comparison template')
    dst.parent.mkdir(exist_ok=True,parents=True)
    with dst.open('x',encoding='utf8',newline='\n') as out:out.write(page.replace('@@FIGURE_DATA@@',payload))
    print('MATCH',dst,'R'+str(latest['index']),'for visual inspection only')

if __name__=='__main__':
    if st.bpy is not None and '--' in sys.argv:inspect(sys.argv[sys.argv.index('--')+1:])
    else:entry(sys.argv[1:])
