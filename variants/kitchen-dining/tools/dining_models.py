from pathlib import Path
import numpy as np, trimesh as tr
from trimesh.creation import cylinder, revolve, box
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial
from math import pi,cos,sin
folder=Path('assets/models')
def mat(name,c,r=.7,metal=0,alpha=255):
 return PBRMaterial(name=name,baseColorFactor=list(bytes.fromhex(c))+[alpha],metallicFactor=metal,roughnessFactor=r,alphaMode='BLEND' if alpha<255 else 'OPAQUE',doubleSided=True)
cloth=mat('Slate weave','40454c',.94); metal=mat('Graphite steel','262728',.38,.55); feet=mat('Glide','332b26')
steel=mat('Steel','b18c62',.32,.62); flax=mat('Linen','d8cbb8',.96)
crystal=mat('Crystal','71503e',.08,0,110)
parts={}
def add(g,m,x=0,y=0,z=0):
 g.apply_translation([x,y,z]);parts.setdefault(m.name,(m,[]))[1].append(g)
def lathe(points,m,x=0,y=0,z=0):
 g=revolve(points,sections=64)
 g.apply_transform(tr.transformations.rotation_matrix(-pi/2,[1,0,0]))
 add(g,m,x,y,z)
def save(name):
 scene=tr.Scene()
 for k,(m,gs) in parts.items():
  g=tr.util.concatenate(gs)
  if k=='Slate weave':
   normals=np.zeros_like(g.vertices)
   for column in g.faces.T:np.add.at(normals,column,g.face_normals)
   g.vertex_normals=tr.util.unitize(normals)
  g.visual=TextureVisuals(material=m)
  g.apply_scale(.01)
  scene.add_geometry(g,geom_name=k)
 print(name,scene.bounds)
 scene.export(str(folder/(name+'.glb')))
 parts.clear()
# Smooth padded wraparound shell swept from the front lip to the curved back.
profile=[(22,43,19,.5,0),(21.5,43.4,21,1.65,0),(20,43.7,22.5,2.5,.1),(17,43.7,23,2.7,.3),(10,43.2,23,2.8,.7),(0,42.6,23,2.9,1.1),(-10,42.3,22.8,2.9,1.8),(-15,43,22.5,2.8,2.5),(-18,45,22.3,2.7,3.5),(-20,49,22.2,2.5,4.2),(-21,56,22,2.3,4.5),(-22.5,65,21.5,2.2,4.4),(-24,73,20.6,2.1,4),(-25,78,19.5,2,3.7),(-25.4,80.5,18,1.7,3.5),(-25.6,81.8,15,1,3),(-25.6,82.2,11,.35,2)]
# Stitch channels follow the padded front and continue across the back.
p=np.array(profile)
curve=np.vstack([p[0],p,p[-1]])
def sample(i,t):
 a,b,c,d=curve[i:i+4]
 return .5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)
rows=[]
for i in range(len(p)-1):
 count=max(2,int(np.linalg.norm(p[i+1,:2]-p[i,:2])*1.7))
 rows.extend(sample(i,j/count) for j in range(count))
rows.append(p[-1])
v=[]; f=[]; n=160
for i,(z,y,w,h,curl) in enumerate(rows):
 dz,dy=np.subtract(rows[min(i+1,len(rows)-1)][:2],rows[max(0,i-1)][:2]);l=np.hypot(dz,dy)
 for j in range(n):
  t=j*2*pi/n
  u=cos(t)
  across=min(abs(y-61),abs(y-73)) if y>50 else min(abs(z-8),abs(z+7))
  dist=min(abs(abs(u)-.335)*w,across)
  tuck=(.76*np.exp(-(dist/.61)**2)+.32*np.exp(-(dist/2.4)**2))*min(1,h/2)
  a=(h-tuck)*np.sign(sin(t))*abs(sin(t))**.36+curl*u*u
  v.append([u*w,y-a*dz/l,z+a*dy/l])
  if i:
   b=i*n+j;c=i*n+(j+1)%n;f.extend([(b-n,c-n,b),(b,c-n,c)])
for j in range(1,n-1):
 b=len(v)-n;f.extend([(0,j+1,j),(b,b+j,b+j+1)])
