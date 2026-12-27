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
    """Resolve all allowed assemblies without importing Blender or executing a builder."""
    from atelier import HAIR, OUTFIT, MOODS, RECIPES, assembly
    from itertools import product
    need(len(HAIR)==len(OUTFIT)==len(RECIPES)==8,'Check the pattern table')
    for cut,coat,mood in RECIPES.values():
        need(cut in HAIR and coat in OUTFIT and mood in MOODS,'Incomplete recipe')
    for key,(hexcode,_,_) in st.CLAY.items():
        need(len(set([hexcode[i:i+2] for i in (0,2,4)]))==1,'Tinted clay role '+key)
    cache={}
    known=set(sys.stdlib_module_names)|{'bpy','bmesh','mathutils','numpy','custom'}
    known.update(q.stem for q in HERE.glob('*.py'))
    for h,o in product(HAIR,OUTFIT):
        sources,generated=assembly({'hair':h,'outfit':o},'TestEntry.py')
        local={Path(n).stem for n in (*sources,*generated)}
        for name in (*sources,*generated):
            key=sources[name] if name in sources else generated[name]
            if key not in cache:
                tree=ast.parse(sources[name].read_text(encoding='utf-8') if name in sources else generated[name],feature_version=(3,10))
                parents=set()
                for node in ast.walk(tree):
                    if isinstance(node,ast.ImportFrom) and node.module:parents.add(node.module.split('.')[0])
                    if isinstance(node,ast.Import):parents.update(n.name.split('.')[0] for n in node.names)
                cache[key]=parents
            # Imports in the optional branches of these shared utilities are lazy.
            # Each dependency must exist in precisely the applicable combinations.
            guarded=set()
            if Path(name).stem=='character' and o!='knit':guarded.add('weight')
            if Path(name).stem=='tresses' and h!='pony':guarded.add('wind')
            if Path(name).stem=='ice' and h!='curls':guarded.add('shield')
            if Path(name).stem=='dye' and not HAIR[h][2]:guarded.add('groom_paint')
            if Path(name).stem=='dye' and not OUTFIT[o][2]:guarded.add('cloth_paint')
            missing=cache[key]-known-local-guarded
            need(not missing,f'Missing import for {h}/{o}: {name} {sorted(missing)}')
    print('PATTERNS',len(HAIR)*len(OUTFIT),'assemblies resolved offline. Geometry requires Blender.')

