import bpy,math,random,json,sys,time,os
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
M={}
def mat(n,c):
    if n in M: return M[n]
    m=bpy.data.materials.new(n);m.diffuse_color=(c[0]/255,c[1]/255,c[2]/255,1);m.roughness=0.6;M[n]=m;return m
def base(kind):
    if kind=='cube': bpy.ops.mesh.primitive_cube_add(size=1)
    elif kind=='cyl': bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=1,depth=1)
    elif kind=='sph': bpy.ops.mesh.primitive_uv_sphere_add(segments=18,ring_count=12,radius=1)
    o=bpy.context.object;me=o.data;me.materials.append(mat('_d',(200,200,200)))
    if kind!='cube':
        for p in me.polygons: p.use_smooth=True
    bpy.data.objects.remove(o);return me
ME={k:base(k) for k in ('cube','cyl','sph')}
def obj(kind,loc,scale,m,rot=(0,0,0),parent=None):
    o=bpy.data.objects.new('o',ME[kind]);sc.collection.objects.link(o);o.location=loc;o.scale=scale;o.rotation_euler=rot
    o.material_slots[0].link='OBJECT';o.material_slots[0].material=m
    if parent: o.parent=parent
    return o
def box(loc,size,m,**k): return obj('cube',loc,size,m,**k)
def cyl(loc,r,h,m,rot=(0,0,0),**k): return obj('cyl',loc,(r,r,h),m,rot=rot,**k)
def sph(loc,r,m,**k): return obj('sph',loc,(r,r,r),m,**k)
def empty(loc=(0,0,0)):
    e=bpy.data.objects.new('e',None);sc.collection.objects.link(e);e.location=loc;return e
def hide(o,h):
    o.hide_render=h
    for c in o.children_recursive: c.hide_render=h
def person(loc,col,s=9.5,hat=False):
    e=empty(loc);e.scale=(s,s,s)
    cyl((0,0,0.55),0.24,1.1,mat('p%d_%d_%d'%col,col),parent=e);sph((0,0,1.32),0.23,mat('skin',(236,196,160)),parent=e)
    if hat: cyl((0,0,1.6),0.2,0.3,mat('hat',(120,60,150)),parent=e)
    return e
# ---- prism / decal meshes (profile in x,z ; extruded along y)
def prism_mesh(me,pts,y0,y1):
    n=len(pts);v=[(x,y0,z) for x,z in pts]+[(x,y1,z) for x,z in pts]
    f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    me.clear_geometry();me.from_pydata(v,[],f);me.update()
class Poly:
    def __init__(s,pts,col,y0=-0.04,y1=0.0,name='d'):
        s.me=bpy.data.meshes.new(name);s.o=bpy.data.objects.new(name,s.me);sc.collection.objects.link(s.o);s.me.materials.append(mat('c%d_%d_%d'%tuple(col),col));s.y0=y0;s.y1=y1
        if pts: prism_mesh(s.me,pts,y0,y1)
    def set(s,pts):
        if pts and len(pts)>=3: prism_mesh(s.me,pts,s.y0,s.y1);s.o.hide_render=False
        else: s.o.hide_render=True
    def color(s,col): s.me.materials[0]=mat('c%d_%d_%d'%tuple(col),col)
def clipz(pts,L):
    out=[]
    for i in range(len(pts)):
        a=pts[i];b=pts[(i+1)%len(pts)];ia=a[1]<=L;ib=b[1]<=L
        if ia: out.append(a)
        if ia!=ib:
            t=(L-a[1])/(b[1]-a[1]);out.append((a[0]+t*(b[0]-a[0]),L))
    return out
def thick(path,w):
    # union-ish polygon for a polyline: left side forward + right side backward
    L=[];R=[]
    for i,p in enumerate(path):
        a=path[max(0,i-1)];b=path[min(len(path)-1,i+1)];d=Vector((b[0]-a[0],b[1]-a[1]));d.normalize();n=Vector((-d.y,d.x))
        L.append((p[0]+n.x*w,p[1]+n.y*w));R.append((p[0]-n.x*w,p[1]-n.y*w))
    return L+R[::-1]
