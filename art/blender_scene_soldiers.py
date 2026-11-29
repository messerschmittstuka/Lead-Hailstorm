import bpy, math, random, traceback
from math import radians
from mathutils import Vector, noise
MODE=globals().get('MODE','day')
random.seed(7 if MODE=='day' else 12)
ROOT='/Users/justinho/Documents/GitHub/Lead-Hailstorm/'
RESF=1.0; SAMP=40
OUT=ROOT+'art/blender_%s.png'%MODE
NIGHT=(MODE=='night')
sc=bpy.data.scenes.new('S_'+MODE); bpy.context.window.scene=sc
def hf(x,y):
    far=min(1,max(0,(y-45)/70)); far=far*far*(3-2*far)
    h=0.35*noise.noise(Vector((x/9,y/9,0)))+0.12*noise.noise(Vector((x/2.5,y/2.5,3)))
    h+=far*(14+10*noise.noise(Vector((x/70,y/70,9))))
    h+=2.5*max(0,noise.noise(Vector((x/55+4,y/55,1))))*min(1,max(0,(y-20)/40))
    return h
def mk_terrain(name,sx,sy,nx,ny,cx,cy,mat):
    me=bpy.data.meshes.new(name); vs=[];fs=[]
    for j in range(ny+1):
        for i in range(nx+1):
            x=cx+(i/nx-0.5)*sx; y=cy+(j/ny-0.5)*sy; vs.append((x,y,hf(x,y)))
    for j in range(ny):
        for i in range(nx):
            a=j*(nx+1)+i; fs.append((a,a+1,a+nx+2,a+nx+1))
    me.from_pydata(vs,[],fs); me.update()
    for p in me.polygons: p.use_smooth=True
    ob=bpy.data.objects.new(name,me); sc.collection.objects.link(ob); ob.data.materials.append(mat); return ob
