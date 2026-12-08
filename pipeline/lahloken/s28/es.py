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

PI=math.pi
def rect(x0,z0,x1,z1): return [(x0,z0),(x1,z0),(x1,z1),(x0,z1)]
WHITE=mat('white',(250,250,250));DARKM=mat('dark',(50,54,64));DARK=(64,72,92)
R=0.75;AR=PI*R;TOT=2*(15.04+AR);NS=35;SPC=TOT/NS;V=1.6
def pos(s):
    s%=TOT
    if s<2.5: return (-2.5+s,0.0,0.0,0)
    if s<12.5: d=s-2.5;return (0.866*d,0.5*d,PI/6,0)
    if s<15.04: return (8.66+(s-12.5),5.0,0.0,0)
    s-=15.04
    if s<AR: a=s/R;return (11.2+R*math.sin(a),4.25+R*math.cos(a),-a,1)
    s-=AR
    if s<2.54: return (11.2-s,3.5,-PI,2)
    s-=2.54
    if s<10: return (8.66-0.866*s,3.5-0.5*s,-PI+PI/6,2)
    s-=10
    if s<2.5: return (-s,-1.5,-PI,2)
    s-=2.5;a=s/R;return (-2.5-R*math.sin(a),-0.75-R*math.cos(a),-PI-a,3)
def phi2(s):
    s%=TOT
    if s<15.04: return 0.0
    if s<15.04+AR: return -(s-15.04)/R
    if s<TOT-AR: return -PI
    return -PI-(s-(TOT-AR))/R
def rot(v,a): return (v[0]*math.cos(a)-v[1]*math.sin(a),v[0]*math.sin(a)+v[1]*math.cos(a))
# ---- environment
box((0,4,-22.4),(90,24,40),mat('base',(56,92,136)))
FLC=mat('flr',(234,230,222))
box((-18.4,6,-1.2),(30,12,2.4),FLC);box((13.3,7.65,-1.2),(33.4,8.7,2.4),FLC);box((21.2,6,4.8),(19.2,12,0.4),FLC)
for k in range(-8,9): box((k*2.4,7.9,0.01),(0.05,8.2,0.02),mat('flr2',(210,204,194)))
box((0,12.2,8),(90,0.4,22),mat('wall',(250,226,190)))
for k,c in enumerate(((240,120,110),(110,190,170),(250,200,90),(130,160,230),(220,140,200))):
    box((-16+k*8.5,11.6,2.2),(6.5,0.8,4.4),mat('shop%d'%k,c));box((-16+k*8.5,11.1,1.6),(4.5,0.2,2.6),mat('glass',(200,232,250)))
    if k>=3: box((-16+k*8.5,11.6,7.2),(6.5,0.8,4.2),mat('shop%d'%((k+2)%5),c));box((-16+k*8.5,11.1,6.6),(4.5,0.2,2.6),mat('glass',(200,232,250)))
box((12.2,10,2.4),(0.8,0.8,4.8),WHITE)
Poly([(-3.4,-2.4),(-3.4,0.0),(0,0),(8.66,5),(12.2,5),(12.2,2.9),(9.3,2.9),(0.9,-2.4)],DARK,3.15,3.3)
Poly([(-2.5,0),(0,0),(8.66,5),(11.4,5),(11.4,6.5),(8.5,6.5),(-0.15,1.5),(-2.5,1.5)],(196,224,240),3.12,3.2)
Poly(thick([(-2.6,1.5),(-0.15,1.5),(8.5,6.5),(11.5,6.5)],0.14),(40,42,50),2.95,3.35)
PLT=box((11.25,1.5,5.07),(1.1,3.0,0.08),mat('steel',(176,182,194)));box((-2.9,1.5,0.07),(1.1,3.0,0.08),mat('steel',(176,182,194)))
MOT=empty((0,0,0));box((13.4,1.5,3.75),(1.6,1.8,1.3),mat('motor',(250,200,60)),parent=MOT);cyl((13.4,0.5,3.75),0.45,0.3,DARKM,rot=(PI/2,0,0),parent=MOT)
MB=Poly(thick([(13.4,3.75),(11.2,4.25)],0.07),(40,42,50),-0.12,-0.08);MB.o.parent=MOT
def gearf(r,N,col,x,z):
    p=2*PI/N;pts=[]
    for k in range(N):
        a=k*p
        for rho,f in ((r-0.09,0.0),(r-0.09,0.2),(r+0.09,0.3),(r+0.09,0.7),(r-0.09,0.8)): pts.append((rho*math.cos(a+f*p),rho*math.sin(a+f*p)))
    g=Poly(pts,col,-0.1,0.0);g.o.location=(x,0,z);d=Poly(rect(-0.07,-r*0.7,0.07,r*0.7),(50,54,64),-0.12,-0.1);d.o.parent=g.o;return g.o
