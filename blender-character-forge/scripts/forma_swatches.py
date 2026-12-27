"""Copy only material values needed by a live viewer. Never save changes to the project."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio_utils as st
import project_io as io

def sample(path):
    _,asset,_=st.readback(path)
    out={}
    for obj in st.visible_geometry(asset):
        for slot in obj.material_slots:
            m=slot.material
            if not m or m.name in out:continue
            role=m.get('clay_role','body')
            item={'role':role,'base':[round(float(x),6) for x in m.diffuse_color[:3]]}
            if m.get('Worn edges'):
                item['wear']=[1.4]*3
                for node in m.node_tree.nodes:
                    if node.type=='MIX_RGB' and node.label=='织物泛白':
                        item['wear']=[round(min(3.,max(.25,float(x))),5) for x in node.inputs[2].default_value[:3]]
            out[m.name]=item
    return out

def main(args):
    st.no_gui()
    dest,looks,*files=args
    tones={role:[round(st.linear(hex_)[0],6),rough] for role,(hex_,rough,spec) in st.CLAY.items()}
    io.write(Path(dest),dict(tones=tones,allowed=looks.split(','),palettes=[sample(Path(f)) for f in files]))

if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:])
