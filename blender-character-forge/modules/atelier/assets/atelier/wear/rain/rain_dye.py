from complexion import *
from textile import pattern, twill, scuff
def dress(p,o,i,n,m):
    oil=('06   雨衣  ·  珊瑚红防水面','b62b30','vinyl',dict(rough=.438,coat=.127,spec=.257,sss=.012))
    border=('06   雨衣  ·  包边','aa2229','vinyl',dict(rough=.453,coat=.132))
    thread=('06   雨衣  ·  细线','e79076','cord')
    inside=('06   雨衣  ·  里侧','7a151e','cotton')
    nickel=('07   按扣  ·  铜边','cf9761','brass')
    cream=('07   按扣  ·  奶油色','ffe5be','enamel',dict(rough=.347))
    if i==8:return ('05   发圈  ·  正红','cd1f29','gum',dict(rough=.389,coat=.137))
    if i in (11,12,13,14,15):
        if n.startswith('Popper'):return cream if 'face' in n else nickel
        if n.startswith('Wrist'):return ('01   手腕','f2ae8d','skin',dict(rough=.67,sss=.149))
        if n.startswith('Crew'):
            if m=='trim':return ('08   领口  ·  纱线','c9a283','jersey')
            return ('08   领口  ·  针织','f6dbc1','wool')
        if 'reverse' in n:return inside
        if 'gingham' in n:
            j=np.arange(len(o.data.vertices))
            t=(j%257)/256
            v0=(j//257)/47
            # Tailored to the lining in its own rest shape. Diminish returns at the two points.
            g=.41+.59*unit(np.minimum(t,1.-t)/.117)
            s=2*np.minimum(t,1.-t)*137.
            h=v0*g*(24.7+2.14*np.sin(t*4*np.pi))
            u=.937*s-.354*h
            v=.355*s+.937*h
            return pattern(p,o,'08   雨帽  ·  小方格',('ffe1be','df7760','9c2225'),(u/6.89,v/6.89),'cotton',offset=.43)
        if 'inside' in n:return inside
        if m=='trim':return thread
        if m=='welt':return border
        if 'flap' in n or 'Turned' in n:return ('06   雨衣  ·  翻边','b92129','vinyl',dict(rough=.401,coat=.14))
        return oil
    if i==16:
        if n.startswith('Grommet'):return nickel if m!='rim' else ('08   绳孔  ·  阴影','5a1e1b','leather')
        if n.endswith('stopper'):return ('08   绳结  ·  收口','e6c499','gum')
        if 'thread' in n:return ('08   绳结  ·  缠线','d2b38c','jersey')
        return ('08   帽绳  ·  本白','f8e1bf','cord')
    if i==18:
        if 'pinstripe' in n:return ('09   雨靴沿  ·  凸线','6e4c42','gum')
        if 'foxing' in n:return ('09   雨靴沿  ·  硫化胶','4e342c','gum')
        if n.endswith('welt'):return ('09   雨靴底  ·  外圈','322424','gum')
        return ('09   雨靴底  ·  防滑块','2e2121','gum')
    if i==19:
        if m=='welt':return ('09   雨靴  ·  接合线','99151d','enamel',dict(rough=.328,coat=.192))
        if m=='fold':return ('09   雨靴  ·  加固面','aa2226','enamel')
        return scuff(p.mat('09   雨靴  ·  樱桃红','c92727','enamel',role='body',rough=.296,coat=.33,spec=.369),.463,'fbb799',.997)
    if i==20:
        if m=='trim':return ('10   牛仔裤  ·  橙线','b8855a','cord')
        if m=='welt':return ('10   牛仔裤  ·  止口','373445','denim')
        x,y,z=coords(o).T
        dx=abs(x+2.11)-36.
        w=.69*np.exp(-(dx/15.9)**2-((z-100.+.136*dx+1.743*np.sin(x*.37))/17.44)**2)*unit((-y+1)/32.)
        w+=.21*np.exp(-((z-96.-.184*dx)/10.17)**2)*unit(y/36.)
        w+=.086*np.exp(-((z-108.)/16.)**2)*(.61+.36*np.sin(.31*dx+.43*y))
        w*=.893+.323*np.sin(.291*z-.142*x)+.166*np.sin(.37*x+.619*z)+.27*np.sin(.761*x+.812*z)**2
        return twill(washout(p,o,'10   牛仔裤  ·  膝盖水洗','40465a','908171',w),'353348',(4.6,4.15,-4.71),.26)
    if i==21:
        if m=='trim':return ('10   翻边  ·  明线','d6a172','cord')
        if m=='welt':return ('10   翻边  ·  折线','736158','denim')
        if m=='rib':return ('10   翻边  ·  缝份','574945','denim')
        mesh=o.data
        phase=mesh.attributes.new('Weft','FLOAT','CORNER')
        q=np.empty(len(mesh.loops),'i')
        mesh.loops.foreach_get('vertex_index',q)
        u=(q%142).reshape(-1,4)/142.
        seam=np.ptp(u,axis=1)>.5
        u[seam]+=np.where(u[seam]<.5,1.,0.)
        u=u.ravel()
        w=(q//142)/44.
        a=2.*np.pi*(159.*u*np.sign(np.mean(coords(o)[:,0]))-11.63*w+.061*np.sin(u*66.+w*4.867)+.022*np.sin(43.*w+120.*u))
        phase.data.foreach_set('value',np.asarray(a,dtype='f'))
        return twill(p.mat('10   翻边  ·  露纬斜纹','b7a596','denim',role='fabric'),'3b4656',(3.29,2.24,-3.45),.777)
    return False