def subpath(path,s0,s1):
    # portion of polyline between arc-length fractions
    seg=[(Vector(path[i]),Vector(path[i+1])) for i in range(len(path)-1)];Ls=[(b-a).length for a,b in seg];T=sum(Ls);a0=s0*T;a1=s1*T;out=[];acc=0
    for (a,b),l in zip(seg,Ls):
        lo=max(a0,acc);hi=min(a1,acc+l)
        if hi>lo:
            p=a+(b-a)*((lo-acc)/l);q=a+(b-a)*((hi-acc)/l)
            if not out: out.append((p.x,p.y))
            out.append((q.x,q.y))
        acc+=l
    return out
def along(path,s):
    seg=[(Vector(path[i]),Vector(path[i+1])) for i in range(len(path)-1)];Ls=[(b-a).length for a,b in seg];T=sum(Ls);a0=min(max(s,0),1)*T;acc=0
    for (a,b),l in zip(seg,Ls):
        if a0<=acc+l: p=a+(b-a)*((a0-acc)/l);return (p.x,p.y)
        acc+=l
    return path[-1]
# ---- room
TILE=mat('tile',(120,206,206));FLOORM=mat('floor',(246,238,222));WHITE=mat('white',(250,250,250))
box((2,8,-0.25),(28,16,0.5),FLOORM);box((2,16.1,13),(28,0.4,26),TILE);box((-12.1,8,13),(0.4,16,26),mat('tile2',(104,190,196)))
for k in range(1,6): box((2,15.88,k*4.3),(28,0.06,0.12),mat('grout',(214,240,240)))
for k in range(-2,5): box((k*4.0-0.0,15.88,13),(0.12,0.06,26),mat('grout',(214,240,240)))
box((16.1,11.5,13),(0.4,9,26),mat('tile2',(104,190,196)));box((16.1,3.0,22),(0.4,8,8),mat('tile2',(104,190,196)))
box((-7,15.7,17),(6,0.3,5),mat('glass',(190,232,255)));box((-7,15.75,17),(6.5,0.2,0.3),WHITE);box((-7,15.75,17),(0.3,0.2,5.4),WHITE)
box((-8.5,13.5,7.6),(5,3.4,1.2),WHITE);cyl((-8.5,13.5,3.5),0.7,7,WHITE);box((-8.5,15.7,13),(4,0.2,5),mat('mirror',(206,236,246)))
box((9,6,0.06),(6,4,0.12),mat('mat',(250,170,120)))
CLK=cyl((6,15.7,19),2.0,0.3,WHITE,rot=(math.radians(90),0,0));cyl((6,15.5,19),2.2,0.2,mat('gold',(236,180,60)),rot=(math.radians(90),0,0))
HAND=[box((6,15.3,19),(0.18,0.1,1.6),mat('dark',(50,54,64))),box((6,15.25,19),(0.14,0.1,1.2),mat('red',(226,60,50)))]
# ground cut
box((2,8,-30.5),(120,16,60),mat('soil',(170,124,84)));box((2,8.2,-10.5),(120,16,0.5),mat('soil2',(150,108,74)))
# ---- toilet body (cut at y=0)
POR=Poly([(-2.2,0),(3.4,0),(3.4,2.8),(2.8,4.0),(-2.8,4.0),(-2.8,3.2),(-2.0,1.4)],(252,252,250),0.0,3.2)
SEAT=box((0,1.6,4.15),(5.8,3.4,0.25),mat('seat',(236,236,232)))
CAV=[(-2.3,3.9),(2.3,3.9),(1.5,2.0),(0.7,1.0),(-0.5,1.0),(-1.6,2.0)]
DARK=(64,72,92);WAT=(64,160,236)
Poly(CAV,DARK,-0.04,0.0)
PA=[(0.1,1.2),(0.1,-5.6)];PB=[(0.1,1.15),(1.0,0.75),(1.6,1.1),(1.95,2.2),(2.55,2.2),(2.85,1.2),(2.85,-5.6)]
CHA=Poly(thick(PA,0.42),DARK,-0.05,0.0);CHB=Poly(thick(PB,0.36),DARK,-0.05,0.0)
SEW=[(-0.6,-6.6),(16,-6.6),(16,-5.3),(-0.6,-5.3)];SEWB=[(2.2,-6.6),(16,-6.6),(16,-5.3),(2.2,-5.3)]
Poly([(-0.9,-6.9),(16,-6.9),(16,-5.0),(-0.9,-5.0)],(150,154,164),-0.03,0.6);SEWD=Poly(SEW,DARK,-0.05,0.0);Poly([(-0.6,-6.6),(16,-6.6),(16,-6.25),(-0.6,-6.25)],(110,130,90),-0.06,0.0)
PIPEWA=Poly(thick([(0.1,0.0),(0.1,-5.2)],0.62),(150,154,164),-0.03,0.6);PIPEWB=Poly(thick([(2.85,0.0),(2.85,-5.2)],0.56),(150,154,164),-0.03,0.6)
BW=Poly(None,WAT,-0.07,0.0);TRW=Poly(None,WAT,-0.08,0.0);FLW=Poly(None,WAT,-0.09,0.0)
# tank
TANK=empty((0,0,0));TK=Poly([(2.5,4.2),(5.3,4.2),(5.3,8.8),(2.5,8.8)],(252,252,250),0.0,3.2);TK.o.parent=TANK
TKC=Poly([(2.8,4.5),(5.0,4.5),(5.0,8.5),(2.8,8.5)],DARK,-0.04,0.0);TKC.o.parent=TANK
TKW=Poly(None,WAT,-0.07,0.0);TKW.o.parent=TANK
TKP=Poly([(2.6,3.85),(3.3,3.85),(3.3,4.55),(2.6,4.55)],DARK,-0.05,0.0);TKP.o.parent=TANK;TKPW=Poly(None,WAT,-0.08,0.0)
LEVER=box((2.3,-0.2,7.6),(0.9,0.3,0.3),mat('chrome',(190,196,206)),parent=TANK)
SUP=box((6.6,-0.1,8.0),(2.6,0.3,0.3),mat('chrome',(190,196,206)),parent=TANK);VALVE=box((5.0,-0.15,8.0),(0.5,0.4,0.6),mat('vred',(226,60,50)),parent=TANK)
INFLOW=Poly(None,WAT,-0.085,0.0)
FLOAT=sph((3.6,-0.2,6),0.42,mat('orange',(250,150,40)),parent=TANK);FARM=box((4.3,-0.2,6.6),(1.5,0.1,0.1),mat('chrome',(190,196,206)),parent=TANK)
OVF=[Poly(None,WAT,-0.1,0.0) for k in range(2)]
POOL=box((2,8,-0.3),(27.6,15.6,0.4),mat('pool',(96,180,240)))
DUCK=empty((8,3,0));sph((0,0,0.5),0.7,mat('duck',(255,214,40)),parent=DUCK);sph((0.5,0,1.3),0.42,mat('duck',(255,214,40)),parent=DUCK);box((1.0,0,1.25),(0.4,0.3,0.15),mat('orange',(250,150,40)),parent=DUCK)
# blob with eyes
BLOB=empty((0,-0.5,2.4));sph((0,0,0),0.5,mat('blob',(150,100,60)),parent=BLOB)
for sx in (-1,1): sph((sx*0.2,-0.42,0.12),0.15,WHITE,parent=BLOB);sph((sx*0.2,-0.54,0.12),0.07,mat('dark',(50,54,64)),parent=BLOB)
# gayung, bucket, stream
GAY=empty((-2,-0.6,7));cyl((0,0,0),0.7,0.9,mat('gay',(80,200,140)),parent=GAY);box((-1.1,0,0.2),(1.4,0.25,0.2),mat('gay',(80,200,140)),parent=GAY)
BUCK=empty((-3,-0.6,8));cyl((0,0,0),1.5,2.4,mat('buck',(240,90,80)),parent=BUCK);cyl((0,0,1.15),1.3,0.15,mat('cwat',WAT),parent=BUCK)
STREAM=Poly(None,WAT,-0.11,0.0)
# gas puffs
GAS=[sph((0,-0.5,-20),0.4,mat('gas',(150,200,70))) for k in range(14)]
# people
YOU=person((-7.5,5,0),(60,130,200));GUEST=person((30,3,0),(226,90,120),hat=True)
# squat toilet (ending)
SQ=empty((-7.5,3,0));box((0,0,0.25),(4.4,6,0.5),WHITE,parent=SQ);box((0,-0.3,0.52),(1.6,3.2,0.06),mat('dark',(50,54,64)),parent=SQ)
for sx in (-1,1): box((sx*1.5,0,0.56),(1.0,3.6,0.08),mat('grout',(214,240,240)),parent=SQ)
# ---- render
sc.render.engine='BLENDER_WORKBENCH';sh=sc.display.shading
sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='MATERIAL';sh.show_shadows=True;sh.shadow_intensity=0.2;sh.show_cavity=True;sh.cavity_type='BOTH'
sc.display.light_direction=(0.35,-0.5,0.79);sc.display.render_aa=os.environ.get('AA','5')
w=bpy.data.worlds.new('w');sc.world=w;w.color=(0.55,0.78,1.0);sc.view_settings.view_transform='Standard'
sc.render.resolution_x=int(os.environ.get('RW',720));sc.render.resolution_y=int(os.environ.get('RH',1280));sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=92
cd=bpy.data.cameras.new('c');CAM=bpy.data.objects.new('c',cd);sc.collection.objects.link(CAM);sc.camera=CAM
def look(eye,tgt,lens=35):
    CAM.location=eye;d=Vector(tgt)-Vector(eye);CAM.rotation_euler=d.to_track_quat('-Z','Y').to_euler();cd.lens=lens;cd.clip_end=800
