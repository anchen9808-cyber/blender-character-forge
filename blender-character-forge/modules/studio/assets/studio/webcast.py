import sys,math,time,json,os,struct,hashlib,subprocess
import numpy as np
from pathlib import Path
root=Path(os.environ['BF_WORK'])
from surfaces import fabric,featherFace
from shadecast import paint,classify,eyeprofile,step,bell,landmarks
from pathlib import Path
ld=Path(os.environ['BF_LOOK'])
from surfaces import pattern,tile,charts,colorize
t0=time.time()
def log(*a):print('%.2fs'%(time.time()-t0),*a,flush=True)
def digest(data):return hashlib.sha256(data).hexdigest()
def read(k):return json.loads((root/'meta'/f'{k}.json').read_text(encoding='utf8'))
def yUp(p):return np.ascontiguousarray(p[:,[0,2,1]]*np.array([1.,1.,-1.],'f'),'f')
class Model:
    def __init__(self):
        self.doc={'asset':{'version':'2.0','generator':'Character Forge / Forma studio'},'scene':0,'scenes':[{'nodes':[]}],
          'nodes':[],'meshes':[],'materials':[],'bufferViews':[],'accessors':[],'textures':[],'images':[],'extensionsUsed':['KHR_materials_specular']}
        self.buf=bytearray();self.tex={};self.lo=np.full(3,np.inf);self.hi=-self.lo;self.count=0
    def add(self,key,obj):
        d=self.doc[key];d.append(obj);return len(d)-1
    def blob(self,data,target=0):
        self.buf.extend(b'\0'*(-len(self.buf)%4));ix=self.add('bufferViews',dict(byteOffset=len(self.buf),byteLength=len(data),buffer=0))
        if target:self.doc['bufferViews'][ix]['target']=target
        self.buf.extend(data);return ix
    def acc(self,a,k,typ='f',target=34962,isPos=False,norm=False):
        a=np.ascontiguousarray(a,dtype=typ)
        coord={'f':5126,'u4':5125,'u2':5123,'u1':5121}[typ]
        n=int(a.size//{'VEC3':3,'VEC4':4,'VEC2':2,'SCALAR':1}[k])
        ac=dict(bufferView=self.blob(a.tobytes(),target),componentType=coord,type=k,count=n)
        if isPos:
            lo,hi=a.min(0),a.max(0)
            self.lo=np.minimum(self.lo,lo);self.hi=np.maximum(self.hi,hi)
            ac.update(min=lo.tolist(),max=hi.tolist())
        if norm:ac['normalized']=True
        return self.add('accessors',ac)
    def texID(self,data):
        key=digest(data)
        if key in self.tex:return self.tex[key]
        im=self.add('images',dict(mimeType='image/png',bufferView=self.blob(data)))
        ix=self.add('textures',dict(source=im));self.tex[key]=ix
        return ix
    def mesh(self,name):
        mesh=self.add('meshes',dict(name=name,primitives=[]))
        ob=self.add('nodes',dict(name=name,mesh=mesh))
        self.doc['scenes'][0]['nodes'].append(ob)
        self.prims=self.doc['meshes'][mesh]['primitives']
    def insert(self,data,tr,m,num,illum):
        nm=m['name'];kind=fabric(m,len(tr))
        featherFace(data,m)
        raw=np.column_stack([data,illum]).astype('f')
        v,t,uv=charts(raw,tr,kind)
        p,n=yUp(v[:,:3]),yUp(v[:,3:6])
        # Cycles already evaluated ambient contact and the direct field on the compact mesh.
        v[:,14:17]=np.clip(.79*(1.-v[:,18])+.21*(1.-v[:,17]/1.8),0.,.96)[:,None]
        _,ao=colorize(v,m,num)
        flat=v.copy();flat[:,14:17]=0.;flat[:,2]=np.maximum(.08,flat[:,2])
        pigment,_=colorize(flat,m,num)
        group=classify(nm)
        if group in ('hair','skin','iris','liner','ear','lip','spots','brow','eyes'):pigment=v[:,9:12]
        if kind=='pattern':vals=pigment
        else:vals=paint(pigment,nm,profile,v[:,6:9],m['metal'])
        # Store a restrained, portable approximation of the key / fill balance in RGB.
        # The live shader removes this term before evaluating the studio response.
        enc=np.clip(np.sqrt(np.maximum(v[:,17],0.))/1.59375,0.,1.)
        access=np.clip(v[:,18],0.,1.)
        if '颈部' in nm and len(v)<3200:
            # Eliminate the angular bands caused by an undersampled neck in the portable copy.
            co=v[:,:3];scale=np.array([.015,.015,.019],'f')
            d=(co[:,None,:]-co[None,:,:])/scale
            w=np.exp(-np.sum(d*d,2))
            w/=np.maximum(w.sum(1,keepdims=True),.0001)
            enc=.039*enc+.961*(w@enc);access=.052*access+.948*(w@access)
            vals=vals*np.array([1.083,1.045,1.012],'f')
        if group=='spots':
            vals*=np.array([.802,.788,.814])
        if group=='eyes':
            ix,iz,ir,upper,lower,u=eyeprofile(num,v[:,6:9])
            f=step((upper-v[:,8])/np.maximum(.01,upper-lower))
            shell=(1.-np.clip(abs(u),0,1)**3)
            wall=.702+.183*shell+.072*f-.042*step((f-.79)/.21)
            enc=enc*.14+wall*.86
            access=access*.179+(.668+.228*shell+.087*f)*.821
        if group=='iris':
            ix,iz,ir,upper,lower,u=eyeprofile(num,v[:,6:9])
            f=step((upper-v[:,8])/np.maximum(.01,upper-lower))
            enc=enc*.44+(.638+.248*f)*.56
            access=access*.47+.53*(.81+.15*f)
        if group in ('felt','knit'):
            enc=enc*.973
        enc=np.rint(enc*255.)/255.;access=np.rint(access*255.)/255.
        baseLift=.664+.206*np.minimum(enc*1.59375,1.1)+.130*access
        vals=vals*baseLift[:,None]
        rough=max(.215,m['rough']);metal=m['metal']
        if '单丝' in nm:rough=.628
        elif m['prop'].get('clay_role')=='hair':rough=.559
        if '瞳孔' in nm:rough=.445
        if group=='skin':rough=.516
        if group=='eyes':rough=.39
        if group=='hair':rough=.524 if '单丝' in nm else .547
        if group=='leather':rough=max(rough,.476)
        spec=min(1.,max(.07,m['spec']*1.54))
        if any(k in nm for k in ('瞳孔','睫毛','唇线','眼白','虹膜','雀斑','单丝','发束')):spec*=.626
        if group=='skin':spec=.42
        if group=='eyes':spec=.28
        if group=='hair':spec=.30
        pbr={'metallicFactor':round(metal,4),'roughnessFactor':round(rough,4)}
        mt={'name':nm,'pbrMetallicRoughness':pbr,'doubleSided':True,'extensions':{'KHR_materials_specular':{'specularFactor':round(spec,4)}}}
        if m['strength']>0 and m['emission']:
            mt['emissiveFactor']=[min(1.,k*m['strength']) for k in m['emission'][:3]]
        if kind=='pattern':
            pbr['baseColorTexture']={'index':self.texID(pattern(m))}
        elif kind:
            baseMap,normalMap,fac=tile(kind)
            pbr['baseColorTexture']={'index':self.texID(baseMap)}
            scale={'fine':.096,'felt':.552,'knit':.214,'twill':.172,'grain':.211}[kind]
            mt['normalTexture']={'index':self.texID(normalMap),'scale':scale}
            vals*=fac
        # Encode light values relative to the strongest value for each channel.
        peak=np.clip(vals.max(0),.003,1.)
        pbr['baseColorFactor']=[round(float(x),6) for x in peak]+[1.]
        colors=np.clip(vals/peak,0.,1.)
        info=self.add('materials',mt)
        attr={'POSITION':self.acc(p,'VEC3',isPos=True),'NORMAL':self.acc(n,'VEC3')}
        # COLOR_0 stays fully opaque in any GLTF viewer. The extra channel is used only for Forma's clay look.
        attr['COLOR_0']=self.acc(np.column_stack([np.rint(colors*255),np.full(len(colors),255)]),'VEC4','u1',norm=True)
        # On untextured locks we can piggyback a direction on the three unused
        # texture components. TEXCOORD_1.x is always reserved for clay lighting.
        aoq=np.round(ao*127)/127.
        extra=np.zeros(len(v),'f')
        if uv is not None:
            primary=uv
        else:
            primary=np.column_stack([np.zeros(len(v),'f'),np.ones(len(v),'f')])
            if group=='hair' and '发束' in nm:
                d=np.load(ld/'flow'/f'{num}-{tag}.npy')
                assert len(d)==len(v)
                x,y,z=(.5+.5*d).T
                primary[:,0]=x
                primary[np.argmin(x),0]=0.
                primary[:,1]=y
                primary[np.argmax(y),1]=1.
                extra=z;extra[np.argmin(z)]=0.
            elif group=='skin':
                x,y,z=v[:,6:9].T;nx,nz,wx,wz,_=landmarks[str(num)]['nose']
                spot=bell(x-nx,z-nz,5.63*wx,4.74*wz)
                extra=(.898*spot+.102*bell(x-nx,z-nz,9.65,7.58))*step((-y-21.)/14.)
        attr['TEXCOORD_0']=self.acc(primary,'VEC2')
        attr['TEXCOORD_1']=self.acc(np.rint(np.clip(np.column_stack([aoq,extra]),0.,1.)*65535),'VEC2','u2',norm=True)


        attr['TEXCOORD_2']=self.acc(np.rint(np.clip(np.column_stack([enc,access]),0.,1.)*65535),'VEC2','u2',norm=True)
        self.prims.append(dict(attributes=attr,indices=self.acc(t,'SCALAR','u4' if len(v)>65535 else 'u2',34963),material=info))
        self.count+=len(t)
    def write(self,path):
        d=self.doc
        for key in ['images','textures']:
            if len(d[key])==0:del d[key]
        self.buf.extend(b'\0'*(-len(self.buf)%4))
        d['buffers']=[dict(byteLength=len(self.buf))]
        j=json.dumps(d,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
        j+=b' '*(-len(j)%4)
        with path.open('wb') as file:
            file.write(struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(self.buf),len(j),b'JSON'))
            file.write(j);file.write(struct.pack('<I4s',len(self.buf),b'BIN\0'));file.write(self.buf)
def build(idx):
    dst=root/'glb'/release;dst.mkdir(parents=True,exist_ok=True)
    name=roster[idx-1]['name']
    readpack=lambda i:np.load(root/'blocks'/tag/f'{i}.npz')
    src=readpack(idx)
    glb=Model()
    for i in (idx,):
        mats=read(i)['materials']
        lamps=np.load(ld/'bounce'/('smooth'+light)/f'{i}.npz')
        pack=src
        glb.mesh(roster[i-1]['name'])
        for k,m in enumerate(pack['names']):
            v=pack['v'+str(k)];t=pack['t'+str(k)]
            assert np.isfinite(v).all() and t.min()>=0 and t.max()<len(v),(m,'bad buffers')
            assert lamps['names'][k]==m and len(lamps['l'+str(k)])==len(v)
            glb.insert(v,t,mats[m],i,lamps['l'+str(k)])
    target=dst/f'{idx}.glb'
    glb.write(target)
    with target.open('rb') as f:
        f.seek(12);n=struct.unpack('<I',f.read(4))[0];f.read(4);doc=json.loads(f.read(n))
    h=hashlib.sha256()
    with target.open('rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):h.update(block)
    fac=sum(doc['accessors'][p['indices']]['count']//3 for g in doc['meshes'] for p in g['primitives'])
    stats=dict(name=name,bytes=target.stat().st_size,sha=h.hexdigest(),lo=glb.lo.tolist(),hi=glb.hi.tolist(),tri=fac,materials=len(doc['materials']),tex=len(doc.get('images',[])))
    log(idx,name,glb.count,'=>',fac,'tri',stats['materials'],'materials',stats['tex'],'textures',round(stats['bytes']/1e6,3),'MB')
    (dst/f'{idx}.json').write_text(json.dumps(stats,ensure_ascii=False,indent=1),encoding='utf8')
light=os.environ.get('F_LIGHT','a')
tag=os.environ.get('F_TAG','base');release=os.environ.get('F_REL','P1')
roster=json.loads((root/'sources.json').read_text(encoding='utf8'))
import shadecast as art
profile=roster[0]['profile']
landmarks['1']=landmarks[str(profile)]=roster[0]['marks']
art.strands[profile]=roster[0]['dyes']
if __name__=='__main__':
    for num in map(int,sys.argv[1:]):build(num)
