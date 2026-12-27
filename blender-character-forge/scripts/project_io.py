"""Portable project contract. Paths in a job are relative to the job directory."""
from pathlib import Path, PureWindowsPath
from types import SimpleNamespace
import os, sys, json, hashlib, tempfile, re, math
import studio_utils as studio

HERE=Path(__file__).resolve().parent
SKILL=HERE.parent
need=studio.need
write=studio.write_json
sha=studio.digest
MODES=("clay","color")
SHOTS=("front","side","back","rear34")
DETAILS=("portrait","eyes","rear","contact")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def replace(path, data):
    """Atomic update, used only for the internal index of an active job."""
    name=None
    try:
        with tempfile.NamedTemporaryFile("w",encoding="utf-8",newline="\n",dir=path.parent,delete=False) as f:
            name=f.name
            json.dump(data,f,ensure_ascii=False,allow_nan=False,indent=2)
            f.write("\n")
        os.replace(name,path)
    finally:
        if name and Path(name).exists():
            Path(name).unlink()


def child(base, rel):
    need(isinstance(rel,str) and rel and not PureWindowsPath(rel).drive and
         not Path(rel).is_absolute() and "\\" not in rel and ".." not in Path(rel).parts,
         "Expected a relative path contained in this project")
    base=base.resolve()
    dest=(base/rel).resolve()
    need(base in dest.parents,"Refusing to leave the current project")
    return dest


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,
                         allow_nan=False,separators=(",",":")).encode("utf-8")).hexdigest()


def tree_hash(directory,pattern="*"):
    result={}
    for p in sorted(directory.rglob(pattern)):
        if any(s in (".git","__pycache__",".DS_Store","Thumbs.db") for s in p.relative_to(directory).parts):
            continue
        if p.is_file() and not p.name.startswith("._"):
            name=p.relative_to(directory).as_posix()
            need(p==child(directory,name),"Linked files are not portable")
            if p.suffix.lower() not in (".pyc",".blend1",".tmp"):
                result[name]=sha(p)
    return fingerprint(result)


def real_text(s,n=2):
    return isinstance(s,str) and len(s.strip())>=n and not re.fullmatch(r"(?i:ok|pass|todo|tbd|true|yes|已看|通过|正常|无异常|无问题|合格|完成|同上|同前|无|良好|很好|看过了|没问题|无需修改|n/a|[.、。…-]+)", s.strip())


def check_box(box,w,h):
    need(isinstance(box,list) and len(box)==4 and all(isinstance(i,int) for i in box),"Expected x,y,width,height in pixels")
    x,y,b,c=box
    need(0<=x and 0<=y and b>0 and c>0 and x+b<=w and y+c<=h,"Sample region outside image")
    return box


def check_brief(data):
    brief=data["brief"]
    for k in ("pose","depth","expression","hair","contact","scale_source"):
        need(real_text(brief[k]),"Describe "+k+" in the job before preview")
    for k in ("identity","unknown"):
        a=brief[k]
        need(isinstance(a,list) and len(a)>=(3 if k=="identity" else 1) and
             all(real_text(s) for s in a),"Record distinctive features and inferred depth / occlusion")
    need(len(set(brief["identity"]))>=3,"Specify at least three different identity features")
    palette=brief["palette"]
    need(isinstance(palette,dict) and len(palette)>=2,"Map material roles to sRGB swatches")
    for c in palette.values():
        studio.linear(c)
    need(.001<=data["height_m"]<=10000,"Height must be a positive length in metres")
    m=data["measure"]
    need(all(m.get(k) is not None for k in ("top","bottom","axis_x","main")),
         "Mark main [x,y,width,height], top, bottom and axis_x. Coordinates start at the top left.")
    need(len(m["points"])>=5 and len({tuple(x) for x in m["points"].values()})>=5,
         "Mark five distinct visible points in the primary view. Left/right = image sides.")
    need(all(isinstance(v,str) and re.fullmatch(r"#?[a-fA-F0-9]{6}",v) for v in palette.values()),
         "Use sRGB hex strings in the palette.")
    need(len(m["swatches"])>=2,"Measure at least two patches (body and an accent)")
    need(isinstance(data["design"],dict),"design must be an object")


