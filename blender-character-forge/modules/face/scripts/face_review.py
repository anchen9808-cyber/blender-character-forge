"""Face-specific geometric evidence, visual review and reversible fitting."""
import argparse, json, os, sys, tempfile
from pathlib import Path
import project_io as io
import studio_utils as st
import face_targets as ft

REGIONS=('eye_l','eye_r','brows','mouth','jaw')
need=io.need

def review_regions(face=None):
    """Custom visual models only promise the two eyes and explicitly marked regions."""
    if not face or face.get('method')!='visual':return REGIONS
    keys=tuple(face.get('landmarks',{}))
    groups=['eye_l','eye_r']
    if any(k.startswith('brow_') for k in keys):groups.append('brows')
    if any(k in ('nose','mouth') or k.startswith('corner_') for k in keys):groups.append('mouth')
    if any(k=='chin' or k.startswith('jaw_') for k in keys):groups.append('jaw')
    return tuple(groups)

def template(face=None):
    return {**dict.fromkeys(review_regions(face),''),'correct':[],'exceptions':{}}

def unanswered(now,prior):
    # A requested local change remains visible through intervening outfit rounds.
    queue={}
    def shapes(face,key):
        return face['fingerprints'].get(key),face.get('detail_hashes',{}).get(key)
    def pending(face,key):
        major,fine=shapes(face,key)
        old,detail=queue[key]
        return old==major and (fine is None or detail is None or fine==detail)
    for _,r,record in prior:
        current=r.get('face')
        if current:
            for key in tuple(queue):
                if not pending(current,key):
                    queue.pop(key)
            for key in record['face']['correct']:
                if key in current['fingerprints']:queue[key]=shapes(current,key)
            if record['decision']=='accept':queue.clear()
    return sorted(k for k in queue if pending(now,k))

def objections(face):
    flagged=set(face['flags'])|set(face.get('occluded',{}))
    return sorted({face['rows'][q]['region'] for q in flagged}|set(face.get('unchanged',[])))

def check(record,report):
    face=report.get('face')
    if not face:return
    f=record.get('face')
    need(isinstance(f,dict),'Keep the face section. Compare the reference and the actual face before signing.')
    regions=review_regions(face)
    need(all(io.real_text(f.get(k),6) for k in regions),
         'Write separate observations for the visible regions: '+', '.join(regions))
    need(len({f[k].strip() for k in regions})==len(regions),'Avoid duplicate facial review notes')
    wanted=f.get('correct')
    need(isinstance(wanted,list) and all(k in regions for k in wanted),'Use facial region keys in face.correct')
    exc=f.get('exceptions')
    need(isinstance(exc,dict) and all(k in regions+('visibility',) and io.real_text(v,10) for k,v in exc.items()),
         'Record a specific visual explanation for each exception')
    if wanted:need(record.get('decision')=='revise' and record.get('fix_kind')=='geometry',
                   'Use face.correct only for a requested geometry revision')
    if record.get('decision')!='accept':return
    groups=objections(face)
    if face['unmeasured']:groups.append('visibility')
    missing=[g for g in groups if g not in exc]
    need(not missing,'Review these face regions before approval. Correct the shape or explain the visual evidence in face.exceptions: '+', '.join(missing))
    need(len({exc[g].strip() for g in groups})==len(groups),'Address each facial discrepancy separately')

