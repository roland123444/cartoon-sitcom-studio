"""'The Submarine That Was a Canoe' — all 24 shots, silent frames only.
Our own code + our sets.py + CC0 Poly Haven assets (fetched) + our cast cards.
No third-party kit code/assets, no audio (added locally after download).

Blender 5.3 headless. Frame f -> VO time t=f/24 (speech starts 0.00, no pre-roll).
1534 frames (0..1533) = 63.917 s for 63.90 s audio. Deterministic: every frame
is computed from its absolute frame number, so 20 parts join seamlessly and a
rerun skips existing frames.

Usage: blender -b --python render_submarine.py -- --frames 0-76 --out frames
       [--width 1080 --height 1920 --samples 4] [--list]
Characters are flat cutout cards exactly parallel to camera; acting is
translate/lean/bob/squash (no limb rig / lip-sync in these cards - honest limit).
"""
import bpy, sys, os, math, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sets
from mathutils import Vector, Quaternion

ROOT = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--frames', default='0-1533'); ap.add_argument('--out', default='frames')
ap.add_argument('--width', type=int, default=1080); ap.add_argument('--height', type=int, default=1920)
ap.add_argument('--samples', type=int, default=4); ap.add_argument('--list', action='store_true')
A = ap.parse_args(argv)

# shot, end time (next VO sentence start), set
SHOTS = [
 ('S1',4.68,'01_backyard_day'),('S2',7.10,'03_metal_shop'),('S3',9.08,'01_backyard_day'),
 ('S4',12.12,'01_backyard_day'),('S5',13.90,'01_backyard_day'),('S6',15.10,'01_backyard_day'),
 ('S7',16.96,'04_icecream_shop'),('S8',19.18,'01_backyard_day'),('S9',22.80,'02_backyard_night'),
 ('S10',25.20,'02_backyard_night'),('S11',27.16,'05_underwater_day'),('S12',30.60,'05_underwater_day'),
 ('S13',33.88,'05_underwater_day'),('S14',35.52,'06_florida_coast'),('S15',38.34,'06_florida_coast'),
 ('S16',41.88,'07_coastguard_deck'),('S17',44.08,'07_coastguard_deck'),('S18',46.08,'06_florida_coast'),
 ('S19',48.60,'08_caribbean_sunset'),('S20',52.78,'09_caribbean_dock'),
 ('S21',55.00,'10_deep_underwater'),('S21B',56.94,'03_metal_shop'),  # welder flashback framing
 ('S22',59.08,'10_deep_underwater'),('S23',63.40,'10_deep_underwater'),('S24',99.0,'11_open_water_canoe')]
START = {}
_p = 0.0
for _n,_e,_s in SHOTS: START[_n]=_p; _p=_e
def shot_at(t):
    for n,e,s in SHOTS:
        if t < e: return n,e,s
    return SHOTS[-1]
if A.list:
    for n,e,s in SHOTS: print(n, START[n], min(e,63.917), s)
    sys.exit(0)

def ss(u): u=max(0.0,min(1.0,u)); return u*u*u*(u*(u*6-15)+10)
def lerp(a,b,u): return tuple(a[i]+(b[i]-a[i])*u for i in range(len(a)))
def seg(t,a,b): return ss((t-a)/(b-a)) if b>a else 0.0
def pulse(t,a,b): return math.sin(math.pi*(t-a)/(b-a))**1.5 if a<=t<=b else 0.0
def keys(t,ks):
    if t<=ks[0][0]: return ks[0][1],ks[0][2],ks[0][3]
    for a,b in zip(ks,ks[1:]):
        if t<=b[0]:
            u=ss((t-a[0])/max(1e-6,b[0]-a[0])); return lerp(a[1],b[1],u),lerp(a[2],b[2],u),a[3]+(b[3]-a[3])*u
    return ks[-1][1],ks[-1][2],ks[-1][3]

