"""Offline behavioral checks used by 'check'. All figures are synthetic, in image coordinates."""
from copy import deepcopy
from math import dist
from studio_utils import need
from face_targets import inspect_marks, curves, project, local, unmeasured
from face_review import check, unanswered, template
from atelier import plan, embellishments, motifs, MOTIFS, align_lower

def rejected(fn):
    try:fn()
    except (ValueError,RuntimeError):return
    raise AssertionError('An invalid face or unsupported approval was accepted')

def exercise():
    need(not any(embellishments('pony','varsity',None).values()),'Imported accessories from another character')
    for mark,owner in MOTIFS.items():
        need(not any(motifs(owner,()).values()),'Unrequested motif')
        need(motifs(owner,(),[mark])[mark.replace('-','_')],'Missing selected motif')
        rejected(lambda:motifs('knit',(),[mark]))
    for integrated in ('field','denim'):
        rejected(lambda:align_lower(integrated,'varsity'))
        rejected(lambda:align_lower('rain',integrated))
    rejected(lambda:embellishments('pony','varsity',None,earmuffs=True,no_headset=True))
    need(embellishments('pony','varsity',None,bolt=True)['varsity_bolt'],'Patch opt-in failed')
    for fabric in ('knit','field'):
        need(not any(embellishments('curls',fabric,None).values()),'Mixed parts introduced a named accessory')
        chosen=embellishments('curls',fabric,None,bag=True,goggles=True)
        need(chosen['bag'] and chosen['goggles'],'Explicit accessory was dropped')
    p=dict(chin=[191,173],eye_l=[165,132],eye_r=[216,132],iris_l=[169,131],iris_r=[221,130],
           nose=[191,145],mouth=[191,156],left_outer=[149,130],left_inner=[181,130],
           right_inner=[200,130],right_outer=[232,129],brow_l=[157,114],brow_r=[220,113],
           corner_l=[179,154],corner_r=[203,152],upper_l_25=[157,128],upper_l_50=[165,127],
           upper_l_75=[173,128],lower_l_25=[157,136],lower_l_50=[165,138],lower_l_75=[173,136])
    def design(points,**opt):
        m=dict(axis_x=191,top=0,bottom=510,points=points,**opt)
        return plan(dict(measure=m),'bob','track','smirk',False,False,True,42)['face']
    d=design(p)
    need(d==design(deepcopy(p)),'Nondeterministic fit')
    for field in ('left_outer','left_inner','right_outer','right_inner','brow_l','brow_r','corner_l','corner_r',
                  'upper_l_25','upper_l_50','lower_l_75','iris_r'):
        q=deepcopy(p)
        q[field][1]+=1.8
        changed=design(q)
        group='eyebrow' if field.startswith('brow') else 'lip' if field.startswith('corner') else 'gaze'
        if field.startswith(('upper_','lower_')):
            need(d['eye_knots']!=changed['eye_knots'] or d['gaze']!=changed['gaze'],'Lid control ignored')
        else:
            need(d[group]!=changed[group],'Unresponsive landmark '+field)
        if field.startswith(('upper_','lower_','left_')):
            need(d['gaze']['1']==changed['gaze']['1'],'One eye changed the other eye')
    for sample in (d,design({**p,'brow_l_10':[148,118],'brow_l_80':[177,121]})):
        for k,g in sample['gaze'].items():
            arc=curves.Eyelids(g,int(k),sample.get('eye_knots',{}).get(k,{}))
            for i in range(1,160):
                a,b=arc.at(i/80.-1)
                need(a>b,'Crossed eyelid')
    bare={key:p[key] for key in ('eye_l','eye_r','nose','mouth','chin','iris_l','iris_r')}
    need(design(p,face_mode='manual')==design(bare),'Manual fitting must preserve the base design')
    # A uniform change of frame size and image origin must not change the recovered local point.
    matrix=[[1.,-.12,.31,110.],[.19,.04,-.86,256.]]
    depth=lambda x,z:-54.+.004*x*x
    uv=project(matrix,15.,depth(15.,40.),40.)
    need(dist(local(matrix,uv,depth),(15.,40.))<.001,'Inaccurate inverse projection')
    for factor,shift in ((.41,(-6.,93.)),(3.13,(230.,-31.))):
        moved=[[v*factor+(shift[i] if j==3 else 0.) for j,v in enumerate(row)] for i,row in enumerate(matrix)]
        pixel=[coord*factor+d for coord,d in zip(uv,shift)]
        need(dist(local(moved,pixel,depth),(15.,40.))<.001,'Changed fit after image rescaling')
    marks={**p,'jaw_l_10':[147,162],'jaw_l_20':[150,165]}
    partial={k:True for k in marks if k!='jaw_l_10'}
    gaps=unmeasured(marks,partial)
    need('jaw_l_10' in gaps and 'jaw_l_20' not in gaps and 'jaw_l' not in gaps,'Missing partial jaw coverage')
    rejected(lambda:inspect_marks({'points':{**p,'right_inner':[240,125]}}))
    rejected(lambda:inspect_marks({'points':{**p,'lower_l_50':[165,112]}}))
    rejected(lambda:curves.Eyelids(d['gaze']['1'],1,{'upper':[[0,-25]]}))
    # A clothing edit cannot count as a fix to an unresolved eye region.
    r=dict(face=dict(rows={'corner_l':dict(region='mouth')},unmeasured=['brow_r'],
                     flags=['corner_l'],fingerprints={'eye_l':'same'}))
    f=template()
    for key in ('eye_l','eye_r','brows','mouth','jaw'):f[key]=key+' detailed inspection'
    revision=dict(face={**f,'correct':['eye_l']},fix_kind='geometry',decision='revise')
    check(revision,r)
    r['face']['unchanged']=unanswered(r['face'],[(None,r,revision)])
    need(r['face']['unchanged']==['eye_l'],'Lost a requested local correction')
    before=deepcopy(r)
    before['face']['detail_hashes']={'eye_l':'first'}
    after={**r['face'],'detail_hashes':{'eye_l':'changed'}}
    need(unanswered(after,[(None,r,revision)])==['eye_l'],'A new check cannot count as a sculpt edit')
    need(not unanswered(after,[(None,before,revision)]),'A local eyelash edit was not recognized')
    accept=dict(face=f,decision='accept',fix_kind='none')
    rejected(lambda:check(accept,r))
    f['exceptions']={'mouth':'reference seam is hidden','visibility':'far eyebrow occluded by fringe'}
    rejected(lambda:check(accept,r))
    r['face']['fingerprints']={'eye_l':'new-shape'}
    r['face']['unchanged']=unanswered(r['face'],[(None,{'face':{'fingerprints':{'eye_l':'same'}}},revision)])
    check(accept,r)
    r['face']['occluded']={'corner_l':dict(surface='Scarf',hits=4)}
    r['face']['flags']=[]
    del f['exceptions']['mouth']
    rejected(lambda:check(accept,r))
    f['exceptions']['mouth']='Scarf covers the left smile corner in the original too'
    check(accept,r)
    print('FACE controls, asymmetric lids, camera inversion, manual fallback and review checks passed')
