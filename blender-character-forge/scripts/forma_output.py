"""Adapt the viewer script of a generated, single-file Forma presentation.
Leave the optional external package, source scenes and embedded GLB bytes alone.
"""
import json
from pathlib import Path
import subprocess
import project_io as io
from studio_utils import need

def collect(app,files,modes,dest):
    cmd=[str(app),'-b','--factory-startup','--disable-autoexec','--python-exit-code','1',
         '-P',str(io.HERE/'forma_swatches.py'),'--',str(dest),','.join(modes),*map(str,files)]
    need(subprocess.run(cmd).returncode==0 and dest.is_file(),'Could not read the display swatches')
    return io.read(dest)

def apply_view(source,dest,table):
    # Read just the trailing viewer code. With many characters the preceding GLB block can be large.
    length=source.stat().st_size
    with source.open('rb') as rf:
        start=max(0,length-512*1024)
        rf.seek(start)
        block=rf.read()
        pos=block.rfind(b'<script>')
        need(pos>=0,'Unrecognized Forma viewer. Use --forma-original to export the native layout unchanged.')
        code=block[pos:].decode('utf8')
        payload=json.dumps(table,ensure_ascii=False,separators=(',',':'),allow_nan=False)
        safe=payload.replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
        glue=(io.SKILL/'assets'/'forma-looks.js').read_text(encoding='utf8').replace('__FORGE_PALETTE__',safe)
        def adjust(old,new):
            nonlocal code
            need(code.count(old)==1,'Different Forma viewer version. Use --forma-original for an unmodified live viewer.')
            code=code.replace(old,new)
        adjust('function materialPair(m){',glue+'\nfunction materialPair(m){')
        adjust('cache.set(mat,materialPair(mat))','cache.set(mat,forgePair(mat,c))')
        adjust("mode==='clay'?1.03:.99","mode==='clay' ? .705 : .91")
        adjust(" mode=value;state.mode=value;"," if(!forgeModes.includes(value))value=forgeModes.at(-1);\n mode=value;state.mode=value;")
        adjust(' const cx=(left+right)/2,cy=(top+bottom)/2;',
               ''' let cx=(left+right)/2,cy=(top+bottom)/2;
 if(!comparing&&list.length===2&&!active){
    scaled=Math.max(scaled,height/(H*.55));cx=W/2;
    const radius=height/scaled*.5;
    cy=Math.max(top+radius,Math.min(H*.5,bottom-radius));
 }''')
        rf.seek(0)
        left=start+pos
        with dest.open('xb') as wf:
            while left:
                block=rf.read(min(left,2**20))
                need(block,'Truncated live viewer')
                wf.write(block)
                left-=len(block)
            wf.write(code.encode('utf8'))
