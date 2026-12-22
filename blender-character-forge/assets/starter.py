"""Optional R0 blockout from measured envelopes. There is no built-in subject.
In the project copy, replace build(ctx) with the detailed design before approval.
All positions are pre-normalization, in units of intended total height.
"""
from geometry import Sculpt,Profile
from shape_transfer import pair_sections
from studio_utils import need


def build(ctx):
    s=Sculpt(ctx)
    d=ctx.design
    need(d.get("volumes") and d.get("cameras"),
         "Measure envelopes and camera targets in design or implement build(ctx) in the project")
    pivots={"ROOT":s.root}
    for k,rule in d.get("pivots",{}).items():
        need(k not in pivots,"Repeated pivot")
        pivots[k]=s.pivot(k,rule["xyz"],rule.get("angles",[0,0,0]),parent=pivots[rule.get("parent","ROOT")])
    mats={}
    for v in d["volumes"]:
        label=v["name"]
        parent=pivots[v.get("parent","ROOT")]
        s.layer(v.get("layer","Envelope"),parent)
        key=v["color"]
        need(key in ctx.palette,"Unmeasured color "+key)
        spec=v.get("material","vinyl")
        if (key,spec) not in mats:
            mats[key,spec]=s.material(key,spec)
        m=mats[key,spec]
        if "ellipsoid" in v:
            pos,radii=v["ellipsoid"]
            s.ellipsoid(label,pos,radii,m,angles=v.get("angles",(0,0,0)))
        elif "guide" in v:
            s.sweep(label,v["guide"],m,guide=v["axis"],n=32)
        else:
            if "pairs" in v:
                need(parent==s.root,"Paired sections use whole-character coordinates")
                p=d["profile"]
                rows=pair_sections(ctx,p["view"],p["axis_x"],p["top"],p["bottom"],v["pairs"],
                                   facing_right=p["facing_right"])
            else:
                rows=v["rows"]
            Profile(rows,exponent=v.get("exponent",1.)).mesh(s,label,m,around=64,levels=48)
    result=s.finalize(d["cameras"],notes="Measured blockout. Refine silhouettes, joints and material boundaries.",
                      span=d.get("span"))
    if "lighting" in d:
        need("rig" in result,"Choose span together with lighting")
        result["rig"]["profile"]=d["lighting"]
    return result
