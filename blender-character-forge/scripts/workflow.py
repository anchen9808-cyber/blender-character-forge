"""Offline, image-specific character studies and evidence-based art reviews.

Run with Python 3.10+ or Blender in background mode with the CLI after --.
Use --help for subcommands. No package installation or network access.
Reviews are written by the artist or a vision agent, never inferred from files.
"""
from pathlib import Path
from collections import deque
from urllib.parse import quote
from html import escape
import argparse
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import json

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import studio_utils as st
import project_io as io
import components
need=io.need
STARTER=io.SKILL/"assets"/"starter.py"
NOTES=("reference","keep","finding","change","recheck","residual")


def call(args,op,j=None,folder=None):
    """Start an isolated process even when the driver uses Blender's own Python."""
    app=st.find_blender(args.blender)
    cmd=[str(app),"-b","--factory-startup","--disable-autoexec"]
    if args.threads:
        need(1<=args.threads<=1024,"--threads must be positive")
        cmd+=["-t",str(args.threads)]
    cmd+=["--python-exit-code","1","-P",str(HERE/"render_job.py"),"--",op,"--device",args.device]
    if op=="preview" and args.threads:
        cmd+=["--build-threads",str(args.threads)]
    if j:
        cmd+=["--job",str(j.job)]
    if folder:
        cmd+=["--folder",str(folder),"--size",str(args.size),"--samples",str(args.samples)]
    feed(cmd,op,("PASS ","HD ","READY ","STUDY ","PROBE "))


def feed(cmd,op,success):
    env=dict(os.environ,PYTHONUTF8="1",PYTHONDONTWRITEBYTECODE="1")
    tail=deque(maxlen=30)
    seen=False
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          text=True,errors="replace",encoding="utf-8",env=env) as proc:
        for line in proc.stdout:
            s=line.strip()
            if not s:
                continue
            tail.append(s)
            if s.startswith((*success,"Saved: '","FALLBACK ")):
                print(s,flush=True)
            if s.startswith(success):
                seen=True
    if proc.returncode or not seen:
        print("\n".join(tail),file=sys.stderr)
        raise RuntimeError(f"Blender {op} failed (exit {proc.returncode}). Correct the error and retry in a fresh folder.")



def import_labels(j,a):
    """Optional interchange from the supplied offline landmarks canvas."""
    need(not j.history["pending"],"Review the earlier images first")
    src=io.read(a.anchors)
    need(src["version"]==1 and src["source"]["sha256"]==io.sha(j.picture),"Annotation does not belong to this reference")
    before=io.read(j.study_file)
    w,h=before["size"]
    need([src["source"]["width"],src["source"]["height"]]==[w,h],"Different image dimensions")
    m=j.data["measure"]
    need(not any(v for k,v in m.items() if k!='face_mode'),"The job already has measurement fields. Merge edits in the job manually.")
    boxes={b["id"]:b for b in src["boxes"]}
    main=[b for b in boxes.values() if b["label"]==a.primary or b["id"]==a.primary]
    need(len(main)==1,"Expected one primary box")
    main=main[0]
    def pixel_box(b):
        # Canvas positions are subpixel values. Round edges, not origin and width separately.
        x,y,a,c=b["xywh"]
        left,top=round(x),round(y)
        return io.check_box([left,top,round(x+a)-left,round(y+c)-top],w,h)
    m["main"]=pixel_box(main)
    for box in boxes.values():
        if box is main:
            continue
        key=box["label"].strip()
        is_patch=key.startswith("@")
        group=m["swatches"] if is_patch else m["views"]
        if is_patch:
            key=key[1:].strip()
        need(key and key not in group,"Label every extra view or @swatch uniquely")
        group[key]=pixel_box(box)
    for p in src["points"]:
        if p.get("box")==main["id"]:
            label=p["label"].strip()
            need(label and label not in m["points"],"Label every landmark uniquely")
            x,y=p["xy"]
            m["points"][label]=[x,y]
    for k,axis in [("top",1),("bottom",1),("axis_x",0)]:
        if k in m["points"]:
            m[k]=m["points"][k][axis]
    io.replace(j.job,j.data)
    print("CHECK MEASUREMENTS",len(m["points"]),"points",len(m["swatches"]),"patches. Complete the job, then run study.")



