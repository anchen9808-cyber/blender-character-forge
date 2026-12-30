"""Portable Cycles studio for editable characters. Python >=3.10 and Blender >=4.0.

No side effects on import. Blender location: explicit --blender / BLENDER_BIN,
PATH, installed applications. macOS accepts the application bundle or its inner
executable. Windows accepts the executable or its directory. Paths may contain
spaces; pass subprocess argument lists. No shell, network, plugin or HDRI needed.

Standalone: run this file via Blender -b --factory-startup --disable-autoexec
--python-exit-code 1 -P <script> -- --input <scene> --out <new-folder>.
Or use the library from a builder. World units are metres, front faces -Y,
Z is up. Hex colors are sRGB. Numeric tuples are LINEAR. Scale light energy
with height squared. Portrait and full-body cameras use the same world axes.
"""
from __future__ import annotations
import argparse
import hashlib
import math
import os
from pathlib import Path
import re
import shutil
import sys
import json

try:
    import bpy
    import numpy as np
    from mathutils import Vector
except ModuleNotFoundError:
    if "bpy" in sys.modules:
        raise
    bpy = None


def _version_key(p):
    return tuple(int(v) for v in re.findall(r"\d+", p.parent.name + " " + p.name))


def _fixed_volumes():
    """Local Windows disks only. Never crawl a drive or probe removable/network shares."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        kernel = ctypes.windll.kernel32
        mask = kernel.GetLogicalDrives()
        for index in range(26):
            if mask & (1 << index):
                root = chr(ord("A") + index) + ":" + os.sep
                if kernel.GetDriveTypeW(ctypes.c_wchar_p(root)) == 3:
                    yield Path(root)
    except (AttributeError, OSError):
        return


def blender_candidates(system=None, env=None, home=None, which=None, volumes=None):
    """Yield possible paths. Probe existence separately, so discovery is testable."""
    system = sys.platform if system is None else system
    env = os.environ if env is None else env
    home = Path.home() if home is None else Path(home)
    which = shutil.which if which is None else which
    if env.get("BLENDER_BIN"):
        yield Path(env["BLENDER_BIN"]).expanduser()
    if bpy and system == sys.platform and bpy.app.binary_path:
        yield Path(bpy.app.binary_path)
    found = which("blender")
    if found:
        yield Path(found)
    if system == "darwin":
        for base in (Path(home.anchor) / "Applications", home / "Applications"):
            yield base / "Blender.app"
            yield from sorted(base.glob("Blender*.app"), key=_version_key, reverse=True)
            yield from sorted(base.glob("Blender*/Blender*.app"), key=_version_key, reverse=True)
    elif system.startswith("win"):
        roots = [Path(env[k]) for k in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)") if env.get(k)]
        if env.get("LOCALAPPDATA"):
            roots.append(Path(env["LOCALAPPDATA"]) / "Programs")
        for base in dict.fromkeys(roots):
            for d in (base / "Blender Foundation", base):
                yield from sorted(d.glob("Blender*/blender.exe"), key=_version_key, reverse=True)
        # Relocated Windows installations. Try only vendor folders under Program Files.
        if volumes is None:
            volumes = _fixed_volumes() if env is os.environ else ()
        names = {Path(env[k]).name for k in ("ProgramW6432","ProgramFiles") if env.get(k)}
        for drive in volumes:
            for name in sorted(names):
                base = Path(drive) / name
                if base in roots:
                    continue
                try:
                    vendor = base / "Blender Foundation"
                    for app in sorted(vendor.glob("Blender*/blender.exe"), key=_version_key, reverse=True):
                        if any(d.is_dir() for d in app.parent.glob("[45].*/scripts/startup")):
                            yield app
                except OSError:
                    continue


def executable(candidate, system=None):
    p = Path(candidate).expanduser()
    if p.suffix.lower() == ".app":
        target = p / "Contents" / "MacOS"
        p = target / "Blender"
        if not p.is_file() and (target / "blender").is_file():
            p = target / "blender"
    elif p.is_dir():
        p = p / ("blender.exe" if (system or sys.platform).startswith("win") else "blender")
    return p.resolve()


def find_blender(explicit=None):
    if explicit:
        source = [shutil.which(str(explicit)) or explicit]
    elif os.environ.get("BLENDER_BIN"):
        source = [os.environ["BLENDER_BIN"]]
    else:
        source = blender_candidates()
    for raw in source:
        p = executable(raw)
        if p.is_file() and (os.name == "nt" or os.access(p, os.X_OK)):
            return p
    raise FileNotFoundError("Set BLENDER_BIN or pass --blender with an installed Blender 4.x/5.x executable or app bundle.")


def need(value, msg):
    if not value:
        raise ValueError(str(msg))
    return value


def no_gui():
    need(bpy and bpy.app.background, "Run in Blender background mode, in a fresh process")
    need(bpy.app.version >= (4, 0, 0), "Use Blender 4.0 or newer")


def digest(file):
    h = hashlib.sha256()
    with Path(file).open("rb") as fp:
        for block in iter(lambda: fp.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path, data):
    with Path(path).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")


def portable_id(value):
    # Filename stem supplied by the caller, not inferred from a personal path.
    need(isinstance(value, str) and re.fullmatch(r"[\w-]{1,48}", value), "Use 1-48 letters, numbers, _ or - for the asset ID")
    need(not re.fullmatch(r"(?i:con|prn|nul|aux|com[0-9]|lpt[0-9])", value), "Reserved filename")
    return value


def stem_for(path):
    value=re.sub(r"[^\w-]+","-",Path(path).stem).strip("-")[:36]
    return portable_id(value or ("id-"+hashlib.sha256(Path(path).name.encode()).hexdigest()[:8]))


def new_dir(path):
    p = Path(path).expanduser().resolve()
    p.mkdir(parents=True, exist_ok=False)
    return p


def nodes_on(owner):
    # On some newer releases use_nodes is deprecated. Check for a real tree.
    if not getattr(owner, "node_tree", None) or not getattr(owner, "use_nodes", True):
        if hasattr(owner, "use_nodes"):
            owner.use_nodes = True
    return need(getattr(owner, "node_tree", None), "No shader tree on " + owner.name)


def by_type(tree, node_id):
    node = next((n for n in tree.nodes if n.bl_idname == node_id), None)
    return need(node, "Missing " + node_id)


def principled(ma):
    return by_type(nodes_on(ma), "ShaderNodeBsdfPrincipled")


def socket(node, *names, required=True):
    for key in names:
        if node.inputs.get(key) is not None:
            return node.inputs[key]
    if required:
        raise KeyError(f"{node.bl_idname} is missing {names!r}")


def set_value(node, names, value, required=True):
    port = socket(node, *((names,) if isinstance(names, str) else names), required=required)
    if port is not None:
        port.default_value = value
    return port


def smooth_mesh(me):
    if hasattr(me, "shade_smooth"):
        me.shade_smooth()
    else:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))


def linear(rgb):
    if isinstance(rgb, str):
        s = rgb.lstrip("#")
        need(re.fullmatch("[0-9a-fA-F]{6}", s), "Expected a six-digit sRGB swatch")
        def decode(c):
            c /= 255
            return c / 12.92 if c <= .04045 else ((c+.055)/1.055)**2.4
        return tuple(decode(c) for c in bytes.fromhex(s))
    v = tuple(float(x) for x in rgb[:3])
    need(len(v) == 3 and all(x >= 0 and math.isfinite(x) for x in v), "Invalid linear RGB")
    return v


# Base, roughness, metallic, clearcoat, specular IOR level, sheen, subsurface, clay role.
# Neutral gray fallbacks are for form tests only. Supply project colors explicitly.
PRESETS = {
    "clay":    ("e0ded9", .58,  0.,   0.,  .29, 0.,  0.,  "body"),
    "vinyl":   ("bcbcbc", .415, 0., .113, .30, 0., .018, "body"),
    "skin":    ("b0b0b0", .554, 0.,   0.,  .24, 0., .101, "body"),
    "ceramic": ("ededed", .283, 0., .173, .32, 0.,  0.,  "satin"),
    "rubber":  ("414141", .604, 0.,   0.,  .20, .03, 0.,  "satin"),
    "enamel":  ("999999", .302, 0., .145, .278,0.,  0.,  "satin"),
    "brass":   ("acacac", .336,.687,.129, .464,0.,  0.,  "satin"),
    "denim":   ("646464", .805, 0.,   0.,  .23, .15, 0.,  "fabric"),
    "knit":    ("adadad", .748, 0.,   0.,  .27, .11, 0.,  "fabric"),
    "hair":    ("444444", .494, 0.,   0.,  .197,0.,  0.,  "hair"),
    "brow":    ("363636", .735, 0.,   0.,  .10, 0.,  0.,  "brow"),
    "lid":     ("484848", .587, 0.,   0.,  .18, 0.,  0.,  "rim"),
    "lip":     ("797979", .674, 0.,   0.,  .15, 0.,  0.,  "iris"),
    "sclera":  ("ededed", .349, 0., .105, .263,0.,  0.,  "white"),
    "iris":    ("454545", .365, 0., .022, .061,0.,  0.,  "iris"),
    "pupil":   ("101010", .238, 0., .021, .072,0.,  0.,  "pupil"),
    "glint":   ("ffffff", .185, 0., .021, .29, 0.,  0.,  "white"),
}
# A single neutral sculpt master across all casts, including rear rim light.
CLAY = {
    "body": ("dedede",.58,.29), "satin": ("c2c2c2",.49,.36),
    "iris": ("a6a6a6",.54,.33), "white": ("f8f8f8",.48,.35),
    "pupil": ("6c6c6c",.361,.273), "rim": ("858585",.44,.28),
    "hair": ("cfcfcf",.574,.25), "fabric": ("d8d8d8",.76,.27), "brow": ("b6b6b6",.38,.38)
}


def pbr(name, kind="vinyl", color=None, *, rough=None, metal=None, coat=None, spec=None,
        sheen=None, sss=None, scale=1., role=None, attribute=None, fiber=False):
    """Return a fresh Principled material. Use scale=height in metres for a whole figure."""
    need(kind in PRESETS, f"Unknown material. Pick one of {list(PRESETS)}")
    base,r0,m0,c0,s0,h0,t0,default_role = PRESETS[kind]
    vals = [a if a is not None else d for a,d in zip((rough,metal,coat,spec,sheen,sss),(r0,m0,c0,s0,h0,t0))]
    need(all(math.isfinite(v) and 0 <= v <= 1 for v in vals) and scale > 0, "PBR range or height")
    r,m,c,s,h,t = vals
    ma = bpy.data.materials.new(str(name))
    role = role or default_role
    need(role in CLAY, "Unknown clay role")
    ma["clay_role"] = role
    p = principled(ma)
    rgba = (*linear(color if color is not None else base),1.)
    ma.diffuse_color = rgba
    ma.metallic, ma.roughness = m,r
    for k,v in (("Base Color",rgba),("Roughness",r),("Metallic",m),("Coat Weight",c),
                ("Coat Roughness",.22),("Specular IOR Level",s),("Sheen Weight",h),("Subsurface Weight",t)):
        set_value(p,k,v)
    if t:
        set_value(p, "Subsurface Scale", .0038*scale)
        set_value(p, "Subsurface Radius", (1.,.44,.22))
    tree = ma.node_tree
    if attribute:
        attr = tree.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = attribute
        attr.location = (-600,210)
        tree.links.new(attr.outputs["Color"],p.inputs["Base Color"])
    if fiber:
        tc = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = (1540 if kind=="denim" else 935) / scale
        noise.inputs["Detail"].default_value = 2.6
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .155 if kind=="denim" else .092
        bump.inputs["Distance"].default_value = .000105*scale
        tc.location,noise.location,bump.location=(-1000,-120),(-735,-130),(-430,-150)
        tree.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"],p.inputs["Normal"])
    if kind == "glint":
        set_value(p, "Emission Color", rgba)
        set_value(p, "Emission Strength", .825)
    return ma


def choose_device(scene, mode="auto"):
    """Default to an available hardware backend, no preference files written.
    If a selected device cannot finish rendering, re-run with --device cpu.
    """
    scene.cycles.device = "CPU"
    if hasattr(scene.cycles,"denoising_use_gpu"):
        scene.cycles.denoising_use_gpu=False
    mode=mode.lower()
    if mode == "cpu":
        return "CPU"
    choices = ["METAL"] if sys.platform=="darwin" else ["OPTIX","CUDA","HIP","ONEAPI"]
    if mode!="auto":
        choices=[mode.upper()]
    try:
        prefs=bpy.context.preferences.addons["cycles"].preferences
    except (KeyError,AttributeError):
        return "CPU"
    for backend in choices:
        try:
            prefs.compute_device_type=backend
            if hasattr(prefs,"refresh_devices"):
                prefs.refresh_devices()
            else:
                prefs.get_devices()
            matched=[d for d in prefs.devices if d.type==backend]
            if not matched:
                continue
            for d in prefs.devices:
                d.use=(d.type==backend)
            scene.cycles.device="GPU"
            return backend
        except (AttributeError,TypeError,ValueError,RuntimeError):
            continue
    if mode!="auto":
        print("Unavailable backend",mode,"falling back to CPU",flush=True)
    return "CPU"


def private_output(scene):
    """Suppress file paths and scene notes in PNG metadata as well as visible stamps."""
    settings=scene.render
    for prop in settings.bl_rna.properties:
        key=prop.identifier
        if key.startswith("use_stamp") and prop.type=="BOOLEAN" and not prop.is_readonly:
            setattr(settings,key,False)
    if hasattr(settings,"stamp_note_text"):
        settings.stamp_note_text=""


def cycles(scene, *, samples=96, device="auto", seed=0, denoise=True):
    private_output(scene)
    r=scene.render
    r.engine="CYCLES"
    r.image_settings.file_format="PNG"
    r.image_settings.color_mode="RGB"
    r.image_settings.color_depth="8"
    r.resolution_percentage=100
    r.pixel_aspect_x=r.pixel_aspect_y=1
    r.use_border=False
    r.use_multiview=False
    r.film_transparent=False
    r.use_sequencer=False
    r.use_compositing=bool(scene.get("portable_neutral"))
    r.use_file_extension=True
    r.use_persistent_data=False
    c=scene.cycles
    c.samples=int(need(int(samples)>0 and int(samples),"Positive sample count required"))
    c.max_bounces=6
    c.diffuse_bounces=3
    c.glossy_bounces=3
    c.sample_clamp_indirect=6
    c.use_adaptive_sampling=False
    c.seed=int(seed)
    c.use_animated_seed=False
    c.use_denoising=bool(denoise)
    if denoise:
        try:
            c.denoiser="OPENIMAGEDENOISE"
        except (TypeError,RuntimeError):
            c.use_denoising=False
    return choose_device(scene,device)


def _neutral_nodes(scene, exposure):
    """Turn the neutral display equation into native Blender 4 compositor nodes.
    Independent algebraic implementation of the Khronos PBR Neutral specification.
    https://github.com/KhronosGroup/ToneMapping/tree/main/PBR_Neutral
    The render stays self-contained. ID masks and scene-linear measurements bypass this tree.
    """
    # Only create a fresh compositor. Never clear an artist's node tree.
    if bpy.app.version >= (5,0,0) or (scene.use_nodes and not scene.get("owned_neutral_tree")):
        return False
    scene.use_nodes=True
    tree=scene.node_tree
    tree.nodes.clear()
    def new(kind,label,col,row):
        ob=tree.nodes.new("CompositorNode"+kind)
        ob.location=(200*col,-205*row)
        ob.label=label
        return ob
    def op(method,a,b,x,y,label=""):
        n=new("Math",label or method.title(),x,y)
        n.operation=method
        for k,u in enumerate((a,b)):
            if isinstance(u,(float,int)):
                n.inputs[k].default_value=u
            else:
                tree.links.new(u,n.inputs[k])
        return n.outputs[0]
    original=new("RLayers","Radiance",0,1)
    split=new("SeparateColor","Linear RGB",2,1)
    split.mode="RGB"
    tree.links.new(original.outputs["Image"],split.inputs[0])
    rgb=[op("MULTIPLY",split.outputs[i],2.**exposure,3,i) for i in range(3)]
    # Bounded quadratic toe. The residual is zero above the toe.
    low=op("MINIMUM",op("MINIMUM",rgb[0],rgb[1],4,1),rgb[2],5,1)
    x=op("MINIMUM",low,.08,6,1)
    y=op("SUBTRACT",1.,op("MULTIPLY",x,6.25,7,1),8,1)
    offset=op("MULTIPLY",x,y,9,1,"Toe")
    channels=[op("SUBTRACT",v,offset,10,i) for i,v in enumerate(rgb)]
    peak=op("MAXIMUM",op("MAXIMUM",channels[0],channels[1],11,2),channels[2],12,2)
    excess=op("MAXIMUM",0.,op("SUBTRACT",peak,.76,13,2),14,2)
    # Loss = excess^2 / (excess + .24), exactly zero below the knee.
    loss=op("DIVIDE",op("MULTIPLY",excess,excess,15,1),op("ADD",excess,.24,15,2),16,1,"Shoulder")
    retain=op("DIVIDE",1.,op("ADD",1.,op("MULTIPLY",loss,.15,17,3),18,3),19,3)
    gain=op("SUBTRACT",1.,op("DIVIDE",loss,op("MAXIMUM",peak,1.e-12,17,.5),18,.5),19,.5)
    white=op("MULTIPLY",op("SUBTRACT",peak,loss,19,2),op("SUBTRACT",1.,retain,20,3),21,2)
    mult=op("MULTIPLY",retain,gain,21,.5)
    combine=new("CombineColor","Neutral RGB",24,1)
    combine.mode="RGB"
    for i,c in enumerate(channels):
        tree.links.new(op("ADD",op("MULTIPLY",c,mult,22,i),white,23,i),combine.inputs[i])
    tree.links.new(original.outputs["Alpha"],combine.inputs[3])
    tree.links.new(combine.outputs[0],new("Composite","Display-ready",25,1).inputs["Image"])
    scene["owned_neutral_tree"]=True
    scene["portable_neutral"]=True
    scene.render.use_compositing=True
    return True


def tone(scene, clay=False, profile="neutral"):
    if scene.get("portable_neutral"):
        scene.render.use_compositing=False
        scene["portable_neutral"]=False
    v=scene.view_settings
    v.use_curve_mapping=False
    v.gamma=1
    # Detect availability, as old builds and custom OCIO configs can differ.
    need(profile in ("warm","neutral"),"Unknown studio profile")
    options=[("AgX","AgX - Medium High Contrast",-.64 if clay else -.188),("Standard","None",-1.02)]
    if not clay and profile=="neutral":
        options=[("Khronos PBR Neutral","None",-.888),("AgX","AgX - Medium High Contrast",-.24),("Standard","None",-1.02)]
    for transform,look,ex in options:
        try:
            v.view_transform=transform
        except (TypeError,RuntimeError):
            continue
        try:
            v.look=look
        except (TypeError,RuntimeError):
            try:
                v.look="None"
            except (TypeError,RuntimeError):
                pass
        if not clay and profile=="neutral" and transform!="Khronos PBR Neutral" and bpy.app.version<(5,0,0):
            try:
                v.view_transform="Standard"
                v.look="None"
                v.exposure=0.
                if _neutral_nodes(scene,-.888):
                    return "Standard + neutral compositor"
            except (RuntimeError,TypeError,AttributeError,KeyError) as exc:
                print("Neutral nodes unavailable",str(exc))
            scene.render.use_compositing=False
            v.view_transform=transform
            try:
                v.look=look
            except (TypeError,RuntimeError):
                pass
        v.exposure=ex
        return transform
    raise RuntimeError("No supported output transform. Check the Blender color configuration.")


def ao_tint(ma, strength, radius):
    p=principled(ma)
    t=ma.node_tree
    ao=t.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples=5
    ao.inputs["Distance"].default_value=radius
    blend=t.nodes.new("ShaderNodeMixRGB")
    blend.blend_type="MULTIPLY"
    ao.location=(-860,525)
    blend.location=(-265,270)
    blend.inputs[0].default_value=strength
    base=p.inputs["Base Color"]
    if base.is_linked:
        t.links.new(base.links[0].from_socket,blend.inputs[1])
    else:
        blend.inputs[1].default_value=base.default_value
    t.links.new(ao.outputs["Color"],blend.inputs[2])
    t.links.new(blend.outputs[0],base)


def clay_override(asset, height, uniform=False):
    """Use only in an unsaved copy, or after saving the independent color master."""
    cache={}
    def chosen(key):
        if key not in cache:
            col,r,sp = CLAY[key]
            mat=pbr("Sculpt · "+key,"clay",col,rough=r,spec=sp,role=key)
            ao_tint(mat,.47 if key=="hair" else .73,.031*height)
            cache[key]=mat
        return cache[key]
    for o in asset.all_objects:
        if o.type not in RENDER_TYPES:
            continue
        if not o.material_slots:
            o.data.materials.append(chosen("body"))
        for slot in o.material_slots:
            key=slot.material.get("clay_role","body") if slot.material else "body"
            if uniform:
                key="body"
            # With an OBJECT slot the color materials would stay referenced by
            # the mesh. Retain existing link semantics, use only a fresh scene.
            slot.material=chosen(key)
    return cache


RENDER_TYPES={"CURVE","MESH","FONT","SURFACE"}
def link_object(collection,label,data):
    o=bpy.data.objects.new(label,data)
    collection.objects.link(o)
    return o


def make_collection(name,parent):
    group=bpy.data.collections.new(name)
    parent.children.link(group)
    return group


def area(collection, name, xyz, aim, watts, size, rgb):
    data=bpy.data.lights.new(name,"AREA")
    data.shape="RECTANGLE"
    data.energy=float(watts)
    data.color=rgb
    data.size,data.size_y=size
    ob=link_object(collection,name,data)
    ob.location=xyz
    ob.rotation_euler=(Vector(aim)-Vector(xyz)).to_track_quat("-Z","Y").to_euler()
    return ob


def light_rig(scene, collection, base, height, clay=False, detailed=False, profile="neutral",plan=None):
    """Three area sources. Optional calibrated cards for fiber and eye separation.
    Locations and widths are fractions of total height. Aim detail cards using
    the registered view targets from this particular asset.
    """
    if clay:profile="neutral"
    z=height
    anchor=Vector(base)
    def at(x):
        return anchor+Vector(x)*z
    def light(label, pos, target, power, wh, tint):
        return area(collection,label,at(pos),at(target),power*height*height,
            (wh[0]*z,wh[1]*z),(1.,1.,1.) if clay else tint)
    world=bpy.data.worlds.new("Studio · Sky")
    scene.world=world
    world_tree=nodes_on(world)
    bg=next((n for n in world_tree.nodes if n.type=="BACKGROUND"),None)
    if bg is None:
        bg=world_tree.nodes.new("ShaderNodeBackground")
        out=world_tree.nodes.new("ShaderNodeOutputWorld")
        world_tree.links.new(bg.outputs[0],out.inputs["Surface"])
    bg.inputs["Color"].default_value=(.82,.82,.82,1.) if clay else (.75,.816,.955,1)
    warm=profile=="warm"
    bg.inputs["Strength"].default_value=.13 if clay else (.154 if warm else .281)
    key=light("Key · Window",(.93,-.56,1.54) if clay else ((.89,-.62,1.52) if warm else (.77,-.75,1.51)),
          (0,0,.57 if clay else .59),((36 if warm else 34.3) if clay else (43.71 if warm else 35.7)),
          (.56,.56) if clay else ((.564,.57) if warm else (.639,.709)),
          (1,.922,.835) if clay or warm else (1,.967,.933))
    fill=light("Fill · Sky",(-.92,-.61,.93),(0,0,.51),
               ((5. if warm else 5.9) if clay else (4.68 if warm else 7.138)),(.72,.86),(.75,.835,1))
    rim=light("Rim · Edge",(-.57,.51,1.35),(-.03,0,.67),25 if clay else 26.14,(.34,.55),
           (1,.795,.694) if clay or warm else (.874,.929,1.))
    if detailed:
        light("Book · Soft",(.56,.44,1.02),(0,0,.55),11 if clay else 13.41,(.27,.79),
           (1,.701,.564) if clay or warm else (1,.921,.873))
        light("Bounce · Low",(.12,-.68,.49),(0,0,.64),1.05 if clay else 1.42,(.47,.45),(1,.774,.65))
        if not clay:
            def focus(view):
                target=(plan or {}).get(view,{}).get("target")
                return ((Vector(target)-anchor)/height if target is not None else Vector((0,0,.5)))
            if 'rear' in (plan or {}):
                crown=focus("rear")
                strip=light("Rear · Ribbon",crown+Vector((-.31,-.33,.5)),crown,2.08 if warm else 6.531,
                            (.48,.25) if warm else (.55,.161),(.844,.914,1.))
                if hasattr(strip.data,"diffuse_factor"):
                    strip.data.diffuse_factor=.365
                if hasattr(strip.data,"specular_factor"):
                    strip.data.specular_factor=1.625
            if 'eyes' in (plan or {}):
                eyes=focus("eyes")
                eye=light("Eyes · Catch",eyes+Vector((.30,-.72,.34)),eyes,.74,(.16,.14),(1,.943,.94))
                eye.visible_diffuse=False
                eye.visible_transmission=False
            if not warm and 'fabric' in (plan or {}):
                target=focus("fabric")
                fold=light("Fabric · Fold",target+Vector((.48,-.36,.51)),target,4.93,(.35,.06),(1,.914,.863))
                fold.visible_diffuse=False
                if hasattr(fold.data,"specular_factor"):
                    fold.data.specular_factor=1.17
    tone(scene,clay,profile)
    scene["studio_profile"]=profile
    return key,fill,rim


def backdrop(collection, base, height, clay=False, profile="neutral"):
    """Inward-facing 360 degree cove, transparent from outside. No external image."""
    warm=profile=="warm"
    ma=pbr("Cyclorama","clay","838383" if clay else ("e6ded1" if warm else "dedddd"),rough=.82,spec=.08)
    ao_tint(ma,.74 if clay else .8,(.143 if clay else .118)*height)
    tree=ma.node_tree
    new=tree.nodes.new
    link=tree.links.new
    bs=principled(ma)
    geo=new("ShaderNodeNewGeometry")
    mix=new("ShaderNodeMixShader")
    tr=new("ShaderNodeBsdfTransparent")
    link(geo.outputs["Backfacing"],mix.inputs[0])
    link(bs.outputs[0],mix.inputs[1])
    link(tr.outputs[0],mix.inputs[2])
    link(mix.outputs[0],by_type(tree,"ShaderNodeOutputMaterial").inputs["Surface"])
    center=new("ShaderNodeVectorMath")
    center.operation="SUBTRACT"
    center.inputs[1].default_value=base
    link(geo.outputs["Position"],center.inputs[0])
    sep=new("ShaderNodeSeparateXYZ")
    link(center.outputs[0],sep.inputs[0])
    mp=new("ShaderNodeMapRange")
    mp.inputs[2].default_value=1.42*height
    link(sep.outputs["Z"],mp.inputs[0])
    ramp=new("ShaderNodeValToRGB")
    colors=("16232a","6a8890") if clay else ("cdd0d2","f9fafa")
    if warm:
        colors=("101820","697e92") if clay else ("cac4bb","fcfaf8")
    for element,c in zip(ramp.color_ramp.elements,colors):
        element.color=(*linear(c),1.)
    link(mp.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],bs.inputs["Emission Color"])
    if clay:
        bs.inputs["Emission Strength"].default_value=.46
    else:
        radial=new("ShaderNodeVectorMath")
        radial.operation="LENGTH"
        link(center.outputs[0],radial.inputs[0])
        r=new("ShaderNodeMapRange")
        r.interpolation_type="SMOOTHERSTEP"
        for k,x in enumerate((.88*height,2.83*height,0.,1.244 if warm else 1.748),1):
            r.inputs[k].default_value=x
        link(radial.outputs["Value"],r.inputs[0])
        ray=new("ShaderNodeLightPath")
        v=new("ShaderNodeMath")
        v.operation="MULTIPLY_ADD"
        v.inputs[2].default_value=.014
        link(ray.outputs["Is Camera Ray"],v.inputs[0])
        link(r.outputs[0],v.inputs[1])
        link(v.outputs[0],bs.inputs["Emission Strength"])
    n=144
    rings=[(2.4,-.00006),(2.72,-.00006)]+[(2.72+.96*math.sin(i*math.pi/44),-.00006+.96*(1-math.cos(i*math.pi/44))) for i in range(1,23)]+[(3.68,8.3)]
    vertices=[(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),h) for r,h in rings for i in range(n)]
    faces=[tuple(range(n))]+[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n)
                                  for j in range(len(rings)-1) for i in range(n)]
    me=bpy.data.meshes.new("Studio · Cove")
    me.from_pydata([tuple(d*height for d in p) for p in vertices],[],faces)
    me.materials.append(ma)
    smooth_mesh(me)
    me.update()
    ob=link_object(collection,"Studio · Cove",me)
    ob.location=base
    ob.hide_set(True)
    return ob


def choose_asset(scene, query="AUTO"):
    cs=list(scene.collection.children_recursive)
    if query=="AUTO":
        hits=[c for c in cs if c.asset_data]
    else:
        hits=[c for c in cs if c.name==query] or [c for c in cs if c.name.startswith(query)]
    need(len(hits)==1, "Select one character collection with --asset. Found "+str([c.name for c in hits]))
    return hits[0]


def visible_geometry(asset):
    bpy.context.view_layer.update()
    active=bpy.context.view_layer.objects
    obs=sorted((o for o in asset.all_objects if o.type in RENDER_TYPES and not o.hide_render),key=lambda o:o.name)
    need(obs,"No renderable geometry in "+asset.name)
    missing=[o.name for o in obs if o.name not in active]
    need(not missing,"Excluded from view layer: "+str(missing[:5]))
    return obs


def evaluated(asset):
    """Iterate scene-space evaluated vertices. Drop temporary meshes even on error."""
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    for o in visible_geometry(asset):
        ev=o.evaluated_get(dg)
        mesh=ev.to_mesh()
        try:
            need(mesh and len(mesh.vertices) and len(mesh.polygons),"Empty surface "+o.name)
            v=np.empty((len(mesh.vertices),3),dtype=np.float32)
            mesh.vertices.foreach_get("co",v.ravel())
            m=np.array(ev.matrix_world)
            xyz=v@m[:3,:3].T+m[:3,3]
            need(np.isfinite(xyz).all(),"Non-finite geometry "+o.name)
            yield o,mesh,xyz
        finally:
            ev.to_mesh_clear()


def inventory(asset, capture=None):
    """Count only the model. Hash positions and connectivity, independent of materials."""
    lo=np.full(3,np.inf)
    hi=-lo
    h=hashlib.sha256()
    topology=hashlib.sha256()
    nv=nt=nc=0
    rows=[]
    for ob,me,xyz in evaluated(asset):
        mn,mx=xyz.min(0),xyz.max(0)
        lo=np.minimum(mn,lo)
        hi=np.maximum(mx,hi)
        faces=len(me.polygons)
        tris=len(me.loops)-2*faces
        need(tris>0,"No triangles "+ob.name)
        nv+=len(xyz)
        nt+=tris
        curves=len(ob.data.splines) if ob.type=="CURVE" else 0
        nc+=curves
        order=np.empty(len(me.loops),np.int32)
        me.loops.foreach_get("vertex_index",order)
        sizes=np.empty(faces,np.int32)
        me.polygons.foreach_get("loop_total",sizes)
        h.update(np.array([len(xyz),faces],dtype="<i8").tobytes())
        h.update(xyz.astype("<f4").tobytes())
        h.update(order.astype("<i4",copy=False).tobytes())
        h.update(sizes.astype("<i4",copy=False).tobytes())
        topology.update(np.array([len(xyz),faces,curves],dtype="<i8").tobytes())
        topology.update(order.astype("<i4",copy=False).tobytes())
        topology.update(sizes.astype("<i4",copy=False).tobytes())
        if capture is not None:
            capture[ob.name]=xyz.astype("<f4")
        rows.append(dict(object=ob.name,groups=[c.name for c in ob.users_collection],
            verts=len(xyz),triangles=tris,paths=curves,lo=mn.tolist(),hi=mx.tolist(),
            connection=hashlib.sha256(order.tobytes()+sizes.tobytes()).hexdigest()))
    need(hi[2]-lo[2]>1.e-5,"No usable height")
    return dict(objects=len(rows),vertices=nv,triangles=nt,curves=nc,
            lo=lo.tolist(),hi=hi.tolist(),height=float(hi[2]-lo[2]),geometry=h.hexdigest(),topology=topology.hexdigest(),parts=rows)


def verify_shape(first,second,reference,candidate,tolerance=1.e-6):
    """Exact connectivity, names and counts, and a relative bound on every paired vertex."""
    if not all(first[k]==second[k] for k in ("topology","objects","curves","vertices","triangles")):
        def parts(sample):
            return {p['object']:(p.get("connection"),p["verts"],p["triangles"],p["paths"])
                    for p in sample.get("parts",[])}
        a,b=parts(first),parts(second)
        changed=[k for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)]
        raise ValueError("Different faces, counts or object ordering. Changed parts: "+
                         str(changed[:16])+" (total "+str(len(changed))+")")
    need(reference.keys()==candidate.keys() and reference,"Different part names")
    maximum=0.
    for key,a in reference.items():
        b=candidate[key]
        need(a.shape==b.shape,"Changed mesh "+key)
        max_error=float(np.linalg.norm(a-b,axis=1).max())
        need(math.isfinite(max_error) and max_error<=first["height"]*tolerance,
             f"Geometry changed by {max_error:g} m at {key}")
        maximum=max(maximum,max_error)
    return maximum


def framing(info):
    """One rig for all revisions. Store and reuse this result, do not refit per shot."""
    low,high=map(np.array,(info["lo"],info["hi"]))
    h=info["height"]
    base=(low+high)*.5
    base[2]=low[2]
    diameter=np.linalg.norm((high-low)[:2])
    return {"base":base.tolist(),"height":h,"span":float(max(h,diameter/.8)*1.15)}


def plan_views(rig, details=None, angle=0.):
    """Azimuth from -Y toward +X. Span is VERTICAL in world units.
    A slight downward view preserves floor contact. Use stage_views for zero pitch.
    """
    h=rig["height"]
    cx,cy,cz=rig["base"]
    span=rig["span"]
    plan={}
    for label,az,el in (("front",0,2.3),("side",-90,1.85),("back",180,2.3),("rear34",145,7)):
        plan[label]=dict(az=az+angle,el=el,target=[cx,cy,cz+.5*h],span=span,aspect=[4,5])
    plan["hero"]=dict(az=angle+1.4,el=3.6,target=[cx,cy,cz+.5*h],span=span*1.045,aspect=[4,5],lens=166)
    for key,d in (details or {}).items():
        portable_id(key)
        need(key.casefold() not in {x.casefold() for x in plan} | {'facecrop'},"Duplicate or reserved view name")
        xy=d.get("aspect",[1,1])
        need(len(xy)==2 and min(xy)>0 and d["span"]>0 and len(d["target"])==3,"Invalid detail view")
        plan[key]=dict(az=d.get("az",0.)+angle,el=d.get("el",0.),target=list(d["target"]),
                span=d["span"],aspect=xy,lens=d.get("lens"))
    return plan


def camera(collection, key, spec):
    """Explicit sensor fit avoids portrait-width mistakes in Blender AUTO fit."""
    name="View · "+key
    data=bpy.data.cameras.new(name)
    w,h=spec["aspect"]
    span=float(spec["span"])
    lens=spec.get("lens")
    data.sensor_fit="HORIZONTAL"
    data.sensor_width=36.
    data.passepartout_alpha=1.
    if lens:
        data.type="PERSP"
        data.lens=float(lens)
        distance=span*(w/h)*data.lens/36.
    else:
        data.type="ORTHO"
        data.ortho_scale=span*(w/h)
        distance=max(span*5,spec.get("stand_off",0.))
    data.clip_start=max(1.e-6,span*.00065)
    data.clip_end=max(100.,100.*span,3.*distance)
    o=link_object(collection,name,data)
    a=math.radians(spec["az"])
    e=math.radians(spec["el"])
    direction=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    o.location=Vector(spec["target"])+direction*distance
    o.rotation_euler=(-direction).to_track_quat("-Z","Y").to_euler()
    o["view_id"]=key
    return o


def make_studio(scene,rig,plan,*,clay=False,detailed=False):
    stage=make_collection("Studio · Cycles",scene.collection)
    profile=rig.get("profile","neutral")
    light_rig(scene,stage,rig["base"],rig["height"],clay=clay,detailed=detailed,profile=profile,plan=plan)
    backdrop(stage,rig["base"],rig["height"],clay=clay,profile=profile)
    cams={key:camera(stage,key,spec) for key,spec in plan.items()}
    scene.camera=cams["hero"]
    bpy.context.view_layer.update()
    return stage,cams


def camera_margin(asset,cams,plan):
    """Return minimum left/right/bottom/top margin in fractions of image size.
    Positive values mean the evaluated model fits. Detail cameras crop intentionally.
    """
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    mats={}
    for key in ("front","side","back","rear34","hero",*(k for k,v in plan.items() if v.get("full_figure"))):
        c=cams[key].evaluated_get(dg)
        w,h=plan[key]["aspect"]
        mats[key]=np.array(c.calc_matrix_camera(dg,x=int(w*128),y=int(h*128),
            scale_x=1.,scale_y=1.)@c.matrix_world.normalized().inverted())
    result={k:np.ones(4) for k in mats}
    for ob,me,xyz in evaluated(asset):
        for key,m in mats.items():
            q=xyz@m[:,:3].T+m[:,3]
            need(np.min(q[:,3])>0,"Vertices behind lens in "+key)
            ndc=q[:,:3]/q[:,3,None]
            lo,hi=ndc.min(0),ndc.max(0)
            need(lo[2]>=-1.0001 and hi[2]<=1.0001,"Near or far clip: "+key)
            result[key]=np.minimum(result[key],(.5+.5*np.array((lo[0],-hi[0],lo[1],-hi[1]))))
    return {k:v.round(7).tolist() for k,v in result.items()}


def resolution(plan,key,long_edge):
    x,y=plan[key]["aspect"]
    m=int(long_edge)/max(x,y)
    return (max(4,round(x*m)),max(4,round(y*m)))


def draw(scene, camera_object, dst, shape, *, samples=None):
    dst=Path(dst)
    need(not dst.exists() and dst.suffix.lower()==".png", "Choose a new PNG output")
    dst.parent.mkdir(exist_ok=True,parents=True)
    scene.camera=camera_object
    private_output(scene)
    r=scene.render
    r.resolution_x,r.resolution_y=map(int,shape)
    if samples is not None:
        scene.cycles.samples=int(samples)
    r.filepath=str(dst.resolve())
    bpy.context.view_layer.update()
    ok=bpy.ops.render.render(write_still=True)
    need(ok=={"FINISHED"} and dst.is_file() and dst.stat().st_size>128,"Render failed: "+dst.name)
    with dst.open("rb") as stream:
        header=stream.read(24)
    need(header[:8]==b"\x89PNG\r\n\x1a\n" and
         tuple(int.from_bytes(header[i:i+4],"big") for i in (16,20))==tuple(shape),"PNG framing mismatch")
    return dict(file=dst.name,size=list(shape),sha256=digest(dst),samples=scene.cycles.samples)


def render_views(scene,cameras,plan,folder,prefix,views=None,*,size=768,samples=16):
    folder=Path(folder)
    names=list(views or ("front","side","back","rear34"))
    need(len(names)==len(set(names)) and set(names)<=set(cameras),"Unknown or repeated views")
    portable_id(prefix)
    outputs={}
    scene.render.use_persistent_data=True
    try:
        for key in names:
            dst=folder/(prefix+"-"+portable_id(key)+".png")
            outputs[key]=draw(scene,cameras[key],dst,resolution(plan,key,size),samples=samples)
    finally:
        scene.render.use_persistent_data=False
        scene.render.filepath="//"
    return outputs


def render_existing(argv=None):
    no_gui()
    parser=argparse.ArgumentParser(description="Four-view relighting study, without changing the input file")
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--asset",default="AUTO")
    parser.add_argument("--name",help="Output prefix. Default derives from scene filename")
    parser.add_argument("--look",choices=("color","clay","uniform"),default="clay")
    parser.add_argument("--detailed",action="store_true")
    parser.add_argument("--profile",choices=("neutral","warm"),default="neutral")
    parser.add_argument("--azimuth",type=float,default=0)
    parser.add_argument("--size",type=int,default=768)
    parser.add_argument("--samples",type=int,default=16)
    parser.add_argument("--device",default="auto")
    args=parser.parse_args(argv)
    path=args.input.resolve(strict=True)
    need(path.suffix.lower()==".blend","Expected a Blender file")
    need(args.size>=64 and args.samples>=1,"Positive samples and size >= 64 required")
    stem=portable_id(args.name or stem_for(path))
    noexec=bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    need(noexec=={"FINISHED"},"Open failed")
    scene=bpy.context.scene
    group=choose_asset(scene,args.asset)
    allowed=set(group.all_objects)
    for ob in scene.objects:
        if (ob not in allowed and ob.type not in {"ARMATURE","EMPTY"}) or ob.type=="LIGHT":
            ob.hide_render=True
    for layer in scene.view_layers:
        layer.material_override=None
    info=inventory(group)
    rig=framing(info)
    rig["profile"]=args.profile
    plan=plan_views(rig,angle=args.azimuth)
    backend=cycles(scene,device=args.device,samples=args.samples)
    if args.look!="color":
        clay_override(group,rig["height"],args.look=="uniform")
    _,cams=make_studio(scene,rig,plan,clay=args.look!="color",detailed=args.detailed)
    margins=camera_margin(group,cams,plan)
    need(min(min(v) for v in margins.values())>0, "Clipped frame. Increase framing span.")
    folder=new_dir(args.out)
    output=render_views(scene,cams,plan,folder,stem,size=args.size,samples=args.samples)
    write_json(folder/(stem+"-views.json"),dict(source=digest(path),backend=backend,
              render=output,rig=rig,plan=plan,margin=margins))
    print("VIEWS",stem,backend,list(output))




# Scene lifecycle. Used as a library by project builders and the isolated reference.
def fresh_scene(name):
    no_gui()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name=portable_id(name)
    scene.unit_settings.system="METRIC"
    scene.unit_settings.length_unit="CENTIMETERS"
    private_output(scene)
    return scene


def normalize(asset, root, height):
    """One scale factor for the complete prop hierarchy, soles on Z=0."""
    need(root.parent is None and root.type=="EMPTY" and height>0,"Expected unparented master empty")
    for ob in visible_geometry(asset):
        cur=ob
        while cur.parent is not None:
            cur=cur.parent
        need(cur==root,"Unparented part: "+ob.name)
    info=inventory(asset)
    k=float(height)/info["height"]
    root.scale=tuple(s*k for s in root.scale)
    root.location.z=(root.location.z-info["lo"][2])*k
    bpy.context.view_layer.update()
    return k


def annotate_asset(asset, root, info, label, notes=""):
    if not asset.asset_data:
        asset.asset_mark()
    asset.asset_data.description=label
    asset["height_m"]=info["height"]
    asset["evaluated_triangles"]=info["triangles"]
    asset["curve_paths"]=info["curves"]
    asset["mesh_count_incl_curves"]=info["objects"]
    root["scope"]=notes
    root["root_asset"]=asset.name
    note=bpy.data.texts.new("About · "+label)
    note.write(label+"\n\n"+notes+"\n\n"+asset.name+" · "+root.name+
        "\nAppend this collection to transfer only the character. The studio is separate.\n")


def save_studio(scene, asset, cams, plan, path, final_long_edge, final_samples):
    """Save a portable master without transient caches, absolute outputs or external links."""
    path=Path(path)
    need(not path.exists() and path.suffix.lower()==".blend","Choose a fresh .blend filename")
    need(not [block for block in bpy.data.user_map() if block.library],"Localize external library data before delivery")
    need(not [o.name for o in asset.all_objects if o.instance_type=="COLLECTION"],"Make character instances real before inventory")
    for im in bpy.data.images:
        if im.source=="FILE" and im.users>0:
            if not im.packed_file:
                im.pack()
            need(im.packed_file,"Missing packed image "+im.name)
            # Sanitize names on input if a new builder uses a private texture.
            im.filepath="//"+Path(im.filepath).name
    scene.camera=cams["hero"]
    scene.render.resolution_x,scene.render.resolution_y=resolution(plan,"hero",final_long_edge)
    scene.render.resolution_percentage=100
    scene.render.filepath="//"+path.stem+"-"
    private_output(scene)
    scene.render.use_persistent_data=False
    scene.cycles.samples=final_samples
    scene.cycles.device="CPU"
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.012
    scene.cycles.adaptive_min_samples=min(16,final_samples)
    for sc in bpy.data.screens:
        for area_obj in sc.areas:
            if area_obj.type!="VIEW_3D":
                continue
            sp=area_obj.spaces.active
            sp.overlay.show_overlays=False
            sp.camera=scene.camera
            sp.shading.type="SOLID"
            sp.shading.color_type="MATERIAL"
            sp.shading.show_cavity=True
            sp.shading.cavity_type="BOTH"
            rv=sp.region_3d
            rv.view_location=Vector(plan["hero"]["target"])
            rv.view_rotation=scene.camera.rotation_euler.to_quaternion()
            rv.view_distance=1.5*plan["hero"]["span"]
            rv.view_perspective="CAMERA"
            rv.view_camera_zoom=4
    bpy.context.view_layer.update()
    need(bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()),compress=True,copy=True,relative_remap=False)
        =={"FINISHED"} and path.is_file(),"Could not write "+path.name)


def readback(filepath, *, asset_name="AUTO"):
    """Open a saved scene in a fresh Blender process if possible. Never run auto scripts."""
    no_gui()
    file=Path(filepath).resolve(strict=True)
    need(bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)=={"FINISHED"},"Open failed")
    scene=bpy.context.scene
    asset=choose_asset(scene,asset_name)
    cameras={o["view_id"]:o for o in scene.objects if o.type=="CAMERA" and o.get("view_id")}
    need(all(v in cameras for v in ("hero","front","side","back","rear34")),"Missing cameras")
    need(not any(o.type in ("LIGHT","CAMERA") for o in asset.all_objects),"Camera or light inside character")
    need(not [im.name for im in bpy.data.images if im.source=="FILE" and im.users and not im.packed_file],"Missing portable textures")
    need(not any(obj.library for obj in bpy.data.user_map()),"External dependency")
    return scene,asset,cameras


def stage_character(build, ctx, look, *, locked=None, device="auto", samples=16, capture=None):
    """Builder creates geometry only. Lock the rig and camera specs from the first round."""
    need(look in ("color","clay","uniform"),"Unsupported look")
    scene=fresh_scene(ctx.name)
    result=build(ctx)
    need(isinstance(result,dict),"Builder must return a dict with asset and root")
    asset,root=result["asset"],result["root"]
    need(asset in list(scene.collection.children_recursive) and root in list(asset.all_objects),"Builder ownership error")
    info=inventory(asset,capture)
    height=info["height"]
    need(abs(height-ctx.height)<max(1e-5,ctx.height*.0001) and abs(info["lo"][2])<ctx.height*.0001,
         "Check height and ground. Finish with normalize(asset, root, ctx.height).")
    if locked:
        rig,plan=locked["rig"],locked["plan"]
    else:
        rig=result.get("rig") or framing(info)
        plan=plan_views(rig,result.get("details"),result.get("angle",0.))
        if getattr(ctx,"strong",False):
            # Extra diagnostic cameras never change the character or the principal projection.
            if getattr(ctx,"face_detail",False):
                import face_probe
                face_probe.strong_views(ctx,plan)
            if "front34" not in {key.casefold() for key in plan}:
                plan["front34"]=dict(plan["front"],az=plan["front"]["az"]+45.,full_figure=True)
    annotate_asset(asset,root,info,ctx.name,result.get("notes",""))
    if look!="color":
        clay_override(asset,height,uniform=look=="uniform")
    backend=cycles(scene,device=device,samples=samples)
    detailed=(locked or {}).get("detailed",result.get("detailed",True))
    _,cams=make_studio(scene,rig,plan,clay=look!="color",detailed=detailed)
    scene.name=ctx.name+" · "+look
    margins=camera_margin(asset,cams,plan)
    return scene,asset,cams,dict(look=look,rig=rig,plan=plan,margins=margins,backend=backend,inventory=info,detailed=detailed,
                transform=scene.view_settings.view_transform,exposure=scene.view_settings.exposure)


if __name__=="__main__":
    render_existing(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