SPK=[gearf(0.5,10,(240,150,60),11.2,4.25),gearf(0.5,10,(240,150,60),-2.5,-0.75)]
SM=[s_/8 for s_ in range(int(TOT*8)+1)]
def trail(off,ph=phi2,rng=None):
    out=[]
    for s in SM:
        if rng and not (rng[0]<=s<=rng[1]): continue
        x,z,_,_=pos(s);o=rot(off,ph(s));out.append((x+o[0],z+o[1]))
    return out
CHAIN=Poly(thick(trail((0.12,-0.5)),0.045),(60,64,76),-0.03,0.03)
RAILA=Poly(thick(trail((0.12,-0.66),rng=(0,15.04)),0.035),(250,150,40),-0.06,-0.02);RAILB=Poly(thick(trail((0.9,-0.46),rng=(0,15.04)),0.035),(60,190,230),-0.06,-0.02)
STM=mat('step',(184,190,202));RID=mat('ridge',(120,126,140));STY=mat('stepy',(255,214,40))
STEPS=[];REARW=[]
for k in range(NS):
    p=Poly([(0,0),(1.0,0),(1.0,-0.25),(0,-0.5)],(184,190,202),0.0,3.0)
    for j in range(8): box((0.5,0.2+0.36*j,0.03),(1.0,0.12,0.06),RID,parent=p.o)
    box((0.04,1.5,0.035),(0.08,3.0,0.07),mat('yel',(255,214,40)),parent=p.o)
    cyl((0.12,-0.04,-0.5),0.14,0.12,mat('wa',(250,150,40)),rot=(PI/2,0,0),parent=p.o);rw=cyl((0.9,-0.04,-0.3),0.14,0.12,mat('wb',(60,190,230)),rot=(PI/2,0,0),parent=p.o)
    STEPS.append(p);REARW.append(rw)
BELT=Poly(thick(trail((0,-0.08),ph=lambda s:pos(s)[2]),0.09),(50,54,64),0.0,3.0);BM=[box((0,1.5,-90),(0.16,3.02,0.24),mat('bm',(230,230,236))) for k in range(18)]
COMB=empty((0,0,0));box((10.72,1.5,5.07),(0.5,3.0,0.08),STY,parent=COMB)
for j in range(7): box((10.3,0.38+0.36*j,5.045),(0.5,0.1,0.07),STY,rot=(0,0.1,0),parent=COMB)
SAND=empty((0,0,-90));box((0,0,0.04),(0.75,0.32,0.08),mat('sand',(236,60,50)),parent=SAND);box((0.15,0,0.12),(0.3,0.26,0.05),mat('sand2',(250,250,250)),parent=SAND)
BAG=empty((-4.6,1.6,0));box((0,0,0.55),(0.9,0.5,1.1),mat('bag',(250,170,60)),parent=BAG);box((0,0,1.25),(0.5,0.08,0.3),DARKM,parent=BAG)
GRO=[sph((0,0,-90),0.24,mat('gro%d'%k,c)) for k,c in enumerate(((250,150,40),(110,190,90),(236,60,50)))]
def mkp(col,pants=(60,64,90)):
    r=empty((0,0,-90));cm=mat('pc%d_%d_%d'%col,col);sk=mat('skin',(236,196,160));pm=mat('pp%d_%d_%d'%pants,pants)
    box((0,0,1.95),(0.5,0.8,1.2),cm,parent=r);sph((0,0,2.98),0.42,sk,parent=r)
    for sy in (-1,1): sph((0.36,sy*0.16,3.05),0.07,DARKM,parent=r)
    H=[];A=[]
    for sy in (-1,1):
        h=empty((0,sy*0.2,1.4));h.parent=r;cyl((0,0,-0.65),0.16,1.3,pm,parent=h);box((0.12,0,-1.33),(0.46,0.26,0.14),DARKM,parent=h);H.append(h)
        a=empty((0,sy*0.52,2.45));a.parent=r;cyl((0,0,-0.5),0.12,1.0,cm,parent=a);sph((0,0,-1.05),0.15,sk,parent=a);A.append(a)
    return dict(r=r,H=H,A=A)