def start(a):
    if a.strong:
        need(a.looks!="both","Strong fidelity starts with clay. Use paint --clay-approved after the user approves it.")
        from session_check import inform
        inform(quiet_ok=True)
        a.looks="clay"
    elif a.looks is None:
        a.looks="both"
    path=a.job.expanduser().resolve()
    pic=a.image.expanduser().resolve(strict=True)
    name=st.portable_id(a.name)
    need(len(name)<=32 and .001<=a.height<=10000,"Use a short ID and positive height in metres")
    need(path.suffix.lower()==".json","Choose an unused job filename ending in .json")
    ext=pic.suffix.lower()
    need(pic.is_file() and ext in (".jpg",".jpeg",".png",".webp"),"Supply a local PNG, JPEG or WebP")
    source=(a.builder or STARTER).expanduser().resolve(strict=True)
    need(source.is_file() and source.suffix.lower()==".py","Use a trusted Python builder")
    root=path.parent
    need(root!=io.SKILL and io.SKILL not in root.parents,"Keep project files outside the Skill directory")
    ref=root/(name+"-source"+ext)
    code=root/(name+"-model")
    timeline=root/(name+"-history.json")
    study=root/(name+"-study.json")
    paths=[ref,code,timeline,study,path]
    need(len({p.name.casefold() for p in paths})==len(paths) and not any(p.exists() for p in paths),
         "Output already exists or names overlap. Choose a fresh directory and job name.")
    st.find_blender(a.blender)
    code.mkdir(parents=True,exist_ok=False)
    entry=code/(name+".py")
    shutil.copyfile(pic,ref)
    shutil.copyfile(source,entry)
    need(io.sha(ref)==io.sha(pic),"Reference changed while copying")
    data=dict(format=2,id=name,looks=a.looks,height_m=a.height,reference=dict(file=ref.name,sha256=io.sha(ref)),
              builder=entry.relative_to(root).as_posix(),
              measure=dict(main=None,axis_x=None,top=None,bottom=None,points={},swatches={},views={}),
              brief=dict(pose="",depth="",form="",surface="",contact="",scale_source="",
                         identity=[],unknown=[],palette={}),design={})
    if a.face is not None:data['measure']['face_mode']=a.face
    history=dict(id=name,looks=a.looks,reference=data["reference"]["sha256"],builder=data["builder"],done=[],pending=None)
    if a.strong:
        data["fidelity"]=history["fidelity"]="strong"
        print("MODE 强还原 · clay first · wait for user approval before paint")
    io.write(path,data)
    io.write(timeline,history)
    print("JOB",path,"\nMODEL",entry,flush=True)
    analyze(a,io.resolve_job(path))


def analyze(a,j):
    need(not j.history["pending"],"Review the current images before changing the source study")
    call(a,"study",j)
    s=io.read(j.study_file)
    need(s["contract"]==io.study_contract(j.data),"Unexpected study file")
    j.history["study"]=io.sha(j.study_file)
    io.replace(j.history_file,j.history)
    print("MEASURE",j.study_file)