def pm(name,col,rough=0.8,emit=None,estr=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(col[0],col[1],col[2],1); b.inputs['Roughness'].default_value=rough
    if emit:
        b.inputs['Emission Color'].default_value=(emit[0],emit[1],emit[2],1); b.inputs['Emission Strength'].default_value=estr
    return m
def mat_ground():
    m=bpy.data.materials.new('Ground'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); bs=nt.nodes.new('ShaderNodeBsdfPrincipled')
    n1=nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=0.6; n1.inputs['Detail'].default_value=6
    cr=nt.nodes.new('ShaderNodeValToRGB'); tc=nt.nodes.new('ShaderNodeTexCoord')
    cr.color_ramp.elements[0].color=(0.04,0.10,0.02,1) if not NIGHT else (0.03,0.06,0.04,1)
    cr.color_ramp.elements[1].color=(0.26,0.36,0.08,1) if not NIGHT else (0.10,0.16,0.10,1)
    cr.color_ramp.elements[0].position=0.3; cr.color_ramp.elements[1].position=0.75
    nt.links.new(tc.outputs['Object'],n1.inputs['Vector']); nt.links.new(n1.outputs['Fac'],cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'],bs.inputs['Base Color']); bs.inputs['Roughness'].default_value=0.95
    nt.links.new(bs.outputs['BSDF'],out.inputs['Surface']); return m
def mat_blade():
    m=bpy.data.materials.new('Blade'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); bs=nt.nodes.new('ShaderNodeBsdfPrincipled')
    tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); cr=nt.nodes.new('ShaderNodeValToRGB')
    if NIGHT: cr.color_ramp.elements[0].color=(0.02,0.05,0.03,1); cr.color_ramp.elements[1].color=(0.20,0.30,0.16,1)
    else: cr.color_ramp.elements[0].color=(0.04,0.10,0.02,1); cr.color_ramp.elements[1].color=(0.48,0.58,0.14,1)
    nt.links.new(tc.outputs['Generated'],sp.inputs['Vector']); nt.links.new(sp.outputs['Z'],cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'],bs.inputs['Base Color']); bs.inputs['Roughness'].default_value=0.7
    nt.links.new(bs.outputs['BSDF'],out.inputs['Surface']); return m
def tuft(name,h):
    me=bpy.data.meshes.new(name); vs=[];fs=[]
    for k in range(5):
        a=radians(k*36+random.uniform(-10,10)); lean=random.uniform(0.05,0.18); hh=h*random.uniform(0.7,1.2)
        dx,dy=math.cos(a),math.sin(a); w=0.012; b=len(vs)
        vs+=[(-dy*w,dx*w,0),(dy*w,-dx*w,0),(dx*lean,dy*lean,hh)]; fs.append((b,b+1,b+2))
    me.from_pydata(vs,[],fs); me.update(); me.materials.append(mat_blade())
    ob=bpy.data.objects.new(name,me); sc.collection.objects.link(ob); ob.hide_render=True; ob.hide_viewport=True; return ob
# ---------------- world
w=bpy.data.worlds.new('W_'+MODE); w.use_nodes=True; sc.world=w; nt=w.node_tree; nt.nodes.clear()
bg=nt.nodes.new('ShaderNodeBackground'); wo=nt.nodes.new('ShaderNodeOutputWorld')
tcw=nt.nodes.new('ShaderNodeTexCoord'); spz=nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(tcw.outputs['Object'],spz.inputs['Vector'])
if not NIGHT:
    sk=nt.nodes.new('ShaderNodeTexSky')
    for st in ('MULTIPLE_SCATTERING','NISHITA','SINGLE_SCATTERING'):
        try: sk.sky_type=st; break
        except Exception: pass
    sk.sun_elevation=radians(34); sk.sun_rotation=radians(200)
    try: sk.sun_disc=False
    except Exception: pass
    nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=3.2; nz.inputs['Detail'].default_value=9; nz.inputs['Roughness'].default_value=0.62
    cr1=nt.nodes.new('ShaderNodeValToRGB'); cr1.color_ramp.elements[0].position=0.47; cr1.color_ramp.elements[1].position=0.72
    cr2=nt.nodes.new('ShaderNodeValToRGB'); cr2.color_ramp.elements[0].position=0.06; cr2.color_ramp.elements[1].position=0.32
    mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'
    mxc=nt.nodes.new('ShaderNodeMixRGB'); mxc.inputs['Color2'].default_value=(1.6,1.58,1.5,1)
    nt.links.new(tcw.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],cr1.inputs['Fac']); nt.links.new(spz.outputs['Z'],cr2.inputs['Fac'])
    nt.links.new(cr1.outputs['Color'],mu.inputs[0]); nt.links.new(cr2.outputs['Color'],mu.inputs[1])
    nt.links.new(mu.outputs[0],mxc.inputs['Fac']); nt.links.new(sk.outputs[0],mxc.inputs['Color1']); nt.links.new(mxc.outputs[0],bg.inputs['Color'])
    bg.inputs['Strength'].default_value=0.7
else:
    gr=nt.nodes.new('ShaderNodeValToRGB'); gr.color_ramp.elements[0].position=0.0; gr.color_ramp.elements[1].position=0.6
    gr.color_ramp.elements[0].color=(0.06,0.11,0.24,1); gr.color_ramp.elements[1].color=(0.008,0.016,0.06,1)
    nt.links.new(spz.outputs['Z'],gr.inputs['Fac'])
    st=nt.nodes.new('ShaderNodeTexVoronoi'); st.inputs['Scale'].default_value=260; st.feature='F1'
    sr=nt.nodes.new('ShaderNodeValToRGB'); sr.color_ramp.elements[0].position=0.0; sr.color_ramp.elements[1].position=0.04
    sr.color_ramp.elements[0].color=(1,1,1,1); sr.color_ramp.elements[1].color=(0,0,0,1)
    nt.links.new(tcw.outputs['Object'],st.inputs['Vector']); nt.links.new(st.outputs['Distance'],sr.inputs['Fac'])
    hz=nt.nodes.new('ShaderNodeValToRGB'); hz.color_ramp.elements[0].position=0.12; hz.color_ramp.elements[1].position=0.4
    nt.links.new(spz.outputs['Z'],hz.inputs['Fac'])
    smu=nt.nodes.new('ShaderNodeMixRGB'); smu.blend_type='MULTIPLY'; smu.inputs['Fac'].default_value=1.0
    sx8=nt.nodes.new('ShaderNodeMixRGB'); sx8.blend_type='MULTIPLY'; sx8.inputs['Fac'].default_value=1.0; sx8.inputs['Color2'].default_value=(14,14,14,1)
    nt.links.new(sr.outputs['Color'],sx8.inputs['Color1']); nt.links.new(sx8.outputs['Color'],smu.inputs['Color1']); nt.links.new(hz.outputs['Color'],smu.inputs['Color2'])
    ad=nt.nodes.new('ShaderNodeMixRGB'); ad.blend_type='ADD'; ad.inputs['Fac'].default_value=1.0
    nt.links.new(gr.outputs['Color'],ad.inputs['Color1']); nt.links.new(smu.outputs['Color'],ad.inputs['Color2'])
    nt.links.new(ad.outputs['Color'],bg.inputs['Color']); bg.inputs['Strength'].default_value=0.35
nt.links.new(bg.outputs[0],wo.inputs['Surface'])
# ---------------- terrain + grass
gm=mat_ground()
ter=mk_terrain('Terrain',400,300,220,170,0,100,gm)
emit=mk_terrain('GrassEmit',60,70,60,70,0,22,gm); emit.show_instancer_for_render=False
t1=tuft('tuftA',0.38); t2=tuft('tuftB',0.22)
for nm,ob,cnt in (('gA',t1,70000),('gB',t2,50000)):
    emit.modifiers.new(nm,'PARTICLE_SYSTEM'); ps=emit.particle_systems[-1]; stt=ps.settings
    stt.type='EMITTER'; stt.count=cnt; stt.frame_start=1; stt.frame_end=1; stt.lifetime=500; stt.emit_from='FACE'
    stt.physics_type='NO'; stt.render_type='OBJECT'; stt.instance_object=ob
    stt.particle_size=1.0; stt.size_random=0.5; stt.use_rotations=True; stt.rotation_mode='NONE'; stt.phase_factor_random=2.0
    stt.display_percentage=2
# ---------------- light
ld=bpy.data.lights.new('Sun','SUN')
if NIGHT: ld.energy=2.6; ld.color=(0.5,0.62,1.0); ld.angle=radians(2)
else: ld.energy=3.2; ld.color=(1.0,0.9,0.76); ld.angle=radians(1.2)
lo=bpy.data.objects.new('Sun',ld); sc.collection.objects.link(lo)
lo.rotation_euler=(radians(-62),0,radians(-28)) if not NIGHT else (radians(62),0,radians(-30))
# ---------------- blocky Roblox-style soldiers (matches the game: 1 stud = 0.346 m)
ST=0.346
SKIN=[(0.89,0.60,0.36),(0.75,0.45,0.26),(0.58,0.31,0.15),(0.40,0.20,0.10),(0.91,0.65,0.42)]
SIDES={'soviet':dict(uni=(0.19,0.17,0.07),pants=(0.16,0.14,0.06),helm=(0.085,0.105,0.05),boots=(0.02,0.012,0.008)),
       'german':dict(uni=(0.09,0.11,0.07),pants=(0.105,0.11,0.09),helm=(0.07,0.085,0.07),boots=(0.012,0.011,0.01))}
def box(name,w_,h_,d_,loc,mat,parent=None,rot=(0,0,0),bev=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.active_object; o.name=name
    o.scale=(w_,d_,h_) if False else (w_,d_,h_); o.rotation_euler=rot
    o.data.materials.append(mat)
    bm=o.modifiers.new('b','BEVEL'); bm.width=bev; bm.segments=2
    for c in list(o.users_collection): c.objects.unlink(o)
    sc.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def make_soldier(side,x,y,yaw,pose):
    S=SIDES[side]; z0=hf(x,y)
    root=bpy.data.objects.new('sol',None); sc.collection.objects.link(root); root.location=(x,y,z0); root.rotation_euler=(0,0,radians(yaw))
    mu=pm('u',S['uni'],0.9); mp=pm('p',S['pants'],0.9); mb=pm('b',S['boots'],0.6); mh=pm('h',S['helm'],0.55)
    mk=pm('sk',random.choice(SKIN),0.7); mbk=pm('blk',(0.01,0.01,0.01),0.5); ml=pm('lea',(0.10,0.06,0.03),0.7)
    mw=pm('wood',(0.14,0.07,0.03),0.55); mm=pm('met',(0.03,0.03,0.035),0.35)
    LEG=ST*2.0
    sw=radians(random.choice([-24,24])) if pose!='stand' else 0
    # legs (hip pivot at z=LEG)
    for sg,ang in ((-1,sw),(1,-sw)):
        pv=bpy.data.objects.new('hip',None); sc.collection.objects.link(pv); pv.parent=root; pv.location=(sg*ST*0.52,0,LEG); pv.rotation_euler=(ang,0,0)
        box('leg',ST*0.98,LEG*0.8,ST*0.98,(0,0,-LEG*0.4),mp,pv)
        box('boot',ST*1.02,LEG*0.3,ST*1.12,(0,-0.01,-LEG*0.85),mb,pv)
    # torso
    TH=ST*2.0
    box('torso',ST*2.0,TH,ST*1.0,(0,0,LEG+TH/2),mu,root,bev=0.035)
    box('belt',ST*2.04,0.07,ST*1.04,(0,0,LEG+0.06),ml,root,bev=0.015)
    box('buckle',0.08,0.07,0.02,(0,-ST*0.53,LEG+0.06),pm('br',(0.5,0.4,0.1),0.4),root,bev=0.008)
    for px in (-0.24,-0.1,0.1,0.24):
        box('pouch',0.095,0.12,0.075,(px,-ST*0.58,LEG+0.17),ml,root,bev=0.02)
    # head
    hz=LEG+TH+ST*0.62
    hd=box('head',ST*1.18,ST*1.18,ST*1.18,(0,0,hz),mk,root,bev=0.09)
    for ex in (-0.07,0.07):
        box('eye',0.034,0.075,0.012,(ex,-ST*0.6,hz+0.03),mbk,root,bev=0.004)
    box('mouth',0.13,0.018,0.012,(0,-ST*0.6,hz-0.07),mbk,root,bev=0.004)
    # helmet (upper half-sphere, sits above the eyes)
    import bmesh
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.235,location=(0,0.0,hz+0.075),segments=28,ring_count=14); h=bpy.context.active_object
    bm_=bmesh.new(); bm_.from_mesh(h.data)
    bmesh.ops.delete(bm_,geom=[v for v in bm_.verts if v.co.z<0.0],context='VERTS')
    bm_.to_mesh(h.data); bm_.free()
    h.scale=(1.0,1.1,0.9 if side=='soviet' else 0.85); h.data.materials.append(mh)
    for p in h.data.polygons: p.use_smooth=True
    for c in list(h.users_collection): c.objects.unlink(h)
    sc.collection.objects.link(h); h.parent=root
    if side=='german':
        box('rim',ST*1.5,0.03,ST*1.55,(0,-0.02,hz+0.07),mh,root,bev=0.012)
    # arms: rifle held forward
    AL=ST*2.0
    sy=LEG+TH-0.03
    rifle_tilt=radians(-8)
    if pose=='stand':
        angs=((radians(-8),0),(radians(8),0))
    else:
        angs=((radians(-78),radians(14)),(radians(-62),radians(-10)))
    for k,sg in enumerate((-1,1)):
        pv=bpy.data.objects.new('sh',None); sc.collection.objects.link(pv); pv.parent=root
        pv.location=(sg*(ST*1.5+0.01),0,sy); pv.rotation_euler=(angs[k][0],0,angs[k][1])
        box('arm',ST*0.98,AL*0.9,ST*0.98,(0,0,-AL*0.43),mu,pv)
        box('hand',ST*0.7,0.1,ST*0.7,(0,0,-AL*0.9),mk,pv,bev=0.03)
    # rifle
    if pose!='stand':
        rv=bpy.data.objects.new('rf',None); sc.collection.objects.link(rv); rv.parent=root; rv.location=(0.12,-0.45,LEG+TH*0.85); rv.rotation_euler=(radians(8),0,radians(-4))
        box('stock',0.05,0.05,0.38,(0,0.30,-0.02),mw,rv,bev=0.01).rotation_euler=(0,0,0)
        rb=box('barrel',0.03,0.03,0.7,(0,-0.14,0.0),mm,rv,bev=0.006)
        rb.scale=(0.035,0.9,0.035)
    for o in list(root.children_recursive):
        if o.type=='MESH':
            for p in o.data.polygons: p.use_smooth=True
    return root
spots=[(-4.8,7.0,'german',-45,'aim'),(-0.8,5.2,'soviet',-55,'aim'),(3.2,8.6,'soviet',-35,'aim'),(-2.4,12.5,'german',-50,'aim'),
       (5.4,15.0,'soviet',-40,'aim'),(1.0,18.5,'german',-45,'aim'),(-6.0,16.5,'soviet',-60,'aim'),(8.0,21.0,'german',-30,'aim'),
       (-8.5,11.0,'soviet',-80,'aim'),(7.5,10.5,'german',-38,'aim')]
# soldiers face the camera-right: yaw rotates the -Y facing; mix of 3/4 views
for (x,y,side,yaw,pose) in spots:
    try: make_soldier(side,x,y,yaw,pose)
    except Exception as e: print('SOLDIER FAIL',e); traceback.print_exc()
# ---------------- night extras: moon + campfire (warm glow, no explosion)
if NIGHT:
    mn=bpy.data.objects.new('Moon',None)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=9,location=(-38,230,42)); m=bpy.context.active_object; m.name='MoonSphere'
    m.data.materials.append(pm('moon',(1,1,1),1,emit=(0.85,0.92,1.0),estr=4))
    m.users_collection[0].objects.unlink(m); sc.collection.objects.link(m)
    fx,fy=1.4,6.5
    fz=hf(fx,fy)
    fm=pm('flame',(1,0.4,0.05),1,emit=(1.0,0.45,0.08),estr=14)
    for i,(ox,oy,h_,r_) in enumerate([(0,0,0.38,0.11),(0.07,0.03,0.26,0.08),(-0.06,-0.04,0.22,0.07)]):
        bpy.ops.mesh.primitive_cone_add(radius1=r_,depth=h_,location=(fx+ox,fy+oy,fz+0.12+h_/2)); c=bpy.context.active_object
        c.data.materials.append(fm); c.users_collection[0].objects.unlink(c); sc.collection.objects.link(c)
    for i in range(6):
        a=radians(i*60)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.035,depth=0.5,location=(fx+0.18*math.cos(a),fy+0.18*math.sin(a),fz+0.1),rotation=(radians(90),0,a+radians(90)))
        l=bpy.context.active_object; l.data.materials.append(pm('log',(0.06,0.03,0.015),0.9)); l.users_collection[0].objects.unlink(l); sc.collection.objects.link(l)
    pl=bpy.data.lights.new('Fire','POINT'); pl.energy=420; pl.color=(1.0,0.5,0.18); pl.shadow_soft_size=0.25
    po=bpy.data.objects.new('Fire',pl); sc.collection.objects.link(po); po.location=(fx,fy,fz+0.55)
# ---------------- camera
cd=bpy.data.cameras.new('Cam'); cd.lens=32
co=bpy.data.objects.new('Cam',cd); sc.collection.objects.link(co); sc.camera=co
co.location=(-2.2,-3.2,1.15)
tgt=Vector((2.0,16,1.5)); d=tgt-co.location
co.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
cd.dof.use_dof=True; cd.dof.aperture_fstop=3.2; cd.dof.focus_distance=9.0
# ---------------- render
for eng in ('BLENDER_EEVEE_NEXT','BLENDER_EEVEE'):
    try: sc.render.engine=eng; break
    except Exception: pass
try: sc.eevee.taa_render_samples=SAMP
except Exception: pass
try: sc.eevee.use_volumetric_shadows=True
except Exception: pass
sc.render.resolution_x=int(1920*RESF); sc.render.resolution_y=int(1080*RESF); sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'; sc.render.filepath=OUT
try:
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
except Exception: pass
sc.view_settings.exposure=(0.1 if NIGHT else -1.0)
bpy.ops.render.render(write_still=True)
print('RENDER DONE',OUT)
