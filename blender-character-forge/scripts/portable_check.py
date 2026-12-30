"""Check the package offline. Use Python 3.10+ or Blender in background mode.
Validate sources, imports, filesystem assumptions and launcher behavior
with a simulated application layout. This does not simulate a GPU or an OS.
"""
from pathlib import Path, PurePosixPath, PureWindowsPath
import ast
import json
import os
import re
import sys
import tempfile

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import studio_utils as st
import project_io as io
import components
need=st.need


def virtual_paths():
    with tempfile.TemporaryDirectory(prefix="study-") as raw:
        base=Path(raw).resolve()
        home=base/"帐户 Test"
        # These are empty fixtures, never executed and never looked up outside the fixture.
        bundle=home/"Applications"/"Blender 4.5.app"
        mac=bundle/"Contents"/"MacOS"/"Blender"
        apps=base/"System Apps"
        win=apps/"Blender Foundation"/"Blender 4.5"/"blender.exe"
        for f in [mac,win]:
            f.parent.mkdir(parents=True)
            f.touch()
        prog=base/'programs'/'blender'
        prog.parent.mkdir()
        prog.touch()
        search=list(st.blender_candidates('linux',{},home,lambda cmd:str(prog) if cmd=='blender' else None))
        need(prog in search,'POSIX PATH lookup failed')
        def paths(system,env):
            return list(st.blender_candidates(system,env,home,lambda n:None))
        need(bundle in paths("darwin",{}) and st.executable(bundle,"darwin")==mac,"macOS app lookup")
        need(win in paths("win32",{"ProgramFiles":str(apps)}) and st.executable(win.parent,"win32")==win,
             "Windows Blender folder lookup")
        relocated=base/"disk2"/apps.name/"Blender Foundation"/"Blender 4.5"/"blender.exe"
        relocated.parent.mkdir(parents=True)
        relocated.touch()
        def secondary():
            return list(st.blender_candidates("win32",{"ProgramFiles":str(apps)},home,lambda n:None,[base/"disk2"]))
        need(relocated not in secondary(),"Do not launch a stray file from a secondary volume")
        (relocated.parent/"4.5"/"scripts"/"startup").mkdir(parents=True)
        need(relocated in secondary(),"Relocated Blender distribution")
        need(paths("darwin",{"BLENDER_BIN":str(bundle)})[0]==bundle,"Explicit override")
        for rawname in ("../outside",str(base.resolve()),"a/../../file"):
            try:
                io.child(base,rawname)
            except ValueError:
                continue
            raise AssertionError("Escaping project path")


def validate_catalog():
    for key,(hexcode,_,_) in st.CLAY.items():
        need(len(set([hexcode[i:i+2] for i in (0,2,4)]))==1,'Tinted clay role '+key)
    if components.present('atelier'):
        components.activate('atelier')
        sys.path.insert(1,str(components.folder('atelier')/'tests'))
        from catalog_check import validate_catalog as validate
        validate()