def gallery(folder,r,picture=None):
    """A local contact sheet. Final folders are self-contained and never include the source photo."""
    def link(name):
        return quote(name,safe="/")
    def text(s):
        return escape(str(s),quote=True)
    title=text(r["name"])
    hdr="第 "+str(r["iteration"])+" 轮" if picture else "高清成片"
    head="""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>"""+title+""" · """+hdr+"""</title>
<style>
*{box-sizing:border-box}body{font:15px/1.6 system-ui,sans-serif;background:#f5f4ee;color:#262821;margin:3vw auto 5vw;width:min(1540px,94%)}header{display:flex;justify-content:space-between;flex-wrap:wrap;align-items:center;border-bottom:1px solid #babab2;padding-bottom:12px}h1{margin:0;font-weight:550;letter-spacing:-.03em}h2{margin:32px 0 14px}small{color:#526052;letter-spacing:.09em}a{color:inherit;text-underline-offset:.28em}header a{background:#253437;color:white;padding:9px 16px;border-radius:24px;text-decoration:none;display:inline-block;margin:3px}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:18px}figure{margin:0;min-width:0}img{display:block;width:100%;height:auto;border-radius:6px}figcaption{font-size:14px;font-weight:550;display:flex;justify-content:space-between;padding:9px 0;border-bottom:1px solid #d5d6cf}details img{max-width:min(850px,100%);margin:auto}summary{cursor:pointer}p,summary{margin:1rem 0;color:#525b54}body>p{font-size:13px}
</style><header><div><small>CHARACTER STUDY · """+hdr+"""</small><h1>"""+title+"</h1></div><div>"
    labels=dict(clay="白模",color="彩模",front="正面",side="侧面",back="背面",rear34="斜后方",
          portrait="近景",eyes="眼部",rear="背部细节",contact="关键接触",hero="主视图",crown="顶部",
          fabric="衣料",temple="鬓角",hardware="五金",profile="侧脸",heels="后跟")
    labels['front34']='前四分之三'
    if picture and r.get('fidelity')=='strong':
        head+='<a href="'+link(folder.name+'-match.html')+'">与原图叠加对照</a>'
    if picture and r.get('face'):
        head+='<a href="'+link(folder.name+'-face.html')+'">脸部与原画对照</a>'
        labels['facecrop']='同角度脸部'
    for key,item in r["scenes"].items():
        head+=f'<a href="{link(item["file"])}" download>{labels[key]} .blend</a>'
    head+="</div></header>"
    if picture:
        head+='<details><summary>展开原始参考图</summary><img alt="原图" src="../'+link(picture.name)+'"></details>'
    for mode,item in r["scenes"].items():
        inv=item["inventory"]
        head+=f'<h2>{labels[mode]}　<small>{inv["height"]:.3f} m · {inv["objects"]:,} 部件 · {inv["triangles"]:,} 三角面</small></h2>'
        details=io.detail_views(r['plan'])
        for group in (["hero",*io.SHOTS,*(k for k in details if r["plan"][k].get("full_figure"))],
                      ["facecrop",*(k for k in details if not r["plan"][k].get("full_figure"))]):
            figures=[]
            for view in group:
                key=mode+"."+view
                if key not in r["renders"]:
                    continue
                row=r["renders"][key]
                src=link(row["file"])
                w,h=row["size"]
                name=text(labels.get(view,view))
                figures.append(f'<figure><a href="{src}"><img src="{src}" width="{w}" height="{h}" alt="{text(key)}"></a><figcaption>{name} <small>{w} × {h}</small></figcaption></figure>')
            if figures:
                head+="<section>"+"".join(figures)+"</section>"
    head+="<p>点击图像查看原尺寸。白模保留材质的灰阶分区。</p></html>"
    path=folder/(folder.name+"-gallery.html")
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(head)
    return path


def validate_render(folder,r,*,final=False):
    io.check_evidence(folder,r)
    scope=r.get("looks","both")
    need(scope in ("clay","both"),"Unknown delivery scope")
    required=io.MODES if scope=="both" and (final or r.get("iteration",0)>0) else ("clay",)
    need(all(k.split(".")[0] in required for k in r["renders"]),"Unexpected view outside delivery scope")
    need(set(r["scenes"])==set(required),"A look is missing")
    for m in required:
        scene=r["scenes"][m]
        need(scene["inventory"]["triangles"]>0 and scene["inventory"]["objects"]>0,"No evaluated surface")
        for key in io.SHOTS+io.detail_views(r['plan'])+(("hero",) if final else ()):
            need(m+"."+key in r["renders"],"A required view is missing")
    for k,row in r["renders"].items():
        p=io.child(folder,row["file"])
        with p.open("rb") as f:
            b=f.read(24)
        need(b[:8]==b"\x89PNG\r\n\x1a\n" and list(struct.unpack(">II",b[16:24]))==row["size"],
             "Unexpected resolution or invalid PNG: "+p.name)
        if final:
            need(max(row["size"])>=2048 and row["samples"]>=24,"Final renders must be HD")
    need(min(min(v) for v in r["margins"].values())>0,"A full-length view is clipped")
    if len(required)==2:
        need(r["clay_color_vertex_error_m"]<=r["scenes"]["clay"]["inventory"]["height"]*1.e-6,
             "Geometry parity check failed")


