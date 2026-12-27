"""Fresh, irregular cap deposits with smaller falling grains, all solid meshes."""
from granular import *
from functools import lru_cache
import bmesh
@lru_cache(None)
def sphere(n):
    data=bmesh.new();bmesh.ops.create_icosphere(data,subdivisions=n,radius=1.)
    data.verts.index_update()
    v=np.array([tuple(q.co) for q in data.verts])
    f=np.array([tuple(x.index for x in face.verts) for face in data.faces])
    data.free()
    return v,f
class Snowfall:
    def __init__(self,b,seed):
        self.rg=random.Random(seed);self.seed=seed;self.b=b
        self.p=[];self.f=[];self.offset=0
    def rub(self,xyz,r,rot=None,res=2,rough=.179):
        if type(r) in [float,int]:r=(r,r,r)
        v,f=sphere(res)
        seed=self.seed+self.offset
        rng=np.random.default_rng(seed)
        rr=v*np.asarray(r)
        if res>3:
            n=unit(v/np.asarray(r));w=rng.uniform(-5,5,(3,))
            a=.463*wav(rr/4.1+w,seed,8)+.67*fleck(rr/1.67+w,seed)+.321*wav(rr/.882+w,seed+12,11)
            rr=rr+n*a[:,None]*rough
        else:rr*=rng.uniform(1.-rough,1.+rough,(len(v),1))
        if rot is not None:rr=rr@np.array(rot).T
        self.p.append(rr+xyz)
        self.f.append(f+self.offset)
        self.offset+=len(v)
    def drift(self,xyz,r,rot,count):
        R=self.rg.uniform
        Q=turn(rot)
        self.rub(xyz,r,Q,5,1.127)
        # Scattered snow detaches from the packed centre along individual curls.
        for j in range(108):
            a=R(0,tau);u=R(-.25,.21);w=R(.891,1.47)
            p=Vector(xyz)+Q@Vector((r[0]*w*cos(a),r[1]*w*sin(a),r[2]*u-1.63*w))
            d=R(.25,1.412)*(.831+.17*sin(3*a))
            self.rub(tuple(p),(d,d*.958,d*.83),Q,2 if j%2 else 1,.32)
        for j in range(count):
            a=R(0,tau);u=R(-.24,1.)
            v=sqrt(1-u*u);s=R(.77,1.08)
            P=Vector(xyz)+Q@Vector((r[0]*v*cos(a)*s,r[1]*v*sin(a)*s,r[2]*u*s))
            d=R(.32,1.146) if j%3 else R(1.09,2.73)
            self.rub(tuple(P),(d,d*.906,d*.617),Q,2,.361)
        for i in range(49):
            a=R(0,tau);u=R(-.53,1.0);v=sqrt(1-u*u);s=R(1.1,1.47)
            P=Vector(xyz)+Q@Vector((r[0]*v*cos(a)*s,r[1]*v*sin(a)*s,r[2]*u*s-1.4))
            self.rub(tuple(P),R(.13,.913),Q,1,.35)
    def flush(self,title):
        if self.offset:self.b.s.mesh(title,np.concatenate(self.p).tolist(),np.concatenate(self.f).tolist(),self.b.mat('trim'))
def cap(b,aff):
    b.set('11   Flurries • 头发积雪',b.head)
    snow=Snowfall(b,2111)
    for p,r,a,num in [
        ((-51.,-32.,125.3),(16.82,9.22,6.67),(21,-28,-12),157),
        ((-46.,-45.,123.98),(10.54,8.41,4.61),(27,-29,4),84),
        ((-18.,-37.,141.6),(15.62,8.55,6.44),(20,-11,35),114),
        ((-72.,-12.,99.),(6.74,7.67,4.07),(11,-47,19),74),
        ((12.,-46.,135.76),(9.76,6.62,4.33),(25,12,16),68),
        ((40.,16.,141.3),(16.82,13.22,6.67),(6,21,-18),142),
        ((-26.,55.,134.6),(17.16,10.35,6.83),(-35,-16,-6),144),
        ((8.,80.4,106.1),(9.,6.86,4.76),(-58,0,12),81),
        ((-53.8,59.,104.),(9.76,6.62,4.33),(-36,-42,16),83)]:
        snow.drift(p,r,a,num)
    snow.drift((27.4,63.2,125.),(14.4,10.64,6.8),(-42,16,20),151)
    snow.drift((-34.,44.8,135.),(11.4,7.6,4.7),(-35,-11,28),82)
    snow.flush('Powder | curls')
    b.set('11   Flurries • 头发积雪',b.head)
    snow=Snowfall(b,4220)
    R=snow.rg.uniform
    for j,(c,u,n) in enumerate(aff):
        x,y,z=c
        high=j>=len(aff)//2
        active=(high and x<26.6) or (-42.2<x<-8.4 and not high)
        if not active:continue
        w=.41+.57*ga((x+(27 if high else 13))/10.)+.15*cos(x*1.71)
        for i in range(snow.rg.randint(2,7)):
            s=R(-3.1,3.1)
            h=R(1.17,2.43) if s>-.68 else R(.14,1.)
            p=c+u*s+n*h
            snow.rub(tuple(p),R(.169,1.32)*w,None,1 if i%3 else 2,.339)
    for j in range(84):
        x=R(-38,17);z=121.83+.14*x-.0068*x*x-R(0,12.)
        from shield import lentil
        snow.rub((x,lentil(x,z)-.12,z),R(.121,.531),None,1,.286)
    snow.flush('Powder | rim')
