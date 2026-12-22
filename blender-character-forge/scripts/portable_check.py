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


def scan():
    expected={
        "SKILL.md",
        "agents/openai.yaml",
        "assets/starter.py",
        "assets/landmarks.html",
        "assets/compare-template.html",
        "assets/visibility-template.html",
        "references/checklist.md",
        "references/modeling.md",
        "references/iteration.md",
        "references/diagnostics.md",
        "references/sculpting.md",
        "scripts/studio_utils.py",
        "scripts/form_utils.py",
        "scripts/shape_transfer.py",
        "scripts/project_io.py",
        "scripts/render_job.py",
        "scripts/workflow.py",
        "scripts/inspect_asset.py",
        "scripts/check_projection.py",
        "scripts/check_controls.py",
        "scripts/compare_scenes.py",
        "scripts/compare_visibility.py",
        "scripts/locate_watch.py",
        "scripts/stage_views.py",
        "scripts/material_pass.py",
        "scripts/portable_check.py",
        "scripts/silhouette.py",
        "scripts/geometry.py",
        "scripts/facial_system.py",
        "scripts/hair_system.py",
        "scripts/clothing.py",
        "scripts/materials.py",
        "scripts/module_check.py",
        "scripts/run.sh",
        "scripts/run.ps1"
    }
    files={}
    names=set()
    for p in sorted(ROOT.rglob("*")):
        if p.is_dir():
            continue
        name=p.relative_to(ROOT).as_posix()
        if "__pycache__" in p.parts or p.name in {".DS_Store","Thumbs.db"} or p.name.startswith("._"):
            continue
        need(not p.is_symlink() and p.resolve()==p,"Symbolic links are not portable")
        need(name.casefold() not in names,"Windows file collision")
        names.add(name.casefold())
        files[name]=io.sha(p)
        need(p.suffix in (".py",".md",".html",".yaml",".ps1",".sh"),"Unexpected asset "+name)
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
    return len(files),io.fingerprint(files)


def main():
    need(sys.version_info>=(3,10),"Use Python 3.10+ or Blender 4.x")
    need(st.linear("#ffffff")== (1.,1.,1.) and abs(st.linear("808080")[0]-.2158605)<1.e-6,"sRGB transfer")
    need(st.resolution({"u":dict(aspect=(4,5))},"u",2560)==(2048,2560),"Portrait camera")
    virtual_paths()
    n,sha=scan()
    print("PASS",n,"portable source files", "no project data","Windows / macOS discovery fixtures","bundle hash",sha)


if __name__=="__main__":
    main()
