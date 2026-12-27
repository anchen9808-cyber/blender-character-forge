"""Optional workstation-to-workstation geometry reference, separate from exact review locks.
Only the starting CORNER of a polygon may rotate. Winding, vertex IDs and face order must agree.
No scene paths, linked images, pickle or deserialization of code are used here.
"""
from pathlib import Path
import hashlib
import os
import sys
import zlib
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio_utils as st
import project_io as io

def polygons(order,lengths):
    """Canonicalize each oriented polygon to start at its minimum vertex index."""
    sizes=np.asarray(lengths,dtype='<i4')
    indices=np.ascontiguousarray(order,dtype='<i4')
    st.need(len(sizes)>0 and sizes.min()>=3 and sizes.sum()==len(indices),'Invalid face sizes')
    starts=np.cumsum(sizes,dtype=np.int64)-sizes
    digest=hashlib.sha256(sizes.tobytes())
    for size in np.unique(sizes):
        step=int(size)
        first=starts[sizes==step]
        jump=max(1,200000//step)
        cols=np.arange(step,dtype=np.int64)
        for offset in range(0,len(first),jump):
            grid=indices[first[offset:offset+jump,None]+cols]
            begin=grid.argmin(1)
            packed=np.take_along_axis(grid,(begin[:,None]+cols)%step,axis=1)
            digest.update(packed.astype('<i4',copy=False).tobytes())
    return digest.hexdigest()

def describe(o,mesh):
    ids=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get('vertex_index',ids)
    lengths=np.empty(len(mesh.polygons),np.int32)
    mesh.polygons.foreach_get('loop_total',lengths)
    count=len(o.data.splines) if o.type=='CURVE' else 0
    return dict(vertices=len(mesh.vertices),curves=count,faces=len(lengths),oriented=polygons(ids,lengths))

def encode(xyz):
    # Group identical byte positions of float32 components to compress smooth surfaces.
    a=np.ascontiguousarray(xyz,dtype='<f4').view('u1').reshape(-1,4)
    return zlib.compress(a.T.tobytes(),level=2)

def decode(raw,count):
    n=count*12
    de=zlib.decompressobj()
    out=de.decompress(raw,n+1)
    st.need(de.eof and not de.unused_data and len(out)==n,'Invalid coordinate stream')
    xyz=np.frombuffer(out,dtype='u1').reshape(4,-1).T.copy().view('<f4').reshape(-1,3)
    st.need(np.isfinite(xyz).all(),'Invalid reference coordinates')
    return xyz

def capture(source,folder,expected):
    st.no_gui()
    _,asset,_=st.readback(source)
    inv=st.inventory(asset)
    st.need(inv['geometry']==expected,'Export with the Blender version that opened the accepted master, or use --code-only')
    parts={}
    with (folder/'surface.bin').open('xb') as f:
        for o,me,xyz in st.evaluated(asset):
            raw=encode(xyz)
            parts[o.name]=dict(describe(o,me),offset=f.tell(),size=len(raw))
            f.write(raw)
    io.write(folder/'surface.json',dict(schema=1,height=inv['height'],original=expected,parts=parts))
    print('SURFACE',len(parts),'parts',inv['vertices'],'vertices')

def compare(asset,folder,expected):
    src=io.read(folder/'surface.json')
    st.need(src['schema']==1 and src['original']==expected['geometry']
            and src['height']==expected['height'],'Wrong reference surface')
    parts=src['parts']
    touched=set()
    peak=0.
    worst=None
    errors=[]
    count=0
    limit=src['height']*1.e-6
    with (folder/'surface.bin').open('rb') as f:
        for o,me,xyz in st.evaluated(asset):
            name=o.name
            ref=parts.get(name)
            touched.add(name)
            if ref is None or any(ref[k]!=v for k,v in describe(o,me).items()):
                errors.append(name)
                continue
            st.need(0<ref['size']<len(xyz)*14+1024 and ref['offset']>=0,'Bad coordinate block')
            f.seek(ref['offset'])
            origin=decode(f.read(ref['size']),len(xyz))
            count+=len(xyz)
            delta=float(np.linalg.norm(np.asarray(xyz,dtype='<f4')-origin,axis=1).max())
            if delta>peak:peak=delta;worst=name
    errors.extend(sorted(set(parts)-touched))
    return dict(compatible=not errors and count==expected['vertices'] and peak<=limit,
                checked_vertices=count,max_vertex_error_m=peak,tolerance_m=limit,
                worst_part=worst,different_parts=errors)

if __name__=='__main__':
    src,out,expected=sys.argv[sys.argv.index('--')+1:]
    capture(Path(src),Path(out),expected)