def pose(p,x,y,z,walk=None,lean=0.0,arms=None,face=1):
    p['r'].location=(x,y,z);p['r'].rotation_euler=(0,lean,0 if face>0 else PI)
    w=0.6*math.sin(walk) if walk is not None else 0.0
    p['H'][0].rotation_euler=(0,w,0);p['H'][1].rotation_euler=(0,-w,0)
    if arms is None: p['A'][0].rotation_euler=(0,-w*0.8,0);p['A'][1].rotation_euler=(0,w*0.8,0)
    else: p['A'][0].rotation_euler=(0,arms[0],0);p['A'][1].rotation_euler=(0,arms[1],0)
def gone(p): p['r'].location=(0,0,-90)
PP=[mkp(c) for c in ((60,130,200),(230,90,140),(90,170,120),(240,150,60))]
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
CUTS=[0,6.47,16.17,23.41,29.81,41.05,46.87,51.20,55.58,59.66,64.2]
def orb(az,dist,h,tg):
    a=math.radians(az);look((tg[0]+dist*math.sin(a),tg[1]-dist*math.cos(a),tg[2]+h),tg,35)
def mix(a,b,k): return tuple(x+(y-x)*k for x,y in zip(a,b))
WIDE=(4.3,1.5,2.0)
def ridepos(sr):
    if sr<0.5: return (-2.5+sr,0.0,True)
    if sr>15.54: return (11.2+(sr-15.04),5.0,True)
    x,z,_,_=pos(sr-0.5);return (x+0.5,z,False)