def scan():
    expected=components.all_files()
    files={}
    names=set()
    for p in sorted(ROOT.rglob("*")):
        need(not p.is_symlink(),"Symbolic links are not portable")
        if p.is_dir():
            continue
        name=p.relative_to(ROOT).as_posix()
        if "__pycache__" in p.parts or p.name in {".DS_Store","Thumbs.db"} or p.name.startswith("._"):
            continue
        need(not p.is_symlink() and p.resolve()==p,"Symbolic links are not portable")
        need(name.casefold() not in names,"Windows file collision")
        names.add(name.casefold())
        files[name]=io.sha(p)
        if p.suffix==".webp":
            need(name.startswith("modules/examples/assets/quality/") and p.stat().st_size<524288,"Unknown benchmark "+name)
            blob=p.read_bytes()
            need(blob[:4]==b'RIFF' and blob[8:12]==b'WEBP' and len(blob)==int.from_bytes(blob[4:8],'little')+8,
                 'Invalid WebP calibration '+name)
            need(not any(x in blob for x in (b'EXIF',b'XMP ')),"Remove private metadata "+name)
            continue
        if p.suffix=='.json':
            need(name=="assets/core-files.json" or name in {"/".join(("modules",key,"module.json")) for key in components.PACKS},
                 "Unexpected data file "+name)
        need(p.suffix in (".json",".py",".md",".html",".yaml",".ps1",".sh",".js"),"Unexpected asset "+name)
        text=p.read_text(encoding="utf-8")
        need(not text.startswith("\ufeff") and "\x00" not in text,"Invalid UTF-8 source")
        need(not re.search(r"(?i)(?:\b[A-Z]:[\\/]|\bfile:/{2}|[/](?:Users|home|private|mnt|Volumes|tmp|Applications|var)[/]|\\\\[A-Za-z0-9._-]+\\[A-Za-z0-9])",text),
             "Host path in "+name)
        if p.suffix==".py":
            tree=ast.parse(text,filename=name,feature_version=(3,10))
            for node in ast.walk(tree):
                if isinstance(node,ast.Constant) and isinstance(node.value,str):
                    s=node.value
                    if not s or "\n" in s or s.startswith("//") or len(s)>200:
                        continue
                    need(not PureWindowsPath(s).drive and not (len(s)>1 and PurePosixPath(s).is_absolute()),
                         "Non-portable string in "+name+" line "+str(node.lineno))
        if p.suffix==".md":
            for match in re.finditer(r"\]\(([^)\s#]+)(?:#[^)]*)?\)",text):
                link=match[1]
                if link.startswith("https://"):
                    continue
                target=(p.parent/link).resolve()
                need(ROOT in target.parents and target.is_file(),"Missing internal reference in "+name+" -> "+link)
    need(expected==set(files),"Missing or unrecognized files in the portable package: "+str(sorted(set(files)^expected)))
    if components.present('examples'):
        plates={k.removeprefix('modules/examples/'):v for k,v in files.items() if k.startswith('modules/examples/assets/quality/')}
        need(plates and io.fingerprint(plates)==io.read(components.folder('examples')/'module.json')['plates_hash'],
             "Incomplete or changed calibration images")
    return len(files),io.fingerprint(files)


def main():
    need(sys.version_info>=(3,10),"Use Python 3.10+ or Blender 4.x")
    need(st.linear("#ffffff")== (1.,1.,1.) and abs(st.linear("808080")[0]-.2158605)<1.e-6,"sRGB transfer")
    need(st.resolution({"u":dict(aspect=(4,5))},"u",2560)==(2048,2560),"Portrait camera")
    virtual_paths()
    n,sha=scan()
    validate_catalog()
    # Offline unit checks. Do not query a live conversation during generic installation checks.
    from session_check import assess
    for model in ("gpt-6.3","GPT-6.3-Astra"):
        good=assess(model,"ultra")
        need(good["status"]=="match" and not good["message"],"A matching model and effort should be quiet")
    need(assess("gpt-6.3-mini","ultra")["mismatched"]==["model"],"Use exact supported IDs")
    for effort in ("low","medium","high","xhigh","max","persistent"):
        result=assess("gpt-6.3-astra",effort)
        need(result["mismatched"]==["reasoningEffort"] and result["message"],"Expected ultra specifically")
    need(assess(None,"ultra")["status"]=="unknown" and assess("gpt-6.3",None)["status"]=="unknown",
         "Never infer unavailable settings")
    need(io.face_mode({'measure':{'points':{'eye_l':[0,1]}}})=='off','Unrequested face analysis')
    sample=('lens','hinge','panel','foot')
    need(io.detail_views(dict.fromkeys((*io.SHOTS,'hero',*sample)))==sample,'Unrequested human shots')
    if components.present('face'):
        components.activate('face')
        from face_targets import inspect_marks
        from face_review import template
        need(callable(inspect_marks) and isinstance(template(),dict),'Missing face functions')
        minimal=template({'method':'visual','landmarks':dict(eye_l=[2,3],eye_r=[6,3])})
        need(set(minimal)=={'eye_l','eye_r','correct','exceptions'},'Custom visual review assumed unmarked anatomy')
        need('jaw' in template({'method':'projected'}),'Projected evidence scope is incomplete')
    if components.present('atelier'):
        from face_test import exercise
        exercise()
    if components.present('examples'):
        from example_checks import exercise_examples
        exercise_examples()
    print("PASS",n,"portable files", "no project directories","Windows / macOS / Linux discovery fixtures","bundle hash",sha)


if __name__=="__main__":
    main()
