import trimesh, numpy as np, math

# Simplified source generator for the downloadable GLB prototype.
# Full model generation is performed by this script; see project docs/CHARACTER_HEROINE.md.
# Install dependency: pip install trimesh

scene = trimesh.Scene()
materials = {
    'skin': [232,183,151,255], 'hair': [65,35,27,255], 'hair2': [88,48,34,255],
    'dress': [126,96,91,255], 'white': [244,237,222,255], 'dot': [248,244,230,255],
    'shoe': [91,70,64,255], 'sole': [54,43,40,255], 'eye_white': [250,247,238,255],
    'iris': [73,48,35,255], 'pupil': [22,18,17,255], 'mouth': [139,70,67,255],
    'hairtie': [111,75,120,255]
}
def add(mesh, name, color):
    mesh.visual.material = trimesh.visual.material.PBRMaterial(name=name, baseColorFactor=materials[color], roughnessFactor=.82)
    scene.add_geometry(mesh, node_name=name)
def ball(name, pos, scale, color, sub=2):
    m=trimesh.creation.icosphere(subdivisions=sub); m.apply_scale(scale); m.apply_translation(pos); add(m,name,color)
def rod(name,a,b,r,color):
    a=np.array(a,float); b=np.array(b,float); d=b-a
    m=trimesh.creation.cylinder(radius=r,height=np.linalg.norm(d),sections=12)
    T=trimesh.geometry.align_vectors([0,0,1],d/np.linalg.norm(d)); T[:3,3]=(a+b)/2; m.apply_transform(T); add(m,name,color)
def dress_ring(name,y0,y1,r0,r1,color):
    n=32; v=[]; f=[]
    for y,r in [(y0,r0),(y1,r1)]:
        for i in range(n):
            t=2*math.pi*i/n; v.append([r*math.cos(t),y,r*math.sin(t)])
    for i in range(n):
        j=(i+1)%n; f.extend([[i,j,n+j],[i,n+j,n+i]])
    add(trimesh.Trimesh(vertices=v,faces=f,process=False),name,color)
for s,side in [(-1,'L'),(1,'R')]:
    x=s*.105
    ball('sole '+side,(x,.075,.09),(.13,.07,.22),'sole'); ball('shoe '+side,(x,.14,.07),(.125,.105,.19),'shoe')
    rod('leg '+side,(x,.20,0),(x,.57,-.015),.072,'skin')
    ball('shoulder '+side,(s*.205,1.13,0),(.095,.105,.095),'skin')
    rod('upper arm '+side,(s*.22,1.12,0),(s*.30,.88,.015),.066,'skin')
    rod('forearm '+side,(s*.30,.88,.015),(s*.28,.68,.10),.055,'skin')
    ball('hand '+side,(s*.28,.65,.11),(.065,.075,.045),'skin')
dress_ring('flared dress',.55,1.20,.36,.19,'dress'); dress_ring('bodice',1.05,1.27,.19,.17,'dress'); dress_ring('lace hem',.55,.585,.365,.36,'white')
ball('collar left',(-.09,1.245,.17),(.13,.035,.105),'white'); ball('collar right',(.09,1.245,.17),(.13,.035,.105),'white')
for y,r,count in [(.67,.34,12),(.84,.29,11),(1.02,.235,9),(1.15,.19,8)]:
    for i in range(count):
        a=2*math.pi*i/count; ball('polka dot',(r*math.sin(a),y,r*math.cos(a)+.008),(.035,.04,.014),'dot',1)
rod('neck',(0,1.20,0),(0,1.34,0),.075,'skin'); ball('head',(0,1.48,.015),(.255,.30,.235),'skin',3)
ball('hair cap',(0,1.68,-.005),(.265,.19,.245),'hair',3); ball('back hair',(0,1.49,-.16),(.245,.28,.13),'hair',2); ball('ponytail',(-.11,1.72,-.20),(.14,.16,.14),'hair2')
ball('hair tie',(-.11,1.62,-.25),(.055,.045,.055),'hairtie')
for s in [-1,1]:
    ball('ear',(s*.25,1.47,.01),(.055,.085,.045),'skin')
    x=s*.095; ball('eye white',(x,1.52,.222),(.066,.085,.027),'eye_white'); ball('iris',(x+.006,1.515,.247),(.036,.052,.016),'iris'); ball('pupil',(x+.006,1.515,.259),(.021,.034,.009),'pupil')
    ball('side lock',(s*.22,1.52,0),(.065,.20,.09),'hair2')
ball('nose',(0,1.445,.25),(.027,.045,.03),'skin'); ball('mouth',(0,1.365,.238),(.052,.012,.012),'mouth')
scene.export('mini_subway_heroine.glb')