def scan():
    expected={
        "references/studio.md",
        "scripts/studio_transfer.py",
        "assets/studio/combguides.py",
        "assets/studio/edge_filter.py",
        "assets/studio/geometry.py",
        "assets/studio/lighting.js",
        "assets/studio/lumibake.py",
        "assets/studio/proxy.py",
        "assets/studio/run_stage.py",
        "assets/studio/softfield.py",
        "assets/studio/surfaces.py",
        "assets/studio/webcast.py",
        "SKILL.md",
        "agents/openai.yaml",
        "assets/atelier/core/athletic.py",
        "assets/atelier/core/character.py",
        "assets/atelier/core/complexion.py",
        "assets/atelier/core/deck.py",
        "assets/atelier/core/detail.py",
        "assets/atelier/core/dye.py",
        "assets/atelier/core/features.py",
        "assets/atelier/core/fibres.py",
        "assets/atelier/core/fit.py",
        "assets/atelier/core/granular.py",
        "assets/atelier/core/ice.py",
        "assets/atelier/core/lookmaterial.py",
        "assets/atelier/core/monitors.py",
        "assets/atelier/core/pattern_color.py",
        "assets/atelier/core/pigment.py",
        "assets/atelier/core/pile.py",
        "assets/atelier/core/ribbed.py",
        "assets/atelier/core/roundjaw.py",
        "assets/atelier/core/sew.py",
        "assets/atelier/core/shadecast.py",
        "assets/atelier/core/studioart.py",
        "assets/atelier/core/textile.py",
        "assets/atelier/core/surface_details.py",
        "assets/atelier/core/tresses.py",
        "assets/atelier/cuts/bob/bob.py",
        "assets/atelier/cuts/bob/hues.py",
        "assets/atelier/cuts/cap/coils.py",
        "assets/atelier/cuts/cap/hues.py",
        "assets/atelier/cuts/cap/rufous.py",
        "assets/atelier/cuts/cap/sandlot.py",
        "assets/atelier/cuts/curls/coils.py",
        "assets/atelier/cuts/curls/hues.py",
        "assets/atelier/cuts/curls/powder.py",
        "assets/atelier/cuts/curls/shield.py",
        "assets/atelier/cuts/knots/chignon.py",
        "assets/atelier/cuts/knots/coils.py",
        "assets/atelier/cuts/knots/hues.py",
        "assets/atelier/cuts/pony/hues.py",
        "assets/atelier/cuts/pony/pony.py",
        "assets/atelier/cuts/pony/wind.py",
        "assets/atelier/cuts/shag/coils.py",
        "assets/atelier/cuts/shag/hues.py",
        "assets/atelier/cuts/shag/ink.py",
        "assets/atelier/cuts/shag/spectacles.py",
        "assets/atelier/cuts/spikes/hues.py",
        "assets/atelier/cuts/spikes/spikes_pattern.py",
        "assets/atelier/cuts/waves/hues.py",
        "assets/atelier/cuts/waves/waves_pattern.py",
        "assets/atelier/wear/denim/denim_pattern.py",
        "assets/atelier/wear/field/field_pattern.py",
        "assets/atelier/wear/fleece/fleece_dye.py",
        "assets/atelier/wear/fleece/parka.py",
        "assets/atelier/wear/fleece/winter.py",
        "assets/atelier/wear/knit/aran.py",
        "assets/atelier/wear/knit/corduroy.py",
        "assets/atelier/wear/knit/derby.py",
        "assets/atelier/wear/knit/gingham.py",
        "assets/atelier/wear/knit/knit_dye.py",
        "assets/atelier/wear/knit/mustard.py",
        "assets/atelier/wear/knit/nap.py",
        "assets/atelier/wear/knit/schoolbag.py",
        "assets/atelier/wear/knit/weight.py",
        "assets/atelier/wear/puffer/downcoat.py",
        "assets/atelier/wear/puffer/puffer_dye.py",
        "assets/atelier/wear/puffer/ridge.py",
        "assets/atelier/wear/rain/mac.py",
        "assets/atelier/wear/rain/puddle.py",
        "assets/atelier/wear/rain/rain_dye.py",
        "assets/atelier/wear/track/balloon.py",
        "assets/atelier/wear/track/court.py",
        "assets/atelier/wear/track/track_dye.py",
        "assets/atelier/wear/track/tracktop.py",
        "assets/atelier/wear/varsity/court.py",
        "assets/atelier/wear/varsity/khaki.py",
        "assets/atelier/wear/varsity/varsity.py",
        "assets/atelier/wear/varsity/varsity_dye.py",
        "assets/compare-template.html",
        "assets/forma-looks.js",
        "assets/landmarks.html",
        "assets/quality/alpine-clay-contact.webp",
        "assets/quality/alpine-clay.webp",
        "assets/quality/alpine-color-portrait.webp",
        "assets/quality/alpine-color.webp",
        "assets/quality/frost-clay-mouth.webp",
        "assets/quality/frost-clay.webp",
        "assets/quality/frost-color-portrait.webp",
        "assets/quality/frost-color.webp",
        "assets/quality/rain-clay.webp",
        "assets/quality/rain-color-contact.webp",
        "assets/quality/rain-color-portrait.webp",
        "assets/quality/rain-color.webp",
        "assets/quality/skate-clay.webp",
        "assets/quality/skate-color-boots.webp",
        "assets/quality/skate-color-portrait.webp",
        "assets/quality/skate-color.webp",
        "assets/quality/sport-clay.webp",
        "assets/quality/sport-color-contact.webp",
        "assets/quality/sport-color-portrait.webp",
        "assets/quality/sport-color.webp",
        "assets/quality/stereo-clay-rear.webp",
        "assets/quality/stereo-clay.webp",
        "assets/quality/stereo-color-portrait.webp",
        "assets/quality/stereo-color.webp",
        "assets/quality/street-clay-rear.webp",
        "assets/quality/street-clay.webp",
        "assets/quality/street-color-portrait.webp",
        "assets/quality/street-color.webp",
        "assets/quality/study-clay.webp",
        "assets/quality/study-color-contact.webp",
        "assets/quality/study-color-portrait.webp",
        "assets/quality/study-color.webp",
        "assets/starter.py",
        "assets/turntable.html",
        "assets/visibility-template.html",
        "references/atelier.md",
        "references/benchmarks.md",
        "references/checklist.md",
        "references/diagnostics.md",
        "references/iteration.md",
        "references/modeling.md",
        "references/portability.md",
        "references/sculpting.md",
        "scripts/astra.py",
        "scripts/atelier.py",
        "scripts/atelier_test.py",
        "scripts/check_controls.py",
        "scripts/check_projection.py",
        "scripts/clothing.py",
        "scripts/compare_scenes.py",
        "scripts/compare_visibility.py",
        "scripts/facial_system.py",
        "scripts/form_utils.py",
        "scripts/forma_output.py",
        "scripts/forma_swatches.py",
        "scripts/geometry.py",
        "scripts/hair_system.py",
        "scripts/inspect_asset.py",
        "scripts/install_forge.py",
        "scripts/locate_watch.py",
        "scripts/material_pass.py",
        "scripts/materials.py",
        "scripts/module_check.py",
        "scripts/portable_check.py",
        "scripts/project_io.py",
        "scripts/render_job.py",
        "scripts/run.ps1",
        "scripts/run.sh",
        "scripts/shape_transfer.py",
        "scripts/showcase.py",
        "scripts/silhouette.py",
        "scripts/stage_views.py",
        "scripts/studio_utils.py",
        "scripts/surface_proof.py",
        "scripts/transfer.py",
        "scripts/turntable.py",
        "scripts/workflow.py",
        "scripts/reference_match.py",
        "assets/reference-match.html",
        "references/identity-proof.md",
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
        if p.suffix==".webp":
            need(name.startswith("assets/quality/") and p.stat().st_size<524288,"Unknown benchmark "+name)
            blob=p.read_bytes()
            need(blob[:4]==b'RIFF' and blob[8:12]==b'WEBP' and len(blob)==int.from_bytes(blob[4:8],'little')+8,
                 'Invalid WebP calibration '+name)
            need(not any(x in blob for x in (b'EXIF',b'XMP ')),"Remove private metadata "+name)
            continue
        need(p.suffix in (".py",".md",".html",".yaml",".ps1",".sh",".js"),"Unexpected asset "+name)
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
    plates={k:v for k,v in files.items() if k.startswith("assets/quality/")}
    need(len(plates)==32 and io.fingerprint(plates)=="0fc89bf4c1b8db3d1955ef03a58e446bec498faf6143615a8d3ffb84d068cae6",
         "Incomplete or changed calibration images")
    return len(files),io.fingerprint(files)


def main():
    need(sys.version_info>=(3,10),"Use Python 3.10+ or Blender 4.x")
    need(st.linear("#ffffff")== (1.,1.,1.) and abs(st.linear("808080")[0]-.2158605)<1.e-6,"sRGB transfer")
    need(st.resolution({"u":dict(aspect=(4,5))},"u",2560)==(2048,2560),"Portrait camera")
    virtual_paths()
    n,sha=scan()
    validate_catalog()
    print("PASS",n,"portable files", "no project directories","Windows / macOS / Linux discovery fixtures","bundle hash",sha)


if __name__=="__main__":
    main()