def check_review(record,r,*,accept_ok):
    if r.get("fidelity")=="strong":
        need(io.real_text(record.get("overlay"),6) and
             record["overlay"].strip() not in {str(record.get(k,"")).strip() for k in NOTES},
             "Describe the observed alignment and a specific silhouette or feature in overlay.")
    if r.get('face'):
        components.activate('face')
        from face_review import check
        check(record,r)
    need(set(record["images"])==set(r["renders"]),"Record one observation for each render, using its exact key")
    items=[s.strip() for s in record["images"].values() if io.real_text(s,6)]
    need(len(set(items))==len(r["renders"]),"Write different, concrete observations for all images")
    for key in NOTES:
        need(io.real_text(record.get(key),6),"Missing specific review note: "+key)
    need(len({record[k].strip() for k in NOTES})==len(NOTES),"Separate findings, actions and remaining uncertainties")
    if record["decision"]=="accept":
        need(accept_ok and record["fix_kind"]=="none","Require two completed corrections and a third review before acceptance")
    else:
        choices=("geometry","material") if "color" in r["scenes"] else ("geometry",)
        need(record["decision"]=="revise" and record["fix_kind"] in choices,
             "Request a geometry revision, or a material revision when a color baseline exists")


def audit_history(j,*,complete=False):
    rows=io.reviewed(j)
    transition=j.history.get("paint_from")
    if transition is not None:
        if j.strong:
            need(j.history.get("clay_approval")==j.history.get("paint_approved"),"Missing strong-mode clay confirmation.")
        need(j.data.get("looks")=="clay" and 3<=transition<=len(rows)
             and rows[transition-1][2]["decision"]=="accept"
             and j.history.get("paint_approved")==j.history["done"][transition-1]["signed"],
             "Missing approved clay at the start of the color stage")
    for i,(where,r,record) in enumerate(rows):
        need((r.get("fidelity")=="strong")==j.strong,"A review belongs to a different fidelity mode")
        need(r.get("looks","both")==io.scope(j,i),"Review belongs to a different delivery scope")
        need(r["iteration"]==i and r["name"]==j.name and r["source"]==j.data["reference"]["sha256"],
             "History mismatch")
        need(r["plan"]==rows[0][1]["plan"] and r["rig"]==rows[0][1]["rig"] and
             r["detailed"]==rows[0][1]["detailed"],"Camera or light lock broken")
        need(record.get("seen") is True,"Missing visual review declaration")
        check_review(record,r,accept_ok=i>=2)
        if i:
            prev=rows[i-1]
            if i==transition:
                need(r["changed"]["paint"] is True and not r["changed"]["geometry"],"Unverified paint transition")
            else:
                need(prev[1]["config"]!=r["config"] and prev[2]["decision"]=="revise" and
                     r["changed"].get(prev[2]["fix_kind"]) is True,"No matching revision in saved geometry or material records")
                if prev[2]["fix_kind"]=="material":
                    need(not r["changed"]["geometry"],"Geometry changed in a material correction")
        if complete:
            validate_render(where,r)
    return rows


