import sys
N=sys.argv[1]
src=open('../s23/wc.py').read();es=open('../s28/es.py').read()
head=src[:src.index("# ---- room")]
tail_render=src[src.index("# ---- render"):src.index("CUTS=[")]
main=src[src.index("if __name__=='__main__':"):].replace('/s23/','/s%s/'%N).replace("bpy.ops.render.render(write_still=True);L[f]=labs","(None if os.path.exists(sc.render.filepath) and os.path.getsize(sc.render.filepath)>2000 else bpy.ops.render.render(write_still=True));L[f]=labs")
mkp=es[es.index("def mkp(col"):es.index("PP=[mkp(c)")]
pre=r'''
PI=math.pi
WHITE=mat('white',(250,250,250));DARKM=mat('dark',(50,54,64));WOOD=mat('wood',(150,100,60));WOOD2=mat('wood2',(196,150,104));GRAY=mat('gray',(150,154,164))
def ycyl(loc,r,h,m,parent=None): return cyl(loc,r,h,m,rot=(PI/2,0,0),parent=parent)
def xcyl(loc,r,h,m,parent=None): return cyl(loc,r,h,m,rot=(0,PI/2,0),parent=parent)
'''+mkp
open('sc.py','w').write(head+pre+open('body.txt').read()+tail_render+open('state.txt').read()+main)