def study_contract(data):
    return fingerprint(dict(measure=data["measure"],reference=data["reference"],height=data["height_m"]))


def resolve_job(file,*,check=False):
    path=Path(file).resolve(strict=True)
    data=read(path)
    need(data["format"]==2,"Unsupported job format")
    name=studio.portable_id(data["id"])
    need(path.suffix.lower()==".json","Job must be a JSON file")
    need(len(name)<=32,"Keep the ID to 32 characters to leave room for camera suffixes")
    root=path.parent
    pic=child(root,data["reference"]["file"])
    need(sha(pic)==data["reference"]["sha256"],"Reference bytes differ. Keep the reference fixed or create a new project.")
    model=child(root,data["builder"])
    need(model.is_file() and model.suffix==".py" and model.parent.parent==root,"Expected a Python entry in a direct project subdirectory")
    timeline=child(root,name+"-history.json")
    history=read(timeline)
    need(history["id"]==name and history["reference"]==data["reference"]["sha256"]
         and history["builder"]==data["builder"],"Wrong history or changed project identity")
    need(data.get("looks","both") in ("clay","both") and
         data.get("looks","both")==history.get("looks","both"),
         "Project scope changed outside the workflow. To color a reviewed clay job use paint.")
    study=child(root,name+"-study.json")
    if check:
        check_brief(data)
        need(study.is_file() and read(study)["contract"]==study_contract(data) and
             sha(study)==history.get("study"),
             "Run study after editing measurement fields")
    return SimpleNamespace(job=path,folder=root,data=data,name=name,picture=pic,entry=model,
        history_file=timeline,history=history,study_file=study,height=float(data["height_m"]))


def scope(j, iteration=None):
    """Keep clay delivery locked until a signed, explicit paint transition."""
    i=len(j.history['done']) if iteration is None else iteration
    boundary=j.history.get("paint_from")
    if boundary is not None and i>=boundary:
        return "both"
    return j.data.get("looks","both")


def current_config(j):
    """Only design code and parameters count as intended changes. Never samples."""
    return fingerprint(dict(builder=tree_hash(j.entry.parent),params=j.data["design"],height=j.height,
                  colors=j.data["brief"]["palette"],measure=j.data["measure"]))


def session_hash(j):
    return fingerprint(dict(config=current_config(j),brief=j.data["brief"],study=sha(j.study_file),
                            reference=sha(j.picture),looks=scope(j),sdk=tree_hash(HERE,"*.py")))


def context(j):
    """Public builder contract. No machine-specific data is serialized."""
    return SimpleNamespace(name=j.name,design=j.data["design"],height=j.height,
                brief=j.data["brief"],palette=j.data["brief"]["palette"],measure=j.data["measure"],
                study=read(j.study_file),model_dir=j.entry.parent)


def report_file(folder):
    return folder/(folder.name+"-result.json")


def critique_file(folder):
    return folder/(folder.name+"-review.json")


def lock_file(folder):
    return folder/(folder.name+"-signed.json")


def check_evidence(folder,r,expect_files=True):
    need(set(r["renders"]) and set(r["scenes"]),"Incomplete preview")
    for obj in list(r["scenes"].values())+list(r["renders"].values()):
        p=child(folder,obj["file"])
        if expect_files:
            need(p.is_file() and sha(p)==obj["sha256"],"Changed or missing evidence: "+p.name)


def review_path(folder,item):
    return child(folder,item["record"]) if item.get("record") else lock_file(folder)


def evidence(j,item,files=True):
    folder=child(j.folder,item["folder"])
    doc=report_file(folder)
    need(sha(doc)==item["sha256"],"Changed revision report")
    result=read(doc)
    check_evidence(folder,result,files)
    if item.get("signed"):
        need(sha(review_path(folder,item))==item["signed"],"A signed review was changed")
    return folder,result


def reviewed(j):
    rows=j.history["done"]
    result=[]
    for row in rows:
        folder,report=evidence(j,row,files=False)
        record=read(review_path(folder,row))
        need(record["report"]==row["sha256"],"Review refers to another run")
        result.append((folder,report,record))
    return result
