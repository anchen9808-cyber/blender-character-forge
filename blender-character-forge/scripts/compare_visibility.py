"""Compare one or two inspect_asset.py visibility runs in an offline HTML report.
Python 3.9+ standard library. Never compares different projections or clipped masks.
"""
from pathlib import Path
from urllib.parse import quote
import argparse
import base64
import hashlib
import json
import math
import os
import re
import struct
import sys

def need(value,message):
    if not value:raise ValueError(message)

def read(path,label,destination,embed):
    if path.is_dir():
        hits=[]
        for p in path.glob("*.json"):
            if p.name.endswith("-audit.json"):
                hits.append(p)
        if not hits:
            hits=[p for p in path.glob("*.json") if "visibility" in json.loads(p.read_text(encoding="utf-8-sig"))]
        need(len(hits)==1,"Expected a single visibility report, or pass its exact JSON file")
        file=hits[0]
    else:
        file=path
    doc=json.loads(file.read_text('utf-8-sig'))
    v=doc.get('visibility')
    need(v and v.get('views'),'No visibility results in '+str(file))
    need(v['projection']=='ORTHO' and len(v['center'])==3 and v['span']>0,'Expected an orthographic check')
    need(not v.get('clipped'),'Mask touches the frame in '+str(file)+'. Widen the shared --span and render again.')
    size=v['resolution']
    records=[]
    for name,row in v['views'].items():
        need(re.fullmatch('[a-zA-Z0-9_-]+',name) is not None,'Bad view ID')
        src=file.parent/row.get('filename',name+'.png')
        need(src.resolve().parent==file.parent.resolve(),'Unexpected mask path')
        data=src.read_bytes()
        need(data[:8]==b'\x89PNG\r\n\x1a\n' and data[-8:-4]==b'IEND' and
             struct.unpack('>II',data[16:24])==(size,size),'Invalid dimensions or incomplete mask '+str(src))
        if row.get('mask_sha256'):
            need(hashlib.sha256(data).hexdigest()==row['mask_sha256'],'Mask changed after checking '+str(src))
        count,total=row['watch_pixels'],row['region_pixels']
        need(0<=count<=total and total>0 and total<=size*size and not row.get('clipped_border_px'),
             'Invalid or clipped totals '+name)
        need(0<=row['largest_area_px']<=count,'Invalid connected area '+name)
        need(math.isclose(row['exposed_pct'],100*count/total,abs_tol=.00000501),'Invalid percentage '+name)
        if count:
            x,y,r,b=row['largest_box_xyxy']
            need(0<=x<=r<size and 0<=y<=b<size,'Invalid component box '+name)
        record=dict(id=name,az=row['azimuth'],el=row['elevation'],x=count,n=total,p=row['exposed_pct'],
                    box=row['largest_box_xyxy'],area=row['largest_area_px'])
        if embed:
            record['url']='data:image/png;base64,'+base64.b64encode(data).decode('ascii')
        else:
            try:rel=os.path.relpath(src.resolve(),destination.parent)
            except ValueError:raise ValueError('Choose the same volume as the masks or use --embed') from None
            record['url']=quote(Path(rel).as_posix(),safe='.-_/')
        records.append(record)
    setup=dict(v)
    for k in ['views','clipped','worst','no_fine']:setup.pop(k,None)
    setup['box']=setup.pop('watch_box_local',None)
    setup['frame']=doc['frame']
    return dict(label=label or file.parent.name,source=doc['source_sha256'],model=doc['file'],setup=setup,
                no_fine=v.get('no_fine',False),rows=records)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('a',type=Path,help='Directory of the first audit, or its JSON file')
    p.add_argument('b',nargs='?',type=Path,help='Optional second audit with the same frame, region and framing')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--embed',action='store_true',help='Put the PNGs inside the HTML file so it can be moved separately')
    p.add_argument('--title',default='遮挡检查')
    p.add_argument('--labels',nargs='+',help='Label for each of the one or two input runs')
    args=p.parse_args()
    dst=args.out.resolve()
    need(dst.suffix.lower()=='.html' and not dst.exists(),'Choose a new .html file')
    if args.labels is None:args.labels=[None]*(1+int(bool(args.b)))
    need(len(args.labels)==1+int(bool(args.b)),'Pass one label for each input')
    a=read(args.a,args.labels[0],dst,args.embed)
    tests=[a]
    if args.b:
        b=read(args.b,args.labels[1],dst,args.embed)
        mismatches=[k for k in set(a['setup'])|set(b['setup']) if a['setup'].get(k)!=b['setup'].get(k)]
        need(not mismatches,'Mismatched setup: '+', '.join(sorted(mismatches)))
        other={r['id']:r for r in b['rows']}
        need(set(other)=={r['id'] for r in a['rows']},'Mismatched views')
        b['rows']=[other[r['id']] for r in a['rows']]
        for x,y in zip(a['rows'],b['rows']):
            need((x['az'],x['el'])==(y['az'],y['el']),'Angle mismatch '+x['id'])
        tests.append(b)
    template=Path(__file__).resolve().parents[1]/'assets'/'visibility-template.html'
    content=template.read_text('utf-8')
    need(content.count('@@DATA@@')==1,'Check template')
    info=dict(title=args.title,embedded=args.embed,tests=tests)
    data=json.dumps(info,ensure_ascii=True,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    dst.parent.mkdir(parents=True,exist_ok=True)
    with dst.open('x',encoding='utf8') as f:f.write(content.replace('@@DATA@@',data))
    for t in tests:
        peak=max(t['rows'],key=lambda x:x['p'])
        print(t['label'],len(t['rows']),'views, peak',peak['id'],peak['p'],'%, zero',sum(r['x']==0 for r in t['rows']))
    print('Wrote',dst)

if __name__=='__main__':main()