def panel(folder,report,picture,*,style=None,output=None,prior=None):
    from reference_match import picture as photo
    face=report.get('face')
    need(face,'This run has no face comparison. Measure eye_l and eye_r and use an updated preview.')
    def frame(root,r,look):
        key=look+('.facecrop' if look+'.facecrop' in r['renders'] and 'facecrop' not in r['plan'] else '.front')
        return dict(image=photo(io.child(root,r['renders'][key]['file'])),
                    bounds=r['face']['window' if key.endswith('.facecrop') else 'frame'])
    data=dict(face=face,round=report['iteration'],name=report['name'],source=photo(picture),
              images={look:frame(folder,report,look) for look in report['scenes']})
    if prior and prior[1].get('face'):
        d,r=prior[:2]
        data.update(initial=frame(d,r,'clay'),first=r['face'])
    if style:data['style']=photo(style)
    document=(Path(__file__).resolve().parents[1]/'assets'/'face-review.html').read_text(encoding='utf8')
    safe=json.dumps(data,ensure_ascii=True,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    page=output or folder/(folder.name+'-face.html')
    with page.open('x',encoding='utf8',newline='\n') as f:f.write(document.replace('__FACE_MEASUREMENTS__',safe))
    print('FACE',page,flush=True)
    if face.get('method')=='visual':
        print('VISUAL ONLY',', '.join(review_regions(face)),'Inspect the render. No numeric fit or occlusion score.',flush=True)
        return page
    print('CHECK',len(face['rows']),'measurements',len(face['flags']),'flags',
          len(face.get('occluded',{})),'possibly covered',len(face['unmeasured']),'unmeasured',
          face.get('unchanged',[]),'unchanged',flush=True)
    return page

def entry(argv):
    p=argparse.ArgumentParser(description=__doc__)
    pp=p.add_subparsers(dest='op',required=True)
    for key in ('facefit','faceproof'):
        a=pp.add_parser(key)
        a.add_argument('--job',required=True,type=Path)
        a.add_argument('--out',required=True,type=Path,help='new JSON proposal or offline HTML page')
        if key=='facefit':
            a.add_argument('--apply',action='store_true',help='save a proposal first, then update the selected parameters')
            a.add_argument('--align-head',action='store_true',help='also adjust the whole head scale for a common vertical offset')
            a.add_argument('--areas',default=','.join(ft.AREAS),help='eyes,iris,brows,nose,mouth,jaw or a subset')
            a.add_argument('--blender')
            a.add_argument('--threads',type=int,default=9)
        else:
            a.add_argument('--style',type=Path,help='optional approved local reference for this series only')
    args=p.parse_args(argv)
    j=io.resolve_job(args.job.expanduser(),check=args.op=='facefit')
    dest=args.out.expanduser().resolve()
    need(not dest.exists() and dest.parent.is_dir() and j.entry.parent not in dest.parents and io.SKILL not in dest.parents,
         'Choose an unused output outside the model source and skill folders')
    rows=j.history['done']
    pending=j.history['pending']
    if args.op=='faceproof':
        need(dest.suffix.lower()=='.html' and (pending or rows),'Use a new HTML path after preview')
        directory,r=io.evidence(j,pending or rows[-1])
        old=io.evidence(j,rows[0]) if r['iteration'] and rows else None
        panel(directory,r,j.picture,style=args.style,output=dest,prior=old)
        return
    need(dest.suffix.lower()=='.json','Choose a fresh JSON proposal file')
    need(io.face_mode(j.data)=='auto',
         'Automatic fitting is off. Keep manual or custom faces in visual review. For an editable compatible mask, choose automatic mode and restudy.')
    areas=[s.strip() for part in args.areas.split(',') for s in part.split()]
    need(areas and set(areas)<=set(ft.AREAS),'Choose from eyes,iris,brows,nose,mouth,jaw')
    need(not args.align_head or set(areas)==set(ft.AREAS),'Align the head only during a full facial fit')
    design=j.data['design']
    need('face' in design and 'head_scale' in design and (j.entry.parent/'face_curves.py').is_file(),
         'Use an atelier project with the new lid module. Existing custom jobs can use visual face review.')
    need(1<=args.threads<=1024,'Invalid thread count')
    sig=io.session_hash(j)
    hist=io.sha(j.history_file)
    if args.apply:
        need(not pending,'Finish reviewing the pending preview before editing the sculpt')
        if rows:
            last=io.reviewed(j)[-1][2]
            need(last['decision']=='revise' and last['fix_kind']=='geometry' and j.history.get('paint_from')!=len(rows),
                 'An approved or paint-only job needs a geometry revision before fitting. Preserve its previous state.')
    from workflow import feed
    with tempfile.TemporaryDirectory(prefix='face-') as td:
        result=Path(td)/'fit.json'
        feed([str(st.find_blender(args.blender)),'-b','--factory-startup','--disable-autoexec','-t',str(args.threads),
              '--python-exit-code','1','-P',str(Path(__file__).with_name('face_probe.py')),'--',str(j.job),','.join(areas),str(result),
              'align' if args.align_head else 'fixed'],
             'facefit',('FACEFIT ',))
        proposal=io.read(result)
    current=io.resolve_job(j.job,check=True)
    need(io.session_hash(current)==sig and io.sha(j.history_file)==hist and
         current.data==j.data and proposal['original']==design['face'],'Project changed. Re-run fitting.')
    proposal.update(job=j.name,contract=sig,areas=areas)
    with dest.open('x',encoding='utf8') as f:json.dump(proposal,f,ensure_ascii=False,indent=2,allow_nan=False)
    if args.apply:
        j.data['design']['face']=proposal['face']
        if args.align_head:j.data['design']['head_scale']=proposal['head_scale']
        io.replace(j.job,j.data)
    print('APPLIED' if args.apply else 'PROPOSED',dest,'Compare the next render before accepting.')