def paint(a,j):
    """Open the paint stage without rewriting the signed clay record or its files."""
    need(not j.history["pending"] and io.scope(j)=="clay","Finish the clay-only review before starting color")
    rows=audit_history(j,complete=True)
    need(len(rows)>=3 and rows[-1][2]["decision"]=="accept","Approve the clay model first")
    need(rows[-1][1]["contract"]==io.session_hash(j),"Restore the approved inputs before starting paint")
    if j.strong:
        need(a.clay_approved,"Wait for the user's explicit approval of this clay model before paint --clay-approved.")
        j.history["clay_approval"]=j.history["done"][-1]["signed"]
    j.history.update(paint_from=len(rows),paint_approved=j.history["done"][-1]["signed"])
    io.replace(j.history_file,j.history)
    print("PAINT",j.name,"Edit materials only. Preview now compares the evaluated geometry to the signed clay model.")


def preview(a,j):
    old=audit_history(j)
    n=len(old)
    if a.threads is None:
        a.threads=(old[0][1].get("threads") if old else None) or 9
    need(1<=a.threads<=1024,"Invalid thread count")
    need(not j.history["pending"],"Finish reviewing the pending preview before the next build")
    need(320<=a.size<=8192 and a.samples>=4,"Preview size >=320 and samples >=4")
    if old and j.history.get("paint_from")!=n:
        need(old[-1][2]["decision"]=="revise","Already approved. Use final, or reopen to request a new correction.")
        need(old[-1][1]["config"]!=io.current_config(j),
             "Correct the builder, geometry or palette before the next preview. Camera or sample edits do not count.")
    where=Path(tempfile.mkdtemp(dir=j.folder,prefix=j.name+f"-r{n:02d}-"))
    print("BUILD",where,flush=True)
    # Keep per-round source in the project, separate from the reusable tool.
    # Do not archive an unrelated project directory, histories or uploaded photos.
    snapshot=st.new_dir(where/"source")
    initial=io.session_hash(j)
    for path in (j.job,j.study_file):
        shutil.copyfile(path,snapshot/path.name)
    src=j.entry.parent
    need(not any(f.is_symlink() for f in src.rglob("*")),"Localize project files before archiving")
    copy=shutil.copytree(src,snapshot/src.name,
        ignore=shutil.ignore_patterns("__pycache__","*.pyc","*.blend1","*.tmp",".DS_Store","._*",".git"))
    need(io.tree_hash(copy)==io.tree_hash(src) and
         all(io.sha(snapshot/f.name)==io.sha(f) for f in (j.job,j.study_file)),"Incomplete round source copy")
    call(a,"preview",j,where)
    doc=io.report_file(where)
    r=io.read(doc)
    validate_render(where,r)
    need(initial==io.session_hash(j)==r["contract"] and r["iteration"]==n,"Project changed during preview")
    review=dict(report=io.sha(doc),images={k:"" for k in r["renders"]},**{k:"" for k in NOTES},
                decision="",fix_kind="")
    if j.strong:
        review["overlay"]=""
    if r.get('face'):
        components.activate('face')
        from face_review import template,panel
        review['face']=template(r['face'])
        panel(where,r,j.picture,prior=old[0] if old else None)
    io.write(io.critique_file(where),review)
    page=gallery(where,r,j.picture)
    j.history["pending"]=dict(folder=where.name,sha256=review["report"])
    io.replace(j.history_file,j.history)
    print("VIEW",page,"\nREVIEW",io.critique_file(where))
    if j.strong:
        from reference_match import entry
        # The pending preview is already durable if a large comparison exceeds local resources.
        entry(["--job",str(j.job),"--out",str(where/(where.name+"-match.html"))])