EXPLICIT = {  # Section 1 cameras, tested on VM (move-land-hold, lands before key word)
 'S1':[(-1.0,(3.1,-4.3,1.85),(0.3,0.8,0.8),35),(0.30,(2.65,-3.55,1.72),(0.35,0.8,0.78),35),
       (2.65,(2.65,-3.35,1.68),(0.95,0.85,0.8),36),(3.55,(3.15,-0.85,1.05),(1.45,1.0,0.42),42),
       (4.68,(3.0,-0.70,1.0),(1.42,1.0,0.42),42)],
 'S2':[(4.68,(6.7,-3.0,2.3),(0.0,0.8,1.12),34),(5.15,(6.25,-2.6,2.22),(-0.2,0.8,1.12),35),
       (7.10,(5.75,-2.25,2.12),(-0.4,0.8,1.10),36)],
 'S21B':[(55.0,(6.7,-3.0,2.3),(0.0,0.8,1.12),34),(56.94,(5.8,-2.3,2.12),(-0.4,0.8,1.10),36)],
 'S3':[(7.10,(-0.1,0.6,1.8),(-1.6,5.3,1.05),35),(7.65,(-0.45,1.7,1.72),(-1.6,5.3,1.05),37),
       (9.08,(-0.65,2.25,1.68),(-1.6,5.3,1.05),38)],
 'S4':[(9.08,(4.0,-5.4,2.05),(0.4,0.8,0.8),33),(10.05,(3.0,-3.5,1.75),(0.7,0.85,0.75),36),
       (12.12,(2.8,-3.15,1.70),(0.75,0.85,0.75),37)],
 'S5':[(12.12,(-2.65,-1.05,0.92),(-1.02,0.55,0.38),44),(12.35,(-2.52,-0.95,0.88),(-1.02,0.55,0.38),45),
       (13.90,(-2.40,-0.85,0.86),(-1.0,0.55,0.38),45)],
 'S6':[(13.90,(2.75,-1.55,1.65),(1.6,0.8,1.12),40),(14.05,(2.45,-1.05,1.58),(1.6,0.8,1.15),44),
       (15.20,(2.35,-0.92,1.56),(1.6,0.8,1.15),45)],
 'S8':[(16.96,(3.0,-3.2,1.8),(0.0,2.6,0.95),35),(19.18,(3.9,-5.0,2.0),(0.0,2.8,0.95),34)],
 'S17':[(41.88,(1.2,-3.4,2.0),(-0.5,-0.6,0.95),38),(42.30,(0.55,-2.35,1.75),(-0.5,-0.6,0.95),44),
        (44.08,(0.42,-2.15,1.70),(-0.5,-0.6,0.95),45)],
 'S22':[(56.94,(2.6,-3.6,2.7),(0.4,-0.4,2.2),40),(57.35,(1.75,-2.15,2.55),(0.4,-0.4,2.3),45),(59.08,(1.65,-2.0,2.52),(0.4,-0.4,2.3),46)],
}
# target, push fraction toward target (negative=pull out), locked?
GENERIC = {
 'S7':((-0.6,0.2,1.05),0.38,False),'S9':((0,0.6,1.0),0.0,True),'S10':((0,0.6,1.0),0.42,False),
 'S11':((0,0,1.6),0.22,False),'S12':((0,0,1.5),0.30,False),'S13':((0,0,1.5),0.58,False),
 'S14':((0,1.5,0.6),-0.18,False),'S15':((0,1.5,0.6),0.18,False),'S16':((-0.6,0.0,1.0),0.40,False),
 'S18':((0.6,0.6,0.5),0.42,False),'S19':((-5,-14,1.2),0.0,True),'S20':((0.4,0.0,1.4),0.16,False),
 'S21':((0,0,2.0),0.25,False),'S23':((0,0,2.0),0.20,False),'S24':((0,0,0.15),0.16,False)}