def sm(u,a=0.0,b=1.0):
    u=min(1,max(0,(u-a)/(b-a)));return u*u*(3-2*u)
CUTS=[0,8.17,12.73,18.17,30.04,36.89,45.32,53.30,58.94,64.50,72.53,77.4]
REST=2.2
def state(t):
    i=max(j for j in range(len(CUTS)-1) if CUTS[j]<=t);lt=t-CUTS[i];u=min(1,lt/(CUTS[i+1]-CUTS[i]))
    S=dict(trap=i>=3,tank=i>=7,bowl=REST if i>=3 else 0.0,flush=0.0,tkw=0.0,pool=0.0,blob=None,labels=[],guest=30.0,you=(-7.5,5),gay=None,buck=None,gas=0,lever=0.0,flt=None,valve=True,inflow=False,ovf=0.0,sq=False,duck=False,clock=False)
    for g in GAS: g.location=(0,-0.5,-30)
    CLOSE=((1.5,-24,3.5),(1.3,0,1.2),35)
    if i==0:
        k=sm(u,0.0,0.75);look((2+18*(1-k),-58+30*k,16-10*k),(1.0,2,6-3.5*k),34);S.update(trap=True,tank=True,bowl=REST,tkw=1.0,flt=1.0,valve=False)
    elif i==1:
        look((1.2,-27+3*u,3.5-1.5*u),(0.6,0,0.6-1.5*u),35);S['labels']=[('Pipa lurus',(0.1,0,-3),(90,96,110),sm(u,0.5,0.62))]
    elif i==2:
        S['gas']=1;look((2+6*sm(u,0.35,0.6),-30-12*sm(u,0.35,0.6),4+3*sm(u,0.35,0.6)),(1+4*sm(u,0.35,0.6),0,1+3*sm(u,0.35,0.6)),35)
        S['guest']=30-18*sm(u,0.3,0.45)+26*sm(u,0.52,0.66)
    elif i==3:
        S['gas']=2
        if u<0.49: look((1.6,-25+2*u,2.5),(1.5,0,0.8),35);S['labels']=[('Leher angsa',(2.0,0,3.3),(20,110,200),sm(u,0.12,0.2)),('Air menyumbat bau',(-0.6,0,2.0),(30,140,90),sm(u,0.28,0.36))]
        else:
            S['clock']=True;look((3.5,-14+2*u,17),(6,16,19.3),38);S['labels']=[('1775',(6,15,22.2),(160,110,30),sm(u,0.52,0.6))]
    elif i==4:
        look((0.4,-17+1*u,5.2),(0.0,0,2.9),35);b=0.12*math.sin(lt*3);S['blob']=(-0.2+0.2*math.sin(lt*1.3),REST+0.25+b)
        for tg in (2.2,4.4):
            d=lt-tg
            if 0<d<1.1: S['gay']=(sm(d,0,0.3)*(1-sm(d,0.8,1.1)),d);S['bowl']=REST+0.18*math.sin(d*math.pi/1.1)
    elif i==5:
        p=sm(u,0.12,0.24)*(1-sm(u,0.34,0.44));S['buck']=p;rise=sm(u,0.14,0.26);suck=sm(u,0.3,0.5);S['bowl']=REST+1.3*rise-2.3*suck+1.2*sm(u,0.6,0.85)*0
        S['flush']=sm(u,0.24,0.3)*(1-sm(u,0.52,0.6));S['bowl']=max(1.25,S['bowl'])
        if u<0.3: S['blob']=(-0.2,S['bowl']+0.25)
        elif u<0.5: S['blob']=('path',(u-0.3)/0.2)
        look((1.4,-23-3*sm(u,0.25,0.5),3.6-1.6*sm(u,0.25,0.5)),(1.3,0,1.8-2.2*sm(u,0.25,0.5)),35);S['labels']=[('Sifon',(2.25,0,3.2),(20,110,200),sm(u,0.72,0.8))]
    elif i==6:
        if u<0.33:
            S['you']=(-7.5+9*((lt*0.5)%1),5);S['buck']=-1;look((2,-44,12),(0,4,7),35)
        else:
            S['tank']=True;k=sm(u,0.33,0.45);S['tdrop']=14*(1-k);fl=sm(u,0.62,0.68);S['lever']=fl*(1-sm(u,0.8,0.9));S['tkw']=1-sm(u,0.64,0.8);S['flush']=sm(u,0.66,0.72)*(1-sm(u,0.86,0.94));S['bowl']=REST+0.9*sm(u,0.66,0.74)-0.9*sm(u,0.8,0.92)
            look((2.6,-27,6.5),(2.2,0,4.6),35);S['labels']=[('Tangki',(3.9,0,9.9),(20,110,200),sm(u,0.45,0.52))]
    elif i==7:
        S['tkw']=min(1.0,0.0+1.6*u);S['inflow']=True;S['ovf']=sm(u,0.56,0.64);S['pool']=sm(u,0.64,0.95);S['duck']=u>0.66
        k=sm(u,0.6,0.8);look((2.8+4*k,-27-16*k,7+3*k),(2.6-1*k,2,6.2-3.5*k),35)
    elif i==8:
        f=sm(u,0.2,0.7);S['tkw']=0.25+0.67*f;S['flt']=0.25+0.67*f;S['inflow']=f<0.98;S['valve']=f<0.98
        look((4.6,-13,7.4),(3.9,0,6.6),35);S['labels']=[('Pelampung',(3.4,0,5.2+1.6*f),(220,120,20),sm(u,0.1,0.2)),('Keran menutup sendiri',(4.4,0,9.6),(30,140,90),sm(u,0.76,0.84))]
    elif i==9:
        S.update(tkw=0.92,flt=0.92,valve=False);look((2.4,-30,4.6),(1.8,0,2.2),35)
        tt=[0.0,0.105,0.2,0.3];L=[('Leher angsa',(1.9,0,1.2),(20,110,200)),('Sifon',(2.6,0,3.3),(120,80,190)),('Tangki',(3.9,0,9.6),(30,140,90)),('Pelampung',(3.6,0,7.9),(220,120,20))]
        S['labels']=[(a,b,c,sm(u,q,q+0.05)*(1-sm(u,0.62,0.68))) for (a,b,c),q in zip(L,tt)]
        if u>0.66:
            S['guest']=30-22*sm(u,0.6,0.7)+26*sm(u,0.8,0.92);S['blob']=(-0.2,REST+0.25+0.1*math.sin(lt*3));k=sm(u,0.64,0.74);look((2.4+5*k,-30-10*k,4.6+3*k),(1.8+3*k,0,2.2+3*k),35)
    else:
        S.update(tkw=0.92,flt=0.92,valve=False,sq=True);look((-1.5,-40+4*u,11-2*u),(-2.4,2,3),35)
    # ---- apply
    trap=S['trap'];CHA.o.hide_render=trap;PIPEWA.o.hide_render=trap;CHB.o.hide_render=not trap;PIPEWB.o.hide_render=not trap
    SEWD.set(SEWB if trap else SEW)
    bl=S['bowl'];BW.set(clipz(CAV,bl) if bl>1.05 else None)
    if trap:
        fl=S['flush'];TRW.set(thick(subpath(PB,0,0.42+0.58*fl),0.3) if True else None)
    else: TRW.set(None)
    FLW.set(None)
    hide(TANK,not S['tank']);TANK.location=(0,0,S.get('tdrop',0))
    tk=S['tkw'];TKW.set([(2.8,4.5),(5.0,4.5),(5.0,4.5+3.8*tk),(2.8,4.5+3.8*tk)] if (S['tank'] and tk>0.03) else None)
    TKP.o.hide_render=not S['tank'];TKPW.set([(2.65,3.85),(3.25,3.85),(3.25,4.55),(2.65,4.55)] if (S['tank'] and S['flush']>0.2 and i==6) else None)
    LEVER.rotation_euler=(0,-0.9*S['lever'],0)
    fz=4.5+3.8*(S['flt'] if S['flt'] is not None else 0)-0.1;FLOAT.hide_render=not (S['tank'] and S['flt'] is not None);FARM.hide_render=FLOAT.hide_render
    FLOAT.location=(3.5,-0.2,fz);FARM.location=(4.25,-0.2,(fz+8.0)/2);FARM.rotation_euler=(0,-math.atan2(8.0-fz,1.5),0);FARM.scale=(math.hypot(1.5,8.0-fz),0.1,0.1)
    VALVE.material_slots[0].material=mat('vred',(226,60,50)) if S['valve'] else mat('vgreen',(60,190,100))
    INFLOW.set([(4.75,7.8),(4.95,7.8),(4.95,4.5+3.8*tk),(4.75,4.5+3.8*tk)] if (S['tank'] and S['inflow']) else None)
    ov=S['ovf']
    OVF[0].set([(2.3,8.8),(2.5,8.8),(2.5,8.8-8.8*ov),(2.3,8.8-8.8*ov)] if ov>0.03 else None);OVF[1].set([(5.3,8.8),(5.5,8.8),(5.5,8.8-8.8*ov),(5.3,8.8-8.8*ov)] if ov>0.03 else None)
    POOL.location.z=-0.3+0.9*S['pool'];hide(DUCK,not S['duck']);DUCK.location=(7+2*math.sin(t*0.8),3+1.5*math.cos(t*0.6),0.45*S['pool']+0.1);DUCK.rotation_euler=(0,0,t*0.5)
    b=S['blob'];hide(BLOB,b is None)
    if b is not None:
        if b[0]=='path': x,z=along(PB+[(8,-5.9),(16,-5.9)],b[1]);BLOB.location=(x,-0.5,z);BLOB.scale=(0.6,0.6,0.6)
        else: BLOB.location=(b[0],-0.5,b[1]);BLOB.scale=(1,1,1)
    g=S['gay'];hide(GAY,g is None);st=None
    if g is not None:
        GAY.location=(-2.4+1.2*g[0],-0.6,7.5-1.2*g[0]);GAY.rotation_euler=(0,0.9*g[0],0)
        if g[0]>0.6: st=[(-1.1,6.6),(-0.9,6.6),(-0.4,bl),(-0.65,bl)]
    bk=S['buck'];hide(BUCK,bk is None)
    if bk is not None:
        if bk==-1: BUCK.location=(S['you'][0]+3.6,S['you'][1],7+0.4*abs(math.sin(lt*6)));BUCK.rotation_euler=(0,0,0)
        else:
            BUCK.location=(-3.4+0.8*bk,-0.7,8.6-0.8*bk);BUCK.rotation_euler=(0,1.5*bk,0)
            if bk>0.55: st=[(-1.9,7.6),(-0.9,7.6),(-0.1,bl),(-1.1,bl)]
    STREAM.set(st)
    YOU.location=(S['you'][0],S['you'][1],0+0.3*abs(math.sin(lt*6)) if (i==6 and u<0.33) else 0);hide(YOU,i in (1,3,4,5,8) or (i==0))
    GUEST.location=(S['guest'],3,0);hide(GUEST,S['guest']>28)
    if S['gas']:
        for k,g_ in enumerate(GAS):
            ph=((t*0.28+k/len(GAS))%1.0)
            if S['gas']==1:
                if ph<0.55: x,z=0.1+0.15*math.sin(k*2+t*3),-5.6+ph/0.55*7.8;s=0.3
                else:
                    q=(ph-0.55)/0.45;x=0.1+math.sin(k*1.7)*5*q;z=2.2+q*9+math.sin(k)*1.5*q;s=0.3+0.9*q
                g_.location=(x,-0.6,z);g_.scale=(s,s,s)
            else:
                x=2.85+0.12*math.sin(k*2+t*3);z=-5.6+ph*6.0+0.3*math.sin(t*4+k);g_.location=(x,-0.6,min(z,1.0));s=0.26;g_.scale=(s,s,s)
    hide(SQ,not S['sq'])
    if S['sq']: YOU.location=(4.5,9,0)
    a=t*0.6;HAND[0].rotation_euler=(0,a*12,0);HAND[1].rotation_euler=(0,a,0)
    sc.view_layers[0].update();labs=[]
    for txt,p,col,al in S['labels']:
        if al>0.02:
            v=world_to_camera_view(sc,CAM,Vector(p));labs.append([txt,v.x,1-v.y,list(col),al])
    return i,labs
if __name__=='__main__':
    a=sys.argv[1:]
    if a[0]=='test':
        for k,t in enumerate([float(x) for x in a[1:]]):
            t0=time.time();i,labs=state(t);sc.render.filepath=f'/home/claude/proj/s23/test_{k}.jpg';bpy.ops.render.render(write_still=True);print('T',t,i,round(time.time()-t0,2),flush=True)
    else:
        FPS=int(a[1]);f0=int(a[2]);f1=int(a[3]);L={}
        for f in range(f0,f1):
            i,labs=state(f/FPS);sc.render.filepath=f'/home/claude/proj/s23/fr/{f:05d}.jpg';bpy.ops.render.render(write_still=True);L[f]=labs
        json.dump(L,open(f'/home/claude/proj/s23/labs_{f0}_{f1}.json','w'))