def state(t):
    i=max(j for j in range(len(CUTS)-1) if CUTS[j]<=t);lt=t-CUTS[i];u=min(1,lt/(CUTS[i+1]-CUTS[i]))
    L=[];mode='two';riders='cycle';comb=False;sand=None;motor=True;mark=None;sdrop=0.0;bag=False;gro=None
    if i==0:
        k=sm(u,0,0.85);orb(-8+38*k,31-5*k,7-2*k,WIDE)
    elif i==1:
        mode='belt';riders='cust';motor=False;orb(30,26,5,WIDE)
        L=[('Sabuk berjalan',(4.3,0,3.9),(60,64,76),sm(lt,2.6,2.9)*(1-sm(lt,4.6,4.9)))]
    elif i==2:
        mode='naive';riders='none';sdrop=12*(1-sm(lt,0.2,0.9));k=sm(lt,4.2,5.0);orb(30,26-9*k,5-2*k,mix(WIDE,(11.6,1.5,4.2),k))
        L=[('Rantai',(4.6,0,1.2),(60,64,76),sm(lt,2.2,2.5)*(1-sm(lt,4.0,4.3))),('Motor',(13.4,0,2.6),(160,110,30),sm(lt,5.0,5.3))]
    elif i==3:
        mode='naive';riders='jump';orb(18,15,3,(10.6,1.5,5.2))
        L=[('Ikut miring',(10.0,0,3.9),(214,62,40),sm(lt,1.6,1.9)*(1-sm(lt,3.9,4.1)))]
    elif i==4:
        k=sm(lt,7.4,9.4);orb(14+8*k,10+5*k,2+1*k,mix((5.0,0.6,2.7),(10.0,1.5,5.0),k))
        L=[('Roda depan',(4.0,-0.1,1.05),(214,120,30),sm(lt,1.4,1.7)*(1-sm(lt,4.3,4.6))),('Roda belakang',(6.4,-0.1,3.9),(20,130,180),sm(lt,2.2,2.5)*(1-sm(lt,4.3,4.6))),('Selalu datar',(5.0,0,5.6),(30,140,90),sm(lt,5.6,5.9)*(1-sm(lt,7.2,7.4))),('Tangga',(7.2,0,6.2),(60,64,76),sm(lt,8.2,8.5)*(1-sm(lt,9.6,9.8))),('Lantai rata',(10.6,0,7.2),(30,140,90),sm(lt,9.9,10.2))]
    elif i==5:
        s0=13.2+V*lt;mark=int(round((s0-V*t)/SPC))%NS;sx,sz,_,_=pos(V*t+mark*SPC);riders='none'
        orb(16,13,2.5,(min(sx,11.4)+0.3,1.0,sz-0.2))
        L=[('Putar balik',(12.9,0,4.3),(214,120,30),sm(lt,0.8,1.1)*(1-sm(lt,2.6,2.9))),('Terbalik',(sx+0.3,0,sz-1.3),(214,62,40),sm(lt,4.3,4.6))]
    elif i==6:
        riders='none';sand=('stuck',lt);orb(38,10,4.5,(10.3,1.5,5.0))
    elif i==7:
        riders='none';comb=True;sand=('pass',lt);orb(38,10,4.5,(10.3,1.5,5.0))
        L=[('Sisir besi',(10.4,0.2,5.9),(160,110,30),sm(lt,1.0,1.3)*(1-sm(lt,3.6,3.9)))]
    elif i==8:
        riders='you';comb=True;bag=True;orb(30,27,5,(5.0,1.5,2.2))
        L=[('Belanjaan',(-4.6,1.6,2.6),(214,62,40),sm(lt,1.6,1.9))]
    else:
        riders='lr';comb=True;k=u;orb(22+6*k,24-2*k,4,(4.8,1.5,2.8))
    # ---- steps
    belt=mode=='belt';BELT.o.hide_render=not belt;CHAIN.o.hide_render=belt
    two=mode=='two';RAILA.o.hide_render=not two;RAILB.o.hide_render=not two
    for k,st in enumerate(STEPS):
        s=V*t+k*SPC;x,z,tan,_=pos(s);ph=phi2(s) if two else tan-PI/6
        st.o.location=(x,0,z-90 if belt else z+sdrop);st.o.rotation_euler=(0,-ph,0);REARW[k].hide_render=not two
        st.me.materials[0]=mat('c255_214_40',(255,214,40)) if mark==k else mat('c184_190_202',(184,190,202))
    for k,b in enumerate(BM):
        if belt:
            x,z,tan,_=pos(V*t+k*TOT/len(BM));b.location=(x,1.5,z-0.02);b.rotation_euler=(0,-tan,0)
        else: b.location=(0,1.5,-90)
    hide(MOT,not motor)
    for g in SPK:
        g.rotation_euler=(0,V*t/R,0);g.hide_render=belt
        for c in g.children: c.hide_render=belt
    hide(COMB,not comb);COMB.location=(0,0,10*(1-sm(lt,0.2,0.8)) if i==7 else 0)
    hide(BAG,not bag)
    # ---- people
    for p in PP: gone(p)
    for g in GRO: g.location=(0,0,-90)
    if riders=='cycle' or riders=='lr':
        P=24*SPC/V
        for j,p in enumerate(PP):
            if riders=='lr' and j>1: continue
            tj=-(4.0+(j*6)*SPC)/V;tau=(t-tj)%P;sr=V*tau-3.5;y=1.5
            if riders=='lr':
                if j==0: y=2.3
                else: y=0.7;sr=-3.5+(V+1.3)*((lt+2.2)%7.0)
            x,z,fl=ridepos(sr);walking=fl or (riders=='lr' and j==1)
            if riders=='lr' and j==1 and not fl:
                x,z,_,_=pos(sr-0.5);x+=0.5;z=math.floor(z*2+0.5)/2 if 2.5<sr-0.5<12.5 else z
            pose(p,x,y,z,walk=t*9 if walking else None)
            if riders=='lr': L.append((('Berdiri di kiri','Jalan di kanan')[j],(x,y,z+4.3+0.9*j),((20,96,214),(214,120,30))[j],sm(lt,0.6,0.9)))
    elif riders=='cust':
        p=PP[1]
        if lt<4.9: gone(p)
        elif lt<6.3:
            sr=-3.5+(lt-4.9)*6.2;x,z,fl=ridepos(sr) if sr<0.5 else (pos(sr)[0],pos(sr)[1],False);pose(p,x,1.5,z+0.05,walk=t*10 if sr<0.5 else None)
        else:
            q=min(1,(lt-6.3)/1.3);sr=5.2-4.4*q*q;x,z,_,_=pos(sr);pose(p,x,1.5,z+0.05,lean=-0.5,arms=(2.6,-2.6))
        for k,g in enumerate(GRO):
            q=lt-7.7-0.25*k
            if q>0:
                sr=max(0.3-0.6*k,5.0-5.5*q*q*0.8);x,z,_,_=pos(max(sr,0.0)) if sr>=0 else (-2.5+sr,0,0,0);g.location=(x,1.2+0.3*k,z+0.3)
    elif riders=='jump':
        p=PP[0];sr=9.3+V*lt
        if sr<13.75:
            x,z,tan,_=pos(sr-0.5);o=rot((0.5,0.0),tan-PI/6);pose(p,x+o[0],1.5,z+o[1],lean=(PI/6-tan)*0.6,arms=(0.9,-0.9) if tan<0.1 else None)
        else:
            q=min(1,(sr-13.75)/1.3);x0,z0,_,_=pos(13.25);x=x0+0.43+(12.6-x0-0.43)*q;z=z0-0.25+(5.0-z0+0.25)*q+1.3*math.sin(PI*q);pose(p,x,1.5,z,arms=(2.4,-2.4) if q<1 else None,walk=None)
    elif riders=='you':
        pose(PP[0],12.3,1.5,5.0,arms=(2.7,-2.7) if lt<1.6 else (0.2,-0.2),face=-1 if lt>1.6 else 1)
    # sandal
    if sand is None:
        SAND.location=(12.05,1.25,5.0) if riders=='you' else (0,0,-90);SAND.rotation_euler=(0,0,0)
    else:
        kind,q=sand;x=7.6+V*q*0.866 if q<1.25 else None;sx_=7.9+V*q
        sr=10.6+V*q;xs,zs,_,_=pos(sr);xs+=0.5
        if kind=='stuck':
            if xs<10.55: SAND.location=(xs,1.5,zs+0.06);SAND.rotation_euler=(0,0,0)
            else: SAND.location=(10.6+0.04*math.sin(q*40),1.5,5.02);SAND.rotation_euler=(0,0.55+0.12*math.sin(q*31),0.1*math.sin(q*23))
        else:
            if xs<10.2: SAND.location=(xs,1.5,zs+0.06);SAND.rotation_euler=(0,0,0)
            else:
                k=min(1,(xs-10.2)/1.6);SAND.location=(10.2+1.3*k,1.5,5.06+0.08*sm(k,0,0.4));SAND.rotation_euler=(0,-0.12*math.sin(PI*min(1,k*2)),0)
    sc.view_layers[0].update();labs=[]
    for txt,p_,col,al in L:
        if al>0.02:
            v=world_to_camera_view(sc,CAM,Vector(p_));labs.append([txt,v.x,1-v.y,list(col),al])
    return i,labs
if __name__=='__main__':
    a=sys.argv[1:]
    if a[0]=='test':
        for k,t in enumerate([float(x) for x in a[1:]]):
            t0=time.time();i,labs=state(t);sc.render.filepath=f'/home/claude/proj/s28/test_{k}.jpg';bpy.ops.render.render(write_still=True);print('T',t,i,round(time.time()-t0,2),flush=True)
    else:
        FPS=int(a[1]);f0=int(a[2]);f1=int(a[3]);L={}
        for f in range(f0,f1):
            i,labs=state(f/FPS);sc.render.filepath=f'/home/claude/proj/s28/fr/{f:05d}.jpg';bpy.ops.render.render(write_still=True);L[f]=labs
        json.dump(L,open(f'/home/claude/proj/s28/labs_{f0}_{f1}.json','w'))