def sign(a,j):
    row=j.history["pending"]
    need(row,"No pending preview")
    need(a.seen,"View all images and compare them to the original before using --seen")
    where,r=io.evidence(j,row)
    need((r.get("fidelity")=="strong")==j.strong,"Preview fidelity changed")
    need(r["contract"]==io.session_hash(j),"Reviewed inputs changed. Restore them or explicitly discard the unreviewed run.")
    previous=audit_history(j)
    need(len(previous)==r["iteration"],"Wrong pending revision")
    record=io.read(io.critique_file(where))
    need(record["report"]==row["sha256"],"Review refers to a different preview")
    check_review(record,r,accept_ok=r["iteration"]>=2)
    if record["decision"]=="accept":
        need(io.sha(j.entry)!=io.sha(STARTER),"Replace the generic starter with reference-specific geometry before approval")
    record["seen"]=True
    lock=io.lock_file(where)
    if lock.exists():
        need(io.read(lock)==record,"Review record already exists")
    else:
        io.write(lock,record)
    j.history["done"].append({**row,"signed":io.sha(lock)})
    j.history["pending"]=None
    io.replace(j.history_file,j.history)
    print("REVIEWED",r["iteration"],record["decision"],record["fix_kind"])


def reopen(a,j):
    need(io.real_text(a.reason,6),"Explain which visible problem requires another correction")
    if a.op=="discard":
        row=need(j.history["pending"],"No pending preview")
        j.history.setdefault("discarded",[]).append(dict(entry=row,reason=a.reason))
        j.history["pending"]=None
    else:
        need(not j.history["pending"],"Review the pending images first")
        rows=audit_history(j)
        need(j.history.get("paint_from")!=len(rows),"Preview the requested color pass first")
        need(rows and rows[-1][2]["decision"]=="accept","reopen is for an approved model with a new finding")
        loc,r,last=rows[-1]
        # Preserve the prior approval as a separate record. Never rewrite approved files.
        row=j.history["done"][-1]
        note=dict(last,decision="revise",fix_kind=a.kind,change=a.reason)
        check_review(note,r,accept_ok=True)
        j.history.setdefault("reopened",[]).append(dict(entry=dict(row),reason=a.reason))
        replacement=loc/(loc.name+"-reopened.json")
        if replacement.exists():
            need(io.read(replacement)==note,"Different follow-up already exists")
        else:
            io.write(replacement,note)
        row.update(signed=io.sha(replacement),record=replacement.name)
    io.replace(j.history_file,j.history)
    print("READY FOR CORRECTION",j.name)


def final(a,j):
    need(not j.history["pending"],"There is a pending review")
    rows=audit_history(j,complete=True)
    need(len(rows)>=3 and rows[-1][2]["decision"]=="accept","Require two actual revisions and a final visual review")
    need(rows[-1][1]["contract"]==io.session_hash(j),"Changed input after approval. Restore it or reopen.")
    need(2048<=a.size<=16384 and a.samples>=24,"Final long edge >=2048 and samples >=24")
    where=a.out.expanduser().resolve()
    need(where not in (j.entry.parent,io.SKILL) and j.entry.parent not in where.parents and
         io.SKILL not in where.parents,"Keep renders outside source and Skill directories")
    st.new_dir(where)
    call(a,"final",j,where)
    r=io.read(io.report_file(where))
    validate_render(where,r,final=True)
    report=dict(name=j.name,source=r["source"],approved=rows[-1][1]["contract"],
                rounds=[dict(iteration=x["iteration"],changes=x.get("changed"),review=note) for loc,x,note in rows])
    io.write(where/(where.name+"-progress.json"),report)
    page=gallery(where,r)
    checks={p.name:io.sha(p) for p in sorted(where.iterdir()) if p.is_file()}
    io.write(where/(where.name+"-checksums.json"),checks)
    verify(where)
    print("VIEW",page)


def verify(where):
    folder=where.expanduser().resolve(strict=True)
    hits=list(folder.glob("*-checksums.json"))
    need(len(hits)==1,"Choose one completed delivery folder")
    checks=io.read(hits[0])
    for key,digest in checks.items():
        need(io.sha(io.child(folder,key))==digest,"Changed file: "+key)
    keys=[n for n in checks if n.endswith("-result.json")]
    need(len(keys)==1,"Missing final report")
    r=io.read(io.child(folder,keys[0]))
    validate_render(folder,r,final=True)
    need(r["reviewed"]>=3,"Insufficient reviews")
    print("VERIFIED",r["name"],r["reviewed"],"reviews",len(r["scenes"]),"masters",len(r["renders"]),"HD PNG")