g=tr.Trimesh(v,f)
if g.volume<0:g.invert()

add(g,cloth)
for x in [-1,1]:
 for z in [-1,1]:
  a=np.array([20*x,.4,19*z-1]); b=np.array([14*x,41,12*z-1])
  leg=revolve([[0,0],[1.1,0],[1.8,np.linalg.norm(b-a)],[0,np.linalg.norm(b-a)]],sections=28)
  leg.apply_transform(tr.geometry.align_vectors([0,0,1],b-a));add(leg,metal,*a)
  add(cylinder(1.08,segment=[a-[0,.4,0],a+[0,.2,0]]),feet)
save('dining-shell')
frame=mat('Black powder coat','232425',.42,.45)
for x in [-36.75,36.75]:add(box([2.5,68.5,3]),frame,x,36.75,0)
add(box([76,2.5,3]),frame,0,1.25,0)
save('dining-frame')
dark=mat('Charcoal stoneware','333639',.38)
lathe([[0,0],[15.9,0],[16,.14],[15.85,.22],[0,.22]],flax,0,0,1.4)
lathe([[0,0],[7.4,0],[7.7,.26],[9,.38],[12.8,1.7],[13,1.92],[12.8,2.12],[12.3,2.1],[9,.86],[8,.65],[0,.65]],dark,0,.22,1.4)
lathe([[0,0],[5,0],[6,.3],[8,1.4],[9.5,3.6],[9.5,3.85],[9.2,3.85],[7.6,1.7],[5,.65],[0,.65]],dark,0,.87,1.4)
def blade(x,z,w,l):add(box([w,.23,l]),steel,x,.35,z)
for side in [-1,1]:blade(side*18,6,1.12,10.7)
blade(17.75,-4,1.62,10)
blade(-18,-1,2,3.8)
for i in range(4):blade(-18+(i-1.5)*.54,-5,.32,4.6)
lathe([[0,0],[3,0],[3,.2],[.35,.5],[.24,6],[2.3,7],[3.5,9],[3.5,11],[2.9,15],[2.75,15],[3.34,11],[3.34,9],[2.2,7.2],[0,6.5]],crystal,12,0,-13)
save('dining-place')

# Amber vase and eucalyptus stems with folded leaves.
amber=mat('Smoked amber','694733',.12,0,188)
twig=mat('Stem','584e37')
greens=[mat('Leaf '+str(i),c) for i,c in enumerate(['536d59','779280','9daf98','3e5946'])]
lathe([[0,0],[5.2,0],[5.8,.65],[6,2],[6,12],[5.5,14],[3.4,16],[3.4,20],[3,20],[3,16],[5.1,13.8],[5.6,12],[5.6,1],[0,1]],amber)
def branch(a,b,r):
 add(cylinder(r,segment=[a,b],sections=8),twig)
for i,(x,y,z) in enumerate([(-14,42,1),(8,48,3),(14,36,-6),(-5,37,-8),(1,39,9)]):
 base=np.array([i-2.,19,0]);end=np.array([x,y,z])
 branch([0,1,0],base,.14)
 def point(t):return base+(end-base)*t+np.array([0,3*sin(t*pi),0])
 for k in range(8):
  branch(point(k/8),point((k+1)/8),.11)
  a=point(.13+.12*k)
  angle=i*2.12+k*2.74
  direction=np.array([cos(angle),.25+.065*k,sin(angle)])
  side=np.array([-sin(angle),.34*cos(angle),cos(angle)])
  b=a+direction*1.2
  branch(a,b,.065)
  vs=[];fs=[]
  for j in range(11):
   t=j/10
   mid=b+direction*t*(5.3-.22*k)+[0,.9*sin(pi*t),0]
   for h in [-1,0,1]:
    vs.append(mid+side*h*(1.95-.08*k)*sin(pi*t)**.74+[0,.35*abs(h)*sin(pi*t),0])
   if j:
    for q in [3*j,3*j+1]:fs.extend([(q-3,q,q+1),(q-3,q+1,q-2)])
  add(tr.Trimesh(vs,fs),greens[(i+k)%4])
save('dining-vase')