class Stage:
    def __init__(self, shot, setname):
        self.shot=shot; sets.SETS[setname](); self.S=bpy.context.scene; self.cam=self.S.camera
        self.base_cam=tuple(self.cam.location); self.base_lens=self.cam.data.lens
        self.exposure0=self.S.view_settings.exposure
        r=self.S.render; r.resolution_x,r.resolution_y=A.width,A.height; r.resolution_percentage=100
        r.fps=24; r.image_settings.file_format='PNG'; r.image_settings.color_depth='8'
        r.use_motion_blur=False; r.use_persistent_data=True
        c=self.S.cycles; c.samples=A.samples; c.seed=0; c.use_animated_seed=False
        c.use_adaptive_sampling=False; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
        try: c.denoising_prefilter='FAST'
        except Exception: pass
        c.max_bounces=3; c.diffuse_bounces=1; c.glossy_bounces=1; c.transmission_bounces=1
        c.transparent_max_bounces=2; c.volume_bounces=0; c.caustics_reflective=False
        c.caustics_refractive=False; c.use_fast_gi=True
        if shot in ('S2','S21B','S7'):  # interiors need real bounces
            c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=2; c.use_fast_gi=False
        r.use_simplify=True; c.texture_limit='1024'; r.simplify_subdivision=0
        for o in list(bpy.data.objects):
            n=o.name
            if 'haze' in n.lower() or n.startswith('grass_') or n.startswith('Mote') or n.startswith('Shaft'): o.hide_render=True
            if n.startswith('DirtPatch') or n.startswith('DragMark') or n.startswith('wooden_crate_01') or n.startswith('Toolbox'):
                if setname=='01_backyard_day': o.hide_render=True
            if n.startswith('Sawhorse') and setname=='01_backyard_day': o.location.y+=3.4; o.location.x+=1.2
        # steel, not brown log: de-saturate rust texture on pipe
        for o in bpy.data.objects:
            if o.name.startswith('Pipe_9ft'):
                for m in o.data.materials:
                    if not m or not m.node_tree: continue
                    nt=m.node_tree
                    for nd in list(nt.nodes):
                        if nd.type=='BSDF_PRINCIPLED':
                            bc=nd.inputs['Base Color']
                            if bc.links and not any(x.type=='HUE_SAT' for x in nt.nodes):
                                src=bc.links[0].from_socket; nt.links.remove(bc.links[0])
                                hs=nt.nodes.new('ShaderNodeHueSaturation')
                                hs.inputs['Saturation'].default_value=0.38; hs.inputs['Value'].default_value=1.25
                                nt.links.new(src,hs.inputs['Color']); nt.links.new(hs.outputs['Color'],bc)
                            nd.inputs['Metallic'].default_value=0.55; nd.inputs['Roughness'].default_value=0.45
        if shot=='S18':
            for o in bpy.data.objects:
                if o.name.startswith('Boat') or o.name.startswith('Sign_COAST'): o.hide_render=True
            sets.build_canoe(loc=(1.7,-1.1,0.05), rot_z=math.radians(20))
        self.base={o.name:Vector(o.location) for o in bpy.data.objects}
        self.base_rot={o.name:tuple(o.rotation_euler) for o in bpy.data.objects}
        self.cards={}
        for o in list(bpy.data.objects):
            if o.name.startswith('Card_'):
                o.rotation_mode='QUATERNION'
                key=('karl' if 'karl' in o.name else 'kevin_welder' if 'kevin_welder' in o.name
                     else 'martin_officer' if 'martin' in o.name else o.name)
                self.cards[key]=(o,bpy.data.objects.get('CardShadow'),o.dimensions.y)
        add={'S3':[('victoria',1.68),('kevin',1.78)],'S7':[('maya',1.72)],
             'S8':[('martin',1.85),('maya',1.72)],'S16':[('victoria_officer',1.70),('karl_teen',1.55)],
             'S17':[('victoria_officer',1.70)],'S18':[('kevin',1.78)],
             'S20':[('alex',1.80),('maya',1.72),('kevin',1.78)],'S21B':[('karl_teen',1.55)],
             'S22':[('alex',1.80)]}.get(shot,[])
        for name,h in add: self.cards[name]=self.make_card(name,h)
        if 'karl_teen' in self.cards and 'karl' not in self.cards: self.cards['karl']=self.cards['karl_teen']
        print('SHADOW_CHECK',shot,sets.one_shadow_check(),flush=True)

    def make_card(self,name,height):
        png=os.path.join(ROOT,'cards',name+'.png'); img=bpy.data.images.load(png); w,h=img.size
        bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,height/2))
        o=bpy.context.active_object; o.name='Card_'+name; o.dimensions=(height*w/h,height,0)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        m=bpy.data.materials.new(name+'Mat'); m.use_nodes=True; nt=m.node_tree
        b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=0.7
        try: b.inputs['Specular IOR Level'].default_value=0.1
        except Exception: pass
        tn=nt.nodes.new('ShaderNodeTexImage'); tn.image=img
        nt.links.new(tn.outputs['Color'],b.inputs['Base Color']); nt.links.new(tn.outputs['Alpha'],b.inputs['Alpha'])
        try: m.surface_render_method='DITHERED'
        except Exception: pass
        o.data.materials.append(m); o.rotation_mode='QUATERNION'
        bpy.ops.mesh.primitive_circle_add(vertices=24,radius=0.42,location=(0,0,0.012))
        sh=bpy.context.active_object; sh.name=name+'_shadow'; sh.scale=(1.0,0.55,1.0)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        sm=bpy.data.materials.new(name+'Sh'); sm.use_nodes=True; sb=sm.node_tree.nodes['Principled BSDF']
        sb.inputs['Base Color'].default_value=(0.05,0.04,0.08,1); sb.inputs['Alpha'].default_value=0.35
        try: sm.surface_render_method='DITHERED'
        except Exception: pass
        sh.data.materials.append(sm); return o,sh,height

    def place(self,name,x,y,z=0.0,lean=0.0,bob=0.0,squash=1.0,hide=False):
        if name not in self.cards: return
        o,sh,h=self.cards[name]; o.hide_render=hide
        if sh: sh.hide_render=hide
        if hide: return
        o.location=(x,y,z+h*squash/2+bob); o.scale=(1.0,squash,1.0)
        o.rotation_quaternion=self.cam.rotation_quaternion @ Quaternion((0,0,1),lean)
        if sh: sh.location=(x,y,z+0.012)
    def move(self,prefixes,dx=0.0,dy=0.0,dz=0.0,hide=None):
        for o in bpy.data.objects:
            if any(o.name.startswith(p) for p in prefixes) and o.name in self.base:
                b=self.base[o.name]; o.location=(b.x+dx,b.y+dy,b.z+dz)
                if hide is not None: o.hide_render=hide
    def water_life(self,t):
        for o in bpy.data.objects:
            if o.name.startswith('Bubble'):
                b=self.base[o.name]; i=int(o.name[6:] or 0)
                o.location=(b.x+0.05*math.sin(t*2+i),b.y,b.z+((t*0.35+i*0.23)%1.2))
            if o.name.startswith(('FishBody','FishTail')):
                b=self.base[o.name]; i=int(o.name[-1])
                o.location=(b.x+1.6*math.sin(t*0.35+i*1.7),b.y,b.z+0.12*math.sin(t*1.4+i))

    def animate(self,t):
        shot=self.shot; st=START[shot]; en=dict((n,e) for n,e,s in SHOTS)[shot]
        locked=False
        if shot in EXPLICIT: loc,look,lens=keys(t,EXPLICIT[shot])
        else:
            target,push,locked=GENERIC[shot]
            end=lerp(self.base_cam,target,push) if push>=0 else lerp(self.base_cam,target,push)
            ks=[(st,self.base_cam,target,self.base_lens),
                (st+min(0.9,(en-st)*0.45),lerp(self.base_cam,end,0.82),target,self.base_lens+3),
                (en,end,target,self.base_lens+4)]
            loc,look,lens=(self.base_cam,target,self.base_lens) if locked else keys(t,ks)
        if not locked:  # micro-drift: holds never frozen
            loc=(loc[0]+0.012*math.sin(t*1.7),loc[1]+0.010*math.sin(t*1.3+1),loc[2]+0.006*math.sin(t*2.1))
        self.cam.location=loc; self.cam.data.lens=lens; self.cam.rotation_mode='QUATERNION'
        self.cam.rotation_quaternion=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y')
        br=0.008*math.sin(t*2*math.pi/2.6); u=seg(t,st,en)
        pipe=('Pipe_9ft','PipeEnd')
        if shot=='S1':
            drag=seg(t,-1.0,1.66); dx=-0.38+0.55*drag
            step=abs(math.sin(math.pi*max(0.0,t+1.0)/0.5)) if t<1.66 else 0.0
            self.move(pipe,dx=dx,dz=0.008*math.sin(t*18) if t<1.66 else 0)
            back=seg(t,2.65,3.55); pat=0.05*pulse(t,3.75,4.05)+0.05*pulse(t,4.15,4.45)
            self.place('karl',1.62+dx+0.35*back,0.72+0.55*back,
                       lean=-0.16*(1-seg(t,1.66,2.2))+0.03*math.sin(t*2.4)-0.4*pat,
                       bob=0.025*step+br-pat,squash=1-0.3*pat)
        elif shot in ('S2','S21B'):
            a=4.85 if shot=='S2' else 55.15; slide=seg(t,a,a+1.15)
            self.move(pipe,dy=-0.30+0.42*slide)
            shr=0.04*pulse(t,a+1.5,a+2.1)
            self.place('kevin_welder',-2.5+0.25*slide,-0.05,lean=0.06*math.sin(t*2)-0.08*pulse(t,a,a+0.75),
                       bob=br+shr,squash=1+0.4*shr)
            if shot=='S21B': self.place('karl',-1.55,-0.75,lean=0.08*math.sin(t*3),bob=br+0.03*pulse(t,55.4,56.2))
        elif shot=='S3':
            self.move(pipe,hide=True); self.place('karl',0,0,hide=True)
            tilt=0.11*pulse(t,7.55,8.25); lk=seg(t,8.25,8.55)-seg(t,8.75,9.05)
            self.place('victoria',-2.15+0.10*lk,5.25,lean=tilt+0.07*lk+0.02*math.sin(t*2.2),bob=br+0.035*pulse(t,8.45,8.85))
            self.place('kevin',-1.05-0.10*lk,5.25,lean=tilt-0.07*lk+0.02*math.sin(t*2.2+1.3),bob=0.008*math.sin(t*2.2+1))
        elif shot=='S4':
            ant=seg(t,9.7,10.2); shv=seg(t,10.2,10.75); stm=pulse(t,10.75,11.45); rec=seg(t,11.45,12.0)
            self.place('karl',2.05-0.12*ant-0.30*shv-0.22*stm+0.18*rec,0.85,
                       lean=0.10*ant+0.22*shv*(1-rec)+0.18*stm+0.02*math.sin(t*2.4),
                       bob=br-0.06*stm+0.02*pulse(t,10.2,10.75),squash=1-0.05*stm)
        elif shot=='S5': self.place('karl',0,0,hide=True)
        elif shot=='S6':
            self.place('karl',1.6,0.8,lean=0.025*math.sin(t*1.9),bob=br+0.012*seg(t,13.9,14.3),
                       squash=1-0.012*pulse(t,14.35,14.55))
        elif shot=='S7':
            scoop=pulse(t,15.65,16.25)
            self.place('karl',-0.35+0.25*seg(t,15.1,16.2),-1.35,lean=0.14*scoop+0.03*math.sin(t*2.4),
                       bob=br+0.05*scoop)
            self.place('maya',1.9,0.2,lean=0.03*math.sin(t*2.0+1),bob=0.008*math.sin(t*2.4+2))
        elif shot=='S8':
            dx=-0.5+0.8*u; self.move(pipe,dx=dx,dy=-0.6+0.8*u)
            self.place('karl',1.5+dx,0.4+0.8*u,lean=-0.15+0.03*math.sin(t*2.4),
                       bob=br+0.025*abs(math.sin(math.pi*t/0.5)))
            lk=pulse(t,17.4,18.3)
            self.place('martin',-1.35,3.7,lean=0.07*lk+0.02*math.sin(t*2),bob=br)
            self.place('maya',-0.35,3.7,lean=-0.07*lk+0.10*pulse(t,18.0,18.8),bob=0.008*math.sin(t*2.3+1)+0.03*pulse(t,18.0,18.8))
        elif shot in ('S9','S10'):
            glow=bpy.data.objects.get('WeldGlow')
            if shot=='S9':  # locked camera; light cycles + Karl works around sub + weld flicker
                self.S.view_settings.exposure=self.exposure0+0.45*math.sin((t-st)*2*math.pi/1.2)
                if glow: glow.data.energy=25+70*abs(math.sin(t*17.0))
                self.place('karl',-1.2+2.6*(0.5+0.5*math.sin((t-st)*1.8)),-0.35,
                           lean=0.16*math.sin(t*3.2),bob=br+0.04*abs(math.sin(t*6.0)))
            else:
                if glow: glow.data.energy=18+10*math.sin(t*3)
                x=(-1.4+1.3*seg(t,23.3,23.9)+1.2*seg(t,24.15,24.7))
                self.place('karl',x,-0.35,lean=0.13*(pulse(t,22.9,23.5)+pulse(t,23.7,24.3)+pulse(t,24.6,25.15)),
                           bob=br+0.03*abs(math.sin(t*5.0)))
        elif shot in ('S11','S12','S13','S21','S22','S23'):
            self.water_life(t); sub=bpy.data.objects.get('CBUG'); b=self.base['CBUG']
            if shot=='S11': dz=0.45-1.0*seg(t,25.2,26.3)+0.75*seg(t,26.38,27.1); dx=0.3*u
            elif shot=='S12': dz=0.35-0.85*u; dx=-0.9+1.7*u
            elif shot=='S13': dz=0.1*math.sin(t*1.6); dx=0.15*math.sin(t*0.8)
            elif shot=='S21': dz=0.5-0.95*u; dx=-0.5+0.9*u
            elif shot=='S23': dz=0.35-0.8*u; dx=-0.8+1.5*u
            else: dz=0.06*math.sin(t*1.5); dx=0.0
            if sub: sub.location=(b.x+dx,b.y,b.z+dz)
            pp=bpy.data.objects.get('PaperPlane')
            if pp:
                pp.hide_render = shot!='S12'
                if shot=='S12':
                    v=seg(t,27.7,30.2); pp.location=(-2.6+5.4*v,-1.3,2.5-1.1*v+0.15*math.sin(t*3)); pp.scale=(1.15,1.15,1.15)
                    pp.rotation_euler=(0,0,0.3*math.sin(t*2.5))
            if shot=='S22':
                self.place('alex',0.4,-0.4,z=1.05,lean=0.06*pulse(t,57.4,58.0)+0.02*math.sin(t*1.9),
                           bob=0.02*math.sin(t*1.6))
        elif shot in ('S14','S15','S18'):
            self.move(('CBUG',),dz=0.07*math.sin(t*1.8))
            for o in bpy.data.objects:  # boats bob together per boat suffix
                if o.name.startswith(('Boat','Sign_COAST')) and o.name in self.base:
                    bb=self.base[o.name]; ph=2.0 if o.name.endswith('.001') else 4.0 if o.name.endswith('.002') else 0.0
                    close=0.35*u if shot=='S15' else 0.0
                    o.location=(bb.x*(1-0.10*close),bb.y-0.25*close,bb.z+0.06*math.sin(t*1.7+ph))
            if shot=='S18':
                self.move(('Canoe',),dz=0.06*math.sin(t*1.8+1.2))
                self.place('kevin',1.7,-1.1,z=0.12+0.06*math.sin(t*1.8+1.2),
                           lean=0.12*pulse(t,44.7,45.6),bob=0.03*pulse(t,44.7,45.6))
        elif shot=='S16':
            flip=sum(pulse(t,a,a+0.42) for a in (39.7,40.25,40.8))
            pg=bpy.data.objects.get('BookPageR')
            if pg: b=self.base['BookPageR']; pg.location=(b.x-0.18*flip,b.y,b.z+0.20*flip); pg.rotation_euler=(0,-1.1*flip,0)
            self.place('martin_officer',-1.35,0.35,z=0.30,lean=0.10*flip+0.02*math.sin(t*2),bob=br)
            self.place('victoria_officer',-2.35,1.1,z=0.30,lean=0.03*math.sin(t*2.1+1),bob=0.008*math.sin(t*2.2)+0.035*pulse(t,41.1,41.7))
            self.place('karl',-0.25,1.15,z=0.30,lean=0.03*math.sin(t*1.8),bob=br)
        elif shot=='S17':
            tap=pulse(t,42.5,43.1)+pulse(t,43.3,43.8)
            pg=bpy.data.objects.get('BookPageR')
            if pg: b=self.base['BookPageR']; pg.location=(b.x,b.y,b.z+0.015*tap)
            self.place('martin_officer',-1.35,0.35,z=0.30,lean=0.08*tap,bob=br)
            self.place('victoria_officer',-2.35,1.1,z=0.30,lean=0.03*math.sin(t*2.1),bob=0.008*math.sin(t*2.2))
        elif shot=='S19':  # locked camera; boat crosses, light warms
            self.move(('Boat',),dx=-2.5+4.5*u,dz=0.06*math.sin(t*1.7))
            self.S.view_settings.exposure=self.exposure0+0.25*math.sin((t-st)*2.2)
        elif shot=='S20':
            self.place('karl',0,0,hide=True)
            self.place('alex',-0.2,-1.7,z=0.99,lean=0.08*pulse(t,49.5,50.4)+0.02*math.sin(t*2),bob=br)
            climb=seg(t,51.0,52.3)
            self.place('maya',0.65-0.35*climb,-2.3+2.2*climb,z=0.99+0.75*pulse(t,51.0,51.9)-0.85*seg(t,51.8,52.6),
                       lean=0.12*climb,bob=0.008*math.sin(t*2.3))
            self.place('kevin',2.0,-0.7,z=0.99,lean=0.03*math.sin(t*2.1+2),bob=0.008*math.sin(t*2.4+1)+0.04*pulse(t,51.8,52.6))
            self.move(('CBUG',),dz=0.02*math.sin(t*1.6))
        elif shot=='S24':
            self.move(('Canoe',),dz=0.07*math.sin(t*1.9),dx=0.10*math.sin(t*0.7))
            for i in range(3):
                o=bpy.data.objects.get(f'Ripple{i}')
                if o: s=1+0.06*math.sin(t*1.9-i); o.scale=(s,s,1)

_fs=[]
for _p in A.frames.split(','):
    _a,_b=(_p.split('-')+[_p])[:2]; _fs+=list(range(int(_a),int(_b)+1))
os.makedirs(A.out,exist_ok=True); stage=None; cur=None
for f in _fs:
    path=os.path.join(A.out,f'f{f:04d}.png')
    if os.path.exists(path) and os.path.getsize(path)>1000: continue
    t=f/24.0; n,e,s=shot_at(t)
    if n!=cur: stage=Stage(n,s); cur=n
    stage.animate(t); stage.S.render.filepath=path
    t0=time.time(); bpy.ops.render.render(write_still=True)
    print(f'FRAME {n} {f} t={t:.3f} {time.time()-t0:.1f}s',flush=True)
print('DONE',A.frames)