def status(j):
    done=audit_history(j)
    pending=j.history.get("pending")
    print("LOOKS",io.scope(j))
    if j.strong:
        from session_check import inform
        inform(quiet_ok=True)
        print("MODE 强还原 · strong")
        last=pending or (j.history["done"][-1] if done else None)
        if last:
            loc=io.child(j.folder,last["folder"])
            for kind in ("match","face"):
                page=loc/(loc.name+"-"+kind+".html")
                if page.is_file():print(kind.upper(),page)
        if not pending and done and done[-1][2]["decision"]=="accept" and io.scope(j)=="clay":
            print("CLAY ONLY · deliver the clay model, then wait for user approval before paint --clay-approved.")
    print("ID",j.name,"\nSOURCE",j.picture,"\nMODEL",j.entry,"\nSTUDY",j.study_file)
    for loc,r,note in done:
        print("R",r["iteration"],loc.name,note["decision"],note["fix_kind"])
    if pending:
        loc,r=io.evidence(j,pending,files=False)
        print("VIEW",loc/(loc.name+"-gallery.html"),"\nREVIEW",io.critique_file(loc))
    else:
        print("NEXT","final" if done and done[-1][2]["decision"]=="accept" and j.history.get("paint_from")!=len(done) else "study / preview")


def cli(argv):
    if argv and argv[0]=="modelcheck":
        from session_check import entry
        return entry(argv[1:])
    if argv and argv[0] in ('modules','split'):
        return components.entry(argv)
    if argv and argv[0] in components.COMMANDS:
        components.activate(components.COMMANDS[argv[0]])
    if argv and argv[0] in ('facefit','faceproof'):
        from face_review import entry
        return entry(argv)
    if argv and argv[0]=='studio':
        from studio_transfer import entry
        return entry(argv[1:])
    if argv and argv[0]=='match':
        from reference_match import entry
        return entry(argv[1:])
    if argv and argv[0] in ('bundle','rebuild'):
        from transfer import entry
        return entry(argv)
    if argv and argv[0]=="install":
        from install_forge import entry
        return entry(argv[1:])
    if argv and argv[0]=="show":
        from showcase import entry
        return entry(argv[1:])
    if argv and argv[0]=="astra":
        from astra import entry
        return entry(argv[1:])
    if argv and argv[0] in ('atelier','demo'):
        from atelier import entry
        return entry(argv)
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ops=p.add_subparsers(dest="op",required=True)
    commands={
        "modelcheck":"check the current conversation for GPT-6.3 + ultra without changing settings",
        "modules":"list installed modules, optional modules and their dependencies",
        "split":"export an installable subset, resolving dependencies automatically",
        "facefit":"fit a new atelier face to measured curves in a disposable scene",
        "faceproof":"export the latest face comparison with an optional approved style reference",
        "studio":"bake an atelier project or rebuilt recipe into an offline Forma stage",
        "match":"check a measured reference against a signed or pending 3D build",
        "bundle":"copy approved project code and settings to a recipe, excluding the source image",
        "rebuild":"check or rebuild a trusted recipe on a second workstation",
        "install":"check and install an extracted Skill, keeping a backup when upgrading",
        "show":"publish verified Cycles turns, or use a separate trusted Blender Forma install",
        "astra":"check the local model catalog or launch a new interactive GPT-6.3 Astra session",
        "atelier":"fit customizable head, hair and garment modules to a new measured job",
        "demo":"build, save, reopen and render a reference-free calibration figure",
        "doctor":"check Blender, Cycles and Principled sockets",
        "labels":"import one set of offline annotations into a blank measurement block",
        "init":"copy an image into a new job and start its study",
        "study":"measure landmarks and swatches after annotation",
        "probe":"build twice, check extents and repeatability, without rendering or approving",
        "preview":"build, save, reopen, render and request a review",
        "paint":"start a first color pass on a signed clay-only model, with geometry locked",
        "review":"record a real visual inspection of all pending images",
        "status":"show project state and pending paths",
        "discard":"keep a damaged or stale unreviewed run outside the approved history",
        "reopen":"request a further correction after a flaw in an approved render",
        "final":"copy approved editable masters and render them in HD",
        "verify":"verify a finished handoff, even after moving or renaming it"}
    for op,msg in commands.items():
        if op in components.COMMANDS and not components.present(components.COMMANDS[op]):continue
        c=ops.add_parser(op,help=msg,description=msg)
        if op not in ("doctor","verify"):
            c.add_argument("--job",type=Path,required=True,help="path to a project JSON file")
        if op in ("init","doctor","study","probe","preview","final"):
            c.add_argument("--blender",help="Blender executable or .app bundle (default: discover via BLENDER_BIN or installation)")
            c.add_argument("--device",default="auto",help="auto, cpu, metal, optix, cuda, hip, oneapi")
            c.add_argument("--threads",type=int)
        if op=="labels":
            c.add_argument("--anchors",type=Path,required=True)
            c.add_argument("--primary",required=True,help="unique primary view label or identifier")
        if op=="init":
            c.add_argument("--strong",action="store_true",help="强还原: clay first, extra views, reference comparison and explicit paint confirmation")
            c.add_argument("--face",choices=('off','manual','auto'),help="optional two-eye comparison. Free-form jobs default to off")
            c.add_argument("--looks",choices=("clay","both"),help="default both, or clay when --strong")
            c.add_argument("--image",type=Path,required=True)
            c.add_argument("--name",required=True,help="up to 32 letters, numbers, _ or -")
            c.add_argument("--height",type=float,default=1.,help="overall height in metres")
            c.add_argument("--builder",type=Path,help="copy a trusted single-file starting model instead of the scaffold")
        if op=="paint":
            c.add_argument("--clay-approved",action="store_true",help="confirm that the user approved this clay model for color")
        if op=="review":
            c.add_argument("--seen",action="store_true",help="all frames and the reference were actually inspected")
        if op in ("discard","reopen"):
            c.add_argument("--reason",required=True)
        if op=="reopen":
            c.add_argument("--kind",choices=("geometry","material"),required=True)
        if op in ("preview","final"):
            c.add_argument("--size",type=int,default=768 if op=="preview" else 2560,help="long edge")
            c.add_argument("--samples",type=int,default=16 if op=="preview" else 96)
        if op=="final":
            c.add_argument("--out",type=Path,required=True,help="new delivery directory")
        if op=="verify":
            c.add_argument("--folder",type=Path,required=True)
    args=p.parse_args(argv)
    if args.op=="doctor":
        return call(args,"doctor")
    if args.op=="init":
        if args.face in ('manual','auto'):components.ensure('face')
        return start(args)
    if args.op=="verify":
        return verify(args.folder)
    j=io.resolve_job(args.job.expanduser(),check=args.op in ("probe","preview","review","final","paint"))
    if args.op=="probe":
        if args.threads is None:
            args.threads=9
        return call(args,"probe",j)
    if args.op=="labels":
        return import_labels(j,args)
    if args.op=="status":
        return status(j)
    actions=dict(paint=paint,study=analyze,preview=preview,review=sign,final=final,discard=reopen,reopen=reopen)
    return actions[args.op](args,j)


if __name__=="__main__":
    embedded=st.bpy is not None and st.bpy.app.background and bool(st.bpy.app.binary_path) and "--" in sys.argv
    try:
        cli(sys.argv[sys.argv.index("--")+1:] if embedded else sys.argv[1:])
    except SystemExit as err:
        if not embedded or err.code:
            if embedded:
                raise RuntimeError("Invalid command") from err
            raise
    except (ValueError,KeyError,OSError,RuntimeError,TypeError) as err:
        if embedded:
            raise
        print("ERROR",err,file=sys.stderr)
        sys.exit(2)
