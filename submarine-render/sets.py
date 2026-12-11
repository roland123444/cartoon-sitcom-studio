#!/usr/bin/env python3
"""Phase 3 sets for 'The Submarine That Was a Canoe' — Blender 5.3 headless.
Flat 2D cards in a lit 3D world, ONE sun, Poly Haven local assets first (CC0),
code-built where no asset exists. Sets only — no character rigs.
Imported by render_submarine.py. Our own code: no third-party kit code is imported or copied;\nvisual assets are CC0 Poly Haven (fetched at render time) + our own cast cards.
"""
import bpy, math, os, sys, argparse


ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.environ.get("SUB_ASSETS", os.path.join(ROOT, "assets"))  # CC0 Poly Haven, fetched by fetch_assets.py
DAY_HDRI = os.path.join(ASSETS, "dl_hdri", "kloofendal_48d_partly_cloudy_puresky_4k.hdr")
NIGHT_HDRI = os.path.join(ASSETS, "dl_hdri", "kloppenheim_07_puresky_4k.hdr")
INK = (0.078, 0.063, 0.094, 1.0)  # #141018

# ---------------------------------------------------------------- helpers
def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    try:
        sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_quality = "HIGH"
    except Exception:
        pass
    sc.cycles.use_animated_seed = False
    sc.cycles.seed = 0
    sc.cycles.use_adaptive_sampling = False
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "16"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 8
    sc.cycles.volume_bounces = 1
    sc.cycles.transparent_max_bounces = 32
    sc.cycles.sample_clamp_indirect = 8.0
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.use_motion_blur = False
    return sc

def tex_mat(name, texdir, color=(1, 1, 1, 1), rough=0.9, scale=4.0, tint=None):
    """Principled material from a Poly Haven Diffuse.jpg, or flat colour fallback."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    p = os.path.join(ASSETS, texdir, "Diffuse.jpg")
    if os.path.exists(p):
        img = bpy.data.images.load(p)
        tn = m.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = img
        mp = m.node_tree.nodes.new("ShaderNodeMapping")
        tc = m.node_tree.nodes.new("ShaderNodeTexCoord")
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        m.node_tree.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        m.node_tree.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        if tint:
            mix = m.node_tree.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0; mix.inputs[1].default_value = tint
            m.node_tree.links.new(tn.outputs["Color"], mix.inputs[2])
            m.node_tree.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            m.node_tree.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = tint or color
    return m

def flat_mat(name, color, rough=0.8, metallic=0.0, emission=None, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    if emission:
        b.inputs["Emission Color"].default_value = emission
        b.inputs["Emission Strength"].default_value = 1.0
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "DITHERED"
        except Exception:
            pass
    return m

def box(name, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat: o.data.materials.append(mat)
    return o

def cyl(name, loc, radius, depth, mat, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if mat: o.data.materials.append(mat)
    return o

def sphere(name, loc, radius, mat, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(location=loc, radius=radius)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat: o.data.materials.append(mat)
    return o

def cone(name, loc, r1, depth, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r1, radius2=0.0, depth=depth,
                                    location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if mat: o.data.materials.append(mat)
    return o

def ground(texdir, size=40, scale=6.0, tint=None, color=None):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    g = bpy.context.active_object; g.name = "Ground"
    if texdir:
        g.data.materials.append(tex_mat("Ground_" + texdir, texdir, scale=scale, tint=tint))
    else:
        g.data.materials.append(flat_mat("Ground_flat", color or (0.2, 0.35, 0.2, 1)))
    return g

def ground_blend(size=46, tint=(0.45, 1.0, 0.3, 1)):
    """Ground: THREE Poly Haven textures blended at TWO scales.
    leafy_grass (scale 8, base) + sparse_grass (scale 2, detail) mixed by Noise
    0.4, + park_dirt (scale 4, worn patches) mixed by a 2nd Noise gated through
    a ramp (only where the noise is high). Whole blend x green tint. Never a
    single flat texture, never a flat colour. Replaces ground() on yard sets."""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    g = bpy.context.active_object; g.name = "Ground"
    m = bpy.data.materials.new("GroundBlend"); m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.95
    tc = nt.nodes.new("ShaderNodeTexCoord")
    def teximg(texdir, scale):
        img = bpy.data.images.load(os.path.join(ASSETS, texdir, "Diffuse.jpg"))
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        return tn
    leafy = teximg("leafy_grass", 8.0)
    sparse = teximg("sparse_grass", 2.0)
    dirt = teximg("park_dirt", 4.0)
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.4; n1.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Generated"], n1.inputs["Vector"])
    mix1 = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(n1.outputs["Fac"], mix1.inputs[0])
    nt.links.new(leafy.outputs["Color"], mix1.inputs[1])
    nt.links.new(sparse.outputs["Color"], mix1.inputs[2])
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 0.25; n2.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Generated"], n2.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.62
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(n2.outputs["Fac"], ramp.inputs["Fac"])
    mix2 = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(ramp.outputs["Color"], mix2.inputs[0])
    nt.links.new(mix1.outputs["Color"], mix2.inputs[1])
    nt.links.new(dirt.outputs["Color"], mix2.inputs[2])
    tm = nt.nodes.new("ShaderNodeMixRGB")
    tm.blend_type = "MULTIPLY"; tm.inputs[0].default_value = 1.0
    tm.inputs[1].default_value = tint
    nt.links.new(mix2.outputs["Color"], tm.inputs[2])
    nt.links.new(tm.outputs["Color"], bsdf.inputs["Base Color"])
    g.data.materials.append(m)
    return g

def sun(name, energy, color, elev_deg, azim_deg, angle=0.044):
    """ONE hard sun/moon. Convention: az 0=+X, 90=+Y; the lamp sits at that
    azimuth/elevation and shines at the scene (rotation solved from the direction,
    never a guessed euler triple). angle 2.5 deg sun (0.044 rad), 0.5-0.6 deg moon."""
    import mathutils
    el, az = math.radians(elev_deg), math.radians(azim_deg)
    pos = mathutils.Vector((math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el))) * 10.0
    d = bpy.data.lights.new(name, type="SUN")
    d.energy = energy; d.color = color[:3]; d.angle = angle
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (-pos).to_track_quat("-Z", "Y").to_euler()
    return o

def fill(name, energy, color, azim_deg, elev_deg=22, angle=1.05):
    """bounce_fill / sky_fill  : a second SUN from the opposite azimuth,
    energy 0.4x the key (caller passes it), angle 60 deg (1.05 rad) so it is soft and
    diffuse only. Never a second hard shadow direction."""
    import mathutils
    el, az = math.radians(elev_deg), math.radians(azim_deg)
    pos = mathutils.Vector((math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el))) * 10.0
    d = bpy.data.lights.new(name, type="SUN")
    d.energy = energy; d.color = color[:3]; d.angle = angle
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (-pos).to_track_quat("-Z", "Y").to_euler()
    return o

def one_shadow_check():
    """Gate: <=1 hard sun (angle < 30 deg) and every soft sun <= 0.5x key."""
    suns = [(o, o.data) for o in bpy.context.scene.objects if o.type == "LIGHT" and o.data.type == "SUN"]
    hard = [(o.name, round(d.energy, 2)) for o, d in suns if d.angle < 0.52]
    soft = [(o.name, round(d.energy, 2)) for o, d in suns if d.angle >= 0.52]
    key_e = max([d.energy for o, d in suns if d.angle < 0.52], default=0.0)
    ok = len(hard) <= 1 and all(e <= 0.5 * key_e + 1e-6 for _, e in soft)
    print(("ONE-SHADOW OK " if ok else "!!! LIGHT RULE BROKEN ") + f"hard={hard} soft={soft}")
    return ok

def point(name, energy, color, loc, radius=0.5):
    d = bpy.data.lights.new(name, type="POINT")
    d.energy = energy; d.color = color[:3]; d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return o

def world_hdri(path, strength=1.0, sat=1.0, tint=None, grad=None):
    """Sky: Poly Haven puresky HDRI SPLIT camera vs lighting.
    Camera branch: saturated/tinted copy (sat 1.25-1.4) + optional painted vertical
    gradient (horizon/mid/overhead) multiplied in. Lighting branch: the SAME HDRI
    clamped with VectorMath MINIMUM (3,3,3) so the HDRI sun never makes a 2nd shadow.
    Branches mixed by LightPath IsCameraRay. No new HDRI is fetched (none approved)."""
    w = bpy.data.worlds.new("World"); bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    out = nt.nodes["World Output"]
    bg_cam = nt.nodes.new("ShaderNodeBackground"); bg_cam.inputs["Strength"].default_value = strength
    bg_lit = nt.nodes.new("ShaderNodeBackground"); bg_lit.inputs["Strength"].default_value = strength
    if os.path.exists(path):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(path)
        # --- camera branch ---
        cur = env.outputs["Color"]
        if sat != 1.0:
            hs = nt.nodes.new("ShaderNodeHueSaturation")
            hs.inputs["Saturation"].default_value = sat
            nt.links.new(env.outputs["Color"], hs.inputs["Color"])
            cur = hs.outputs["Color"]
        if grad:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.5
            ramp.color_ramp.elements[0].color = grad[0]
            ramp.color_ramp.elements[1].position = 0.75
            ramp.color_ramp.elements[1].color = grad[2]
            mid = ramp.color_ramp.elements.new(0.58); mid.color = grad[1]
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], ramp.inputs["Fac"])
            gm = nt.nodes.new("ShaderNodeMixRGB")
            gm.blend_type = "MULTIPLY"; gm.inputs[0].default_value = 1.0
            nt.links.new(cur, gm.inputs[1])
            nt.links.new(ramp.outputs["Color"], gm.inputs[2])
            cur = gm.outputs["Color"]
        if tint:
            mx = nt.nodes.new("ShaderNodeMixRGB")
            mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
            mx.inputs[1].default_value = tint
            nt.links.new(cur, mx.inputs[2])
            cur = mx.outputs["Color"]
        nt.links.new(cur, bg_cam.inputs["Color"])
        # --- lighting branch: clamp the HDRI sun hotspot ---
        vm = nt.nodes.new("ShaderNodeVectorMath")
        vm.operation = "MINIMUM"
        vm.inputs[1].default_value = (3.0, 3.0, 3.0)
        nt.links.new(env.outputs["Color"], vm.inputs[0])
        nt.links.new(vm.outputs["Vector"], bg_lit.inputs["Color"])
    else:
        bg_cam.inputs["Color"].default_value = tint or (0.5, 0.7, 0.9, 1)
        bg_lit.inputs["Color"].default_value = tint or (0.5, 0.7, 0.9, 1)
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg_lit.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return w

def world_color(color, strength=1.0):
    w = bpy.data.worlds.new("World"); bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = color
    bg.inputs["Strength"].default_value = strength
    return w

def camera(name, loc, look_at, lens=35):
    d = bpy.data.cameras.new(name); d.lens = lens
    d.dof.use_dof = True; d.dof.aperture_fstop = 3.5
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    dx, dy, dz = look_at[0]-loc[0], look_at[1]-loc[1], look_at[2]-loc[2]
    o.rotation_euler = (math.atan2(math.hypot(dx, dy), -dz),
                        0, math.atan2(dx, dy) if False else math.atan2(-dx, -dy) + math.pi)
    # robust look-at: use direction constraint via manual euler
    import mathutils
    direction = mathutils.Vector(look_at) - mathutils.Vector(loc)
    o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    return o

def _ink_mat():
    """world.md ink: back faces of a pushed-out hull draw flat #141018, front faces
    transparent (MixShader on Geometry Backfacing). The v1 Solidify+flipped+backface-
    culling version painted the whole house black — never use it."""
    m = bpy.data.materials.get("ink_hull_dup")
    if m:
        return m
    m = bpy.data.materials.new("ink_hull_dup"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    mx = nt.nodes.new("ShaderNodeMixShader")
    g = nt.nodes.new("ShaderNodeNewGeometry")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (0.006, 0.004, 0.008, 1.0)  # lin #141018
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(g.outputs["Backfacing"], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(e.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs["Surface"])
    return m

def ink_outline(obj, thickness=0.02):
    """Ink outline: linked duplicate + Displace along normals + Backfacing ink.
    Thickness in world metres. NO ink on Poly Haven models, fences, grass, trees,
    ground, water. Skipped silently on failure."""
    try:
        bpy.context.view_layer.update()
        ws = max(1e-6, sum(obj.matrix_world.to_scale()) / 3)
        d = obj.copy(); d.name = obj.name + "_ink"
        for cc in obj.users_collection:
            cc.objects.link(d)
        for sl in d.material_slots:
            sl.link = "OBJECT"; sl.material = _ink_mat()
        md = d.modifiers.new("push", "DISPLACE")
        md.strength = thickness / ws; md.mid_level = 0.0; md.direction = "NORMAL"
        d.visible_shadow = False; d.visible_diffuse = False
        d.visible_glossy = False; d.visible_transmission = False
        return d
    except Exception as e:
        print("ink_outline failed for", obj.name, e); return None

def import_gltf(folder, gltf_name):
    """Import a Poly Haven glTF model; returns list of imported objects (may be empty)."""
    p = os.path.join(ASSETS, folder, gltf_name)
    if not os.path.exists(p):
        print("gltf missing:", p); return []
    before = set(bpy.context.scene.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=p)
    except Exception as e:
        print("gltf import failed:", p, e); return []
    return [o for o in bpy.context.scene.objects if o not in before]

def place_gltf(objs, loc, scale=1.0, rot_z=0.0):
    if not objs: return
    root = objs[0]
    root.location = loc; root.scale = (scale, scale, scale)
    root.rotation_euler[2] += rot_z

def hills(color=(0.16, 0.28, 0.15, 1), dist=26, n=7):
    """Hill ring: a CONTINUOUS distant ring (horizon never flat), never dome
    mounds — dome hills are a listed common failure. Two overlapping flattened
    tori give the ridge variation."""
    m = flat_mat("Hills", color, rough=1.0)
    for i, (r, minor, zsc, z) in enumerate(((dist, 5.5, 0.38, -1.6), (dist + 9, 7.0, 0.3, -2.2))):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=minor,
                                         major_segments=64, minor_segments=12,
                                         location=(0, 0, z))
        t = bpy.context.active_object; t.name = f"HillRing{i}"
        t.scale = (1, 1, zsc)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        t.data.materials.append(m)

def haze_box(center, size, density, color):
    """Haze: cube with a Principled Volume, visible_shadow=False.
    Outdoors 0.0006-0.0009; interiors/underwater higher for visible depth fade."""
    bpy.ops.mesh.primitive_cube_add(location=center)
    o = bpy.context.active_object; o.name = "Haze"
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m = bpy.data.materials.new("HazeVol"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = density
    vol.inputs["Color"].default_value = color
    vol.inputs["Anisotropy"].default_value = 0.6
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o

def motes(center, size, n, color, emit=0.5, seed=0):
    """Motes: tiny emissive flecks that sparkle in light shafts / DOF."""
    import random
    rnd = random.Random(seed)
    m = flat_mat("Mote", (0.9, 0.9, 0.9, 1), emission=color)
    for i in range(n):
        s = sphere(f"Mote{i}", (center[0] + rnd.uniform(-size[0]/2, size[0]/2),
                                center[1] + rnd.uniform(-size[1]/2, size[1]/2),
                                center[2] + rnd.uniform(-size[2]/2, size[2]/2)),
                   rnd.uniform(0.004, 0.012), m)
    return m

def cloud_cards(n=5, center=(0, -40, 14), color=(1.0, 0.75, 0.6, 1), seed=1):
    """Painted sunset/night cloud cards: flattened spheres, warm, far away, square
    to the lens. The HDRI gives real clouds by day; at sunset the gradient sky
    needs built clouds or the sky reads flat."""
    import random
    rnd = random.Random(seed)
    m = flat_mat("CloudCard", color, rough=1.0)
    for i in range(n):
        s = sphere(f"Cloud{i}", (center[0] + rnd.uniform(-30, 30),
                                 center[1] + rnd.uniform(-8, 8),
                                 center[2] + rnd.uniform(-2, 4)),
                   rnd.uniform(3.0, 6.0), m, scale=(2.2, 1.0, 0.45))
    return m

def sun_disc(azim_deg, elev_deg, dist=60, radius=3.0, color=(1.0, 0.5, 0.15, 1), strength=8.0):
    """A visible low sun disc for sunset sets (the day HDRI's own sun sits high).
    Emissive sphere; casts no shadow; its gloss reflection gives the glitter path
    on the ocean. Also used as the moon disc on night sets when needed."""
    import mathutils
    el, az = math.radians(elev_deg), math.radians(azim_deg)
    pos = mathutils.Vector((math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el))) * dist
    m = flat_mat("SunDisc", color, emission=color)
    # boost emission strength via the Principled node
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = strength
    s = sphere("SunDisc", tuple(pos), radius, m)
    s.visible_shadow = False
    return s

def dup_hierarchy(objs, loc, scale, rot_z=0.0):
    """Duplicate an imported glTF hierarchy (shared mesh data) at a new spot."""
    if not objs:
        return []
    mapping = {}
    for o in objs:
        c = o.copy()
        bpy.context.collection.objects.link(c)
        mapping[o] = c
    for o, c in mapping.items():
        if o.parent in mapping:
            c.parent = mapping[o.parent]
    roots = [o for o in objs if o.parent is None or o.parent not in objs]
    for r in roots:
        c = mapping[r]
        c.location = loc; c.scale = (scale, scale, scale)
        c.rotation_euler[2] += rot_z
    return [mapping[r] for r in roots]

def grass_scatter(n_tall=40, n_low=25, region=((-6, 6), (-4, 6)), avoid=(( -2.5, 2.5), (-1, 3)), seed=0, fence_row=False):
    """Grass: Poly Haven grass_medium_01 (tall) + grass_bermuda_01 (low),
    scattered with jitter. PH first — never hand-built grass blobs."""
    import random
    rnd = random.Random(seed)
    tall = import_gltf("grass_medium_01", "grass_medium_01_1k.gltf")
    low = import_gltf("grass_bermuda_01", "grass_bermuda_01_1k.gltf")
    if tall:
        place_gltf(tall, (region[0][0], region[1][0], 0), 1.0)
    if low:
        place_gltf(low, (region[0][1], region[1][1], 0), 1.0)
    for i in range(n_tall):
        x = rnd.uniform(*region[0]); y = rnd.uniform(*region[1])
        if avoid[0][0] < x < avoid[0][1] and avoid[1][0] < y < avoid[1][1]:
            continue
        dup_hierarchy(tall, (x, y, 0), rnd.uniform(0.9, 1.8), rnd.uniform(0, 6.28))
    for i in range(n_low):
        x = rnd.uniform(*region[0]); y = rnd.uniform(*region[1])
        if avoid[0][0] < x < avoid[0][1] and avoid[1][0] < y < avoid[1][1]:
            continue
        dup_hierarchy(low, (x, y, 0), rnd.uniform(0.9, 1.6), rnd.uniform(0, 6.28))
    if fence_row and low:
        # dense grass where the ground meets the fence base (no bare band)
        for i in range(16):
            x = -7 + i * (14 / 15) + rnd.uniform(-0.3, 0.3)
            dup_hierarchy(low, (x, 5.6, 0), rnd.uniform(1.0, 1.5), rnd.uniform(0, 6.28))

def card(png_path, loc, height=1.55, base_z=None):
    """A real flat 2D character card from a Phase 4 cutout PNG (transparent bg),
    exactly parallel to the camera (rule 9): rotation = camera quaternion, zero
    local rotation. Plus a soft contact-shadow ellipse on the ground. NO white
    mannequins anywhere. base_z = ground height under the feet (default loc z)."""
    import mathutils
    img0 = bpy.data.images.load(png_path)
    w, h = img0.size
    aspect = w / h
    bpy.ops.mesh.primitive_plane_add(size=1, location=(loc[0], loc[1], (base_z if base_z is not None else loc[2]) + height / 2))
    o = bpy.context.active_object; o.name = "Card_" + os.path.basename(png_path)
    o.dimensions = (height * aspect, height, 0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    cam = bpy.context.scene.camera
    o.rotation_euler = cam.rotation_euler
    m = bpy.data.materials.new("CardMat"); m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.7
    try:
        bsdf.inputs["Specular IOR Level"].default_value = 0.1
    except Exception:
        pass
    img = bpy.data.images.load(png_path)
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tn.outputs["Alpha"], bsdf.inputs["Alpha"])
    try:
        m.surface_render_method = "DITHERED"
    except Exception:
        pass
    o.data.materials.append(m)
    # soft contact shadow: dark ellipse on the ground under the card
    gz = base_z if base_z is not None else loc[2]
    bpy.ops.mesh.primitive_circle_add(vertices=24, radius=0.45, location=(loc[0], loc[1], gz + 0.01))
    sh = bpy.context.active_object; sh.name = "CardShadow"
    sh.scale = (1.0, 0.55, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    sh.data.materials.append(flat_mat("CardShadowMat", (0.05, 0.04, 0.08, 1), rough=1.0, alpha=0.35))
    return o

def glass_mat(name, c1=(0.12, 0.22, 0.35, 1), c2=(0.22, 0.34, 0.5, 1)):
    """Window glass with real variation: noise drives a ramp between two blues,
    roughness 0.12. Never a flat blue/green slab."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.3
    b.inputs["Metallic"].default_value = 0.0
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 2.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = c1
    ramp.color_ramp.elements[1].color = c2
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m

def sand_mat(name, base=(0.82, 0.72, 0.52, 1)):
    """Sand: warm base x noise variation + bump. NOT the cracked dry_ground texture
    (that reads as desert)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 1.0
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.0
    noise.inputs["Detail"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (base[0]*0.85, base[1]*0.85, base[2]*0.85, 1)
    ramp.color_ramp.elements[1].color = (min(1, base[0]*1.12), min(1, base[1]*1.12), min(1, base[2]*1.12), 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.2
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

def text_sign(text, loc, size=0.3, color=(0.1, 0.1, 0.12, 1), rot=(0, 0, 0), facing="+Y"):
    """Story text painted into the world (signs, labels) — never floating text.
    A Blender text object on a board/wall, facing the camera side."""
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = "Sign_" + text.replace(" ", "_")
    o.data.body = text
    o.data.size = size
    o.data.extrude = 0.015
    o.data.align_x = "CENTER"; o.data.align_y = "CENTER"
    if facing == "+Y":
        o.rotation_euler = (math.radians(-90), 0, rot[2])
    else:  # "-Y": faces the camera side (back walls)
        o.rotation_euler = (math.radians(90), 0, rot[2])
    o.data.materials.append(flat_mat("SignMat", color, rough=0.8))
    return o

# ---------------------------------------------------------------- hero props
def build_pipe(loc=(0, 0, 0.55), rot_z=0.0, finished=False):
    """9-ft (2.74 m) steel pipe. finished=True -> C-BUG: 6 ballast tanks, hatch, periscope, fins."""
    rust = tex_mat("RustyMetal", "rusty_metal_04", rough=0.75, scale=2.0, tint=(0.8, 0.68, 0.6, 1))
    dark = flat_mat("PipeDark", (0.12, 0.11, 0.10, 1), rough=0.6, metallic=0.6)
    grp = []
    pipe = cyl("Pipe_9ft", loc, 0.305, 2.74, rust, rot=(0, math.radians(90), rot_z))
    grp.append(pipe)
    # hollow ends (dark discs just inside each end)
    for s in (-1, 1):
        e = cyl("PipeEnd", (loc[0] + s*1.36*math.cos(rot_z), loc[1] + s*1.36*math.sin(rot_z) if rot_z else loc[1], loc[2]),
                0.28, 0.03, dark, rot=(0, math.radians(90), rot_z))
        grp.append(e)
    if finished:
        tank_m = tex_mat("TankMetal", "rusty_metal_04", rough=0.7, scale=1.0, tint=(0.85, 0.9, 0.95, 1))
        # 6 ballast tanks: 3 per side along the hull
        for i, x in enumerate((-0.9, 0.0, 0.9)):
            for side in (-1, 1):
                t = cyl(f"BallastTank_{i}_{side}", (loc[0]+x, loc[1]+side*0.36, loc[2]-0.05),
                        0.13, 0.85, tank_m, rot=(math.radians(90), 0, 0))
                grp.append(t)
        hatch = cyl("Hatch", (loc[0]+0.3, loc[1], loc[2]+0.33), 0.22, 0.12, dark)
        grp.append(hatch)
        dome = sphere("HatchDome", (loc[0]+0.3, loc[1], loc[2]+0.42), 0.20, dark, scale=(1, 1, 0.45))
        grp.append(dome)
        peri = cyl("Periscope", (loc[0]-0.7, loc[1], loc[2]+0.45), 0.045, 0.5, dark)
        grp.append(peri)
        peri_top = box("PeriscopeTop", (loc[0]-0.7, loc[1]+0.05, loc[2]+0.68), (0.05, 0.16, 0.07), dark)
        grp.append(peri_top)
        fin_m = rust
        for s in (-1, 1):
            fin = box(f"Fin_{s}", (loc[0]-1.15, loc[1]+s*0.18, loc[2]+0.28), (0.55, 0.04, 0.35), fin_m, rot=(0, 0, math.radians(s*18)))
            grp.append(fin)
        # porthole windows (dark glass discs on the side facing camera, +Y)
        glass = flat_mat("WindowGlass", (0.05, 0.08, 0.12, 1), rough=0.15, metallic=0.3)
        for x in (-0.6, 0.3):
            w = cyl(f"Window_{x}", (loc[0]+x, loc[1]+0.30, loc[2]+0.05), 0.11, 0.02, glass,
                    rot=(math.radians(90), 0, 0))
            grp.append(w)
    return grp

def build_sub_interior(loc=(0, 0, 0.95)):
    """C-BUG interior as a cutaway: the top half of the hull shell is removed so the
    camera looks DOWN INTO the tube — bench seat, control panel with gauges/levers/
    valve wheels, pipes, viewport glowing blue at the bow, hanging bulb, clipboard,
    life vest. A person can sit here and drive it (Phase 5 puts the rig in)."""
    import bmesh
    steel = tex_mat("InteriorSteel", "rusty_metal_04", rough=0.6, scale=1.5)
    dark = flat_mat("InteriorDark", (0.14, 0.13, 0.12, 1), rough=0.6, metallic=0.4)
    cushion = flat_mat("SeatCushion", (0.3, 0.1, 0.08, 1), rough=0.9)
    brass = flat_mat("InteriorBrass", (0.72, 0.55, 0.2, 1), rough=0.35, metallic=0.8)
    white_face = flat_mat("InteriorGauge", (0.93, 0.92, 0.86, 1), rough=0.4)
    # hull shell, open-ended, top half deleted (cutaway)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.305, depth=3.66,
                                        location=(loc[0], loc[1], loc[2]),
                                        rotation=(0, math.radians(90), 0),
                                        end_fill_type="NOTHING")
    shell = bpy.context.active_object; shell.name = "SubInteriorShell"
    shell.data.materials.append(steel)
    # BUG FIX: bake the rotation into the mesh first — the bmesh delete below tests
    # face normals in MESH-local space, and the cylinder's rotation lived on the
    # object, so no side face had local normal.z > 0.15 and the top was never cut
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    bm = bmesh.new(); bm.from_mesh(shell.data)
    top = [f for f in bm.faces if f.normal.z > 0.15]
    bmesh.ops.delete(bm, geom=top, context="FACES")
    bm.to_mesh(shell.data); bm.free()
    ink_outline(shell, 0.02)
    # floor bench (pilot lies/sits low in a 2-ft tube) + backrest
    box("SubBench", (loc[0]-0.3, loc[1], loc[2]-0.18), (2.4, 0.5, 0.08), cushion)
    box("SubBenchBack", (loc[0]-1.4, loc[1], loc[2]-0.02), (0.08, 0.5, 0.35), cushion,
        rot=(0, 0, math.radians(-15)))
    # control panel at the bow, angled toward the pilot: gauges, levers, valve wheels
    panel = box("SubPanel", (loc[0]+1.35, loc[1], loc[2]+0.05), (0.08, 0.6, 0.55), dark,
                rot=(0, math.radians(-30), 0))
    for i, (gy, gz) in enumerate(((-0.18, 0.22), (0.0, 0.22), (0.18, 0.22), (0.0, 0.02))):
        g = cyl(f"SubPanelGauge{i}", (loc[0]+1.30, loc[1]+gy, loc[2]+gz), 0.055, 0.03, white_face,
                rot=(0, math.radians(60), 0))
    for i, gy in enumerate((-0.15, 0.15)):
        cyl(f"SubLever{i}", (loc[0]+1.28, loc[1]+gy, loc[2]-0.12), 0.015, 0.3, dark,
            rot=(0, math.radians(25), 0))
        sphere(f"SubLeverKnob{i}", (loc[0]+1.22, loc[1]+gy, loc[2]+0.02), 0.03,
               flat_mat(f"Knob{i}", (0.8, 0.15, 0.1, 1), rough=0.5))
    for i, gy in enumerate((-0.2, 0.2)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.012,
                                         major_segments=16, minor_segments=8,
                                         location=(loc[0]+1.25, loc[1]+gy, loc[2]-0.18))
        vw = bpy.context.active_object; vw.name = f"SubPanelValve{i}"
        vw.data.materials.append(brass)
    # pipes along both sides + viewport glowing blue at the bow + bulb + kit
    for s in (-1, 1):
        cyl(f"SubInteriorPipe{s}", (loc[0], loc[1]+s*0.22, loc[2]-0.12), 0.025, 3.2, dark,
            rot=(0, math.radians(90), 0))
    bpy.ops.mesh.primitive_circle_add(vertices=32, radius=0.2, location=(loc[0]+1.82, loc[1], loc[2]),
                                      rotation=(0, math.radians(90), 0))
    vp = bpy.context.active_object; vp.name = "SubViewport"
    vp.data.materials.append(flat_mat("ViewportGlow", (0.35, 0.65, 1.0, 1), rough=0.2,
                                      emission=(0.35, 0.65, 1.0, 1)))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.21, minor_radius=0.02,
                                     major_segments=32, minor_segments=8,
                                     location=(loc[0]+1.82, loc[1], loc[2]),
                                     rotation=(0, math.radians(90), 0))
    vr = bpy.context.active_object; vr.name = "SubViewportRim"
    vr.data.materials.append(brass)
    cyl("SubBulbCord", (loc[0], loc[1], loc[2]+0.3), 0.012, 0.2,
        flat_mat("BulbCord", (0.1, 0.1, 0.1, 1), rough=0.8))
    sphere("SubBulb", (loc[0], loc[1], loc[2]+0.22), 0.05,
           flat_mat("SubBulbMat", (1.0, 0.85, 0.6, 1), emission=(1.0, 0.8, 0.5, 1)))
    point("SubBulbLight", 30, (1.0, 0.8, 0.5, 1), (loc[0], loc[1], loc[2]+0.18), radius=0.2)
    box("SubClipboard", (loc[0]-0.9, loc[1]+0.1, loc[2]-0.12), (0.3, 0.22, 0.02),
        flat_mat("Clipboard", (0.9, 0.88, 0.8, 1), rough=0.8), rot=(0, 0, math.radians(12)))
    box("SubLifeVest", (loc[0]+0.5, loc[1]-0.05, loc[2]-0.12), (0.4, 0.3, 0.1),
        flat_mat("LifeVest", (0.95, 0.45, 0.08, 1), rough=0.9))
    return shell

def build_canoe(loc=(0, 0, 0.1), rot_z=0.0, color=(0.55, 0.38, 0.2, 1)):
    """Code-built wooden canoe, REBUILT per the detail plan: open-ended cylinder
    hull, flattened AFTER rotation is applied, BOTH ends tapered to points by
    bmesh (bow/stern) so it reads as a canoe, not a log; dark floor, 3 seats,
    gunwale rim, and a PADDLE resting across the gunwales (the strongest
    'canoe' cue at a glance). Hull bottom sits BELOW the water."""
    import bmesh
    wood = tex_mat("CanoeWood", "rough_wood", rough=0.85, scale=1.5, tint=(1.0, 0.9, 0.75, 1))
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.42, depth=3.4,
                                        location=loc, rotation=(0, math.radians(90), 0),
                                        end_fill_type="NOTHING")
    hull = bpy.context.active_object; hull.name = "CanoeHull"
    hull.data.materials.append(wood)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    hull.scale = (1, 1, 0.5)  # flatten height now that local axes == world axes
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # pointed bow + stern: taper the ends in local space (long axis == X)
    bm = bmesh.new(); bm.from_mesh(hull.data)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        if abs(x) > 1.2:
            t = min((abs(x) - 1.2) / 0.5, 1.0)
            v.co.y = y * (1 - 0.85 * t)
            if z > 0:
                v.co.z = z + 0.08 * t
    bm.to_mesh(hull.data); bm.free()
    hull.rotation_euler[2] = rot_z
    # dark floor inside the hull + seats (yawed with the hull)
    floor_m = flat_mat("CanoeInner", (0.15, 0.1, 0.06, 1))
    box("CanoeFloor", (loc[0], loc[1], loc[2]-0.08), (3.0, 0.5, 0.06), floor_m, rot=(0, 0, rot_z))
    for x in (-0.9, 0.0, 0.9):
        # thwart: thin along the hull, spans the width, flat at gunwale height
        box("CanoeSeat", (loc[0]+x, loc[1], loc[2]+0.08), (0.08, 0.7, 0.04), wood, rot=(0, 0, rot_z))
    # gunwale rim: thin torus stretched along the hull
    bpy.ops.mesh.primitive_torus_add(major_radius=1.65, minor_radius=0.035, location=(loc[0], loc[1], loc[2]+0.10))
    rim = bpy.context.active_object; rim.name = "CanoeRim"
    rim.scale = (1, 0.24, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    rim.rotation_euler[2] = rot_z
    rim.data.materials.append(wood)
    # paddle resting across the gunwales (shaft + blade), diagonal
    yaw = rot_z + math.radians(20)
    cyl("CanoePaddleShaft", (loc[0], loc[1], loc[2]+0.28), 0.025, 1.5, wood,
        rot=(math.radians(90), 0, yaw))
    bx = loc[0] - math.sin(yaw) * 0.85; by = loc[1] + math.cos(yaw) * 0.85
    box("CanoePaddleBlade", (bx, by, loc[2]+0.28), (0.18, 0.5, 0.02), wood,
        rot=(0, 0, yaw))
    return hull

def build_boat(loc=(0, 0, 0), rot_z=0.0, coast_guard=True):
    """Engineered Coast Guard motor boat (or plain white boat), REBUILT per the
    detail plan: bmesh-tapered hull with a POINTED bow (not a box), deck + rub
    rails, cabin with dark-glass side windows + tilted windshield, navy roof,
    mast + antenna + radar dome + red/green nav lights, railings (posts + top
    rails), orange CG stripe + COAST GUARD text on the camera-facing side,
    fenders, life ring, foam collar hugging the hull at the waterline + V-wake.
    Hull centre z=+0.35, hull spans -0.05..+0.75: the hull bottom is 0.05 m
    BELOW the water — it SITS IN the sea, never floats above it."""
    import bmesh
    white = flat_mat("BoatWhite", (0.92, 0.92, 0.9, 1), rough=0.5)
    orange = flat_mat("BoatOrange", (0.95, 0.35, 0.08, 1), rough=0.5)
    navy = flat_mat("BoatNavy", (0.08, 0.14, 0.3, 1), rough=0.6)
    glass = glass_mat("BoatGlass")
    foam_m = flat_mat("BoatFoam", (0.92, 0.96, 1.0, 1), rough=0.2, alpha=0.5)
    deck_m = flat_mat("BoatDeck", (0.85, 0.85, 0.82, 1), rough=0.7)
    ct = math.cos(rot_z); st = math.sin(rot_z)
    def L(dx, dy):
        """Local (boat) offset -> world, for a boat yawed by rot_z."""
        return (loc[0] + dx * ct - dy * st, loc[1] + dx * st + dy * ct)
    # --- hull: box, subdivided along its length, bow tapered to a point ---
    bpy.ops.mesh.primitive_cube_add(size=1, location=(loc[0], loc[1], loc[2] + 0.35))
    hull = bpy.context.active_object; hull.name = "BoatHull"
    hull.dimensions = (4.6, 1.7, 0.8)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.subdivide(number_cuts=4)
    bpy.ops.object.mode_set(mode='OBJECT')
    bm = bmesh.new(); bm.from_mesh(hull.data)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        if x > 1.5:
            t = min((x - 1.5) / 0.8, 1.0)
            v.co.y = y * (1 - 0.88 * t)
            if z > 0:
                v.co.z = z + 0.25 * t
        elif x < -1.8:
            v.co.y = y * 0.85
    bm.to_mesh(hull.data); bm.free()
    hull.data.materials.append(white)
    hull.rotation_euler[2] = rot_z
    ink_outline(hull, 0.025)
    # --- deck + side rub rails ---
    dx, dy = L(0, 0)
    box("BoatDeck", (dx, dy, loc[2] + 0.72), (4.0, 1.5, 0.08), deck_m, rot=(0, 0, rot_z))
    for s in (-1, 1):
        dx, dy = L(0, s * 0.84)
        box("BoatRail", (dx, dy, loc[2] + 0.68), (4.2, 0.06, 0.08), navy, rot=(0, 0, rot_z))
    # --- orange CG stripe (shortened so it never floats past the tapered bow) ---
    if coast_guard:
        for s in (-1, 1):
            dx, dy = L(0, s * 0.87)
            box("BoatStripe", (dx, dy, loc[2] + 0.45), (3.0, 0.05, 0.22), orange, rot=(0, 0, rot_z))
    # --- cabin: glass side windows + tilted windshield + white frames ---
    dx, dy = L(-0.6, 0)
    box("BoatCabin", (dx, dy, loc[2] + 1.15), (1.9, 1.5, 0.85), white, rot=(0, 0, rot_z))
    for s in (-1, 1):
        dx, dy = L(-0.6, s * 0.76)
        box("BoatCabinWindow", (dx, dy, loc[2] + 1.2), (0.9, 0.06, 0.4), glass, rot=(0, 0, rot_z))
    dx, dy = L(0.32, 0)
    box("BoatWindshield", (dx, dy, loc[2] + 1.25), (0.06, 1.3, 0.55), glass,
        rot=(0, math.radians(-20), rot_z))
    dx, dy = L(-0.6, 0)
    box("BoatRoof", (dx, dy, loc[2] + 1.62), (2.1, 1.7, 0.08), navy, rot=(0, 0, rot_z))
    # --- mast + antenna + radar dome + nav lights ---
    dx, dy = L(-1.2, 0)
    cyl("BoatMast", (dx, dy, loc[2] + 2.2), 0.04, 1.2, navy)
    dx, dy = L(-0.2, 0.6)
    cyl("BoatAntenna", (dx, dy, loc[2] + 2.0), 0.015, 0.9, white)
    dx, dy = L(-0.6, 0)
    sphere("BoatRadar", (dx, dy, loc[2] + 1.8), 0.18, white)
    dx, dy = L(-0.6, -0.8)
    sphere("BoatNavRed", (dx, dy, loc[2] + 1.7), 0.04,
           flat_mat("NavRed", (0.9, 0.1, 0.1, 1), rough=0.4, emission=(0.9, 0.1, 0.1, 1)))
    dx, dy = L(-0.6, 0.8)
    sphere("BoatNavGreen", (dx, dy, loc[2] + 1.7), 0.04,
           flat_mat("NavGreen", (0.1, 0.9, 0.2, 1), rough=0.4, emission=(0.1, 0.9, 0.2, 1)))
    # --- railings: posts + top rails along both deck edges ---
    for s in (-1, 1):
        for x in (-2.0, -1.0, 0.0, 1.0, 2.0):
            dx, dy = L(x, s * 0.8)
            cyl(f"BoatRailPost{s}_{x}", (dx, dy, loc[2] + 1.0), 0.02, 0.5, navy)
        dx, dy = L(0, s * 0.8)
        cyl(f"BoatTopRail{s}", (dx, dy, loc[2] + 1.25), 0.025, 4.2, navy,
            rot=(0, math.radians(90), rot_z))
    # --- COAST GUARD text on the camera-facing side ---
    if coast_guard:
        facing = "-Y" if math.cos(rot_z) > 0 else "+Y"
        if facing == "-Y":
            off = (math.sin(rot_z), -math.cos(rot_z))
        else:
            off = (-math.sin(rot_z), math.cos(rot_z))
        text_sign("COAST GUARD", (loc[0] + off[0] * 0.92, loc[1] + off[1] * 0.92, loc[2] + 0.66),
                  size=0.16, color=(0.08, 0.14, 0.3, 1), rot=(0, 0, rot_z), facing=facing)
    # --- fenders (both sides) + life ring on the cabin rear ---
    for s in (-1, 1):
        for x in (-1.2, 0.6):
            dx, dy = L(x, s * 0.88)
            cyl(f"BoatFender{s}_{x}", (dx, dy, loc[2] + 0.35), 0.09, 0.35, white)
    dx, dy = L(-1.6, 0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.25, minor_radius=0.05,
                                     location=(dx, dy, loc[2] + 1.1),
                                     rotation=(0, math.radians(90), 0))
    ring = bpy.context.active_object; ring.name = "BoatLifeRing"
    ring.data.materials.append(orange)
    # --- foam collar hugging the hull at the waterline + V-wake behind ---
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.0, depth=0.5,
                                        location=(loc[0], loc[1], loc[2] + 0.15),
                                        end_fill_type="NOTHING")
    collar = bpy.context.active_object; collar.name = "BoatFoamCollar"
    collar.scale = (2.3, 0.92, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    collar.rotation_euler[2] = rot_z
    collar.data.materials.append(foam_m)
    stern_dir = (-math.cos(rot_z), -math.sin(rot_z))
    for s in (-1, 1):
        wx = loc[0] + stern_dir[0] * 2.2 + s * 0.5 * (-stern_dir[1])
        wy = loc[1] + stern_dir[1] * 2.2 + s * 0.5 * stern_dir[0]
        box("BoatWake", (wx, wy, loc[2] + 0.12), (3.0, 0.35, 0.04), foam_m,
            rot=(0, 0, rot_z + s * math.radians(20)))
    return hull

def ocean(size=60, color=(0.05, 0.32, 0.5, 1), rough=0.12, loc=(0, 0, 0), spec=0.25):
    """Real ocean (research fix, engineered per the detail plan): subdivided
    plane + Ocean modifier (resolution 7, choppiness 1.8, wind 14, wave_scale
    1.5, foam on, normals on) + deep blue-green Principled water with
    transmission 0.15 (never pale), roughness varied by Noise, and foam from
    the modifier's 'foam' attribute (MapRange-gated white). Never a flat plane."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=128, y_subdivisions=128, size=size, location=loc)
    o = bpy.context.active_object; o.name = "Ocean"
    mod = o.modifiers.new("OceanSim", 'OCEAN')
    mod.resolution = 7
    mod.size = size
    mod.choppiness = 1.8
    mod.wind_velocity = 6.0
    mod.wave_scale = 0.6
    mod.use_foam = True
    mod.foam_coverage = 0.25
    mod.foam_layer_name = "foam"
    mod.use_normals = True
    m = bpy.data.materials.new("OceanMat"); m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = 0.05
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Transmission Weight"].default_value = 0.15
    b.inputs["IOR"].default_value = 1.33
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.6
    noise.inputs["Detail"].default_value = 3.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.25
    mr.inputs["To Max"].default_value = 0.45
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    # fine ripple texture: a second noise through a bump so the foreground
    # water reads as rippled, not a smooth gradient (flat8x8 was 74%)
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 40.0
    n2.inputs["Detail"].default_value = 3.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.2
    bump.inputs["Distance"].default_value = 0.1
    nt.links.new(n2.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "foam"
    fm = nt.nodes.new("ShaderNodeMapRange")
    fm.clamp = True
    fm.inputs["From Min"].default_value = 0.7
    fm.inputs["From Max"].default_value = 0.9
    fm.inputs["To Min"].default_value = 0.0
    fm.inputs["To Max"].default_value = 1.0
    nt.links.new(attr.outputs["Fac"], fm.inputs["Value"])
    foam_mix = nt.nodes.new("ShaderNodeMixRGB")
    foam_mix.inputs[1].default_value = color
    foam_mix.inputs[2].default_value = (0.92, 0.96, 1.0, 1)
    nt.links.new(fm.outputs["Result"], foam_mix.inputs[0])
    nt.links.new(foam_mix.outputs["Color"], b.inputs["Base Color"])
    o.data.materials.append(m)
    return o

def kelp(n=12, area=8, mat=None, seed=0):
    """Seaweed that reads as seaweed: tapered, flattened blades (cones, not flat
    green sticks), two-tone greens, varied heights/tilts, clustered in groups.
    Each blade = a flattened cone + a smaller bent tip cone, so it sways in shape."""
    import random
    rnd = random.Random(seed)
    mats = [flat_mat("KelpDark", (0.05, 0.26, 0.12, 1), rough=0.9),
            flat_mat("KelpMid", (0.08, 0.38, 0.16, 1), rough=0.9),
            flat_mat("KelpLight", (0.12, 0.45, 0.2, 1), rough=0.9)]
    for i in range(n):
        cx = -area/2 + (i % 4) * (area/3.5) + rnd.uniform(-0.6, 0.6)
        cy = -3.5 + (i // 4) * 3.0 + rnd.uniform(-0.8, 0.8)
        h = rnd.uniform(1.3, 2.6)
        m = mats[i % 3]
        tilt = math.radians(rnd.uniform(4, 18))
        # blade: tapered cone, flattened to a ribbon
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.16, radius2=0.008, depth=h,
                                        location=(cx, cy, h/2),
                                        rotation=(tilt, 0, rnd.uniform(0, 6.28)))
        k = bpy.context.active_object; k.name = f"Kelp{i}"
        k.scale = (1, 0.32, 1)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        k.data.materials.append(m)
        # bent tip: smaller cone leaning further, same base point offset up the blade
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.05, radius2=0.004, depth=h*0.45,
                                        location=(cx + math.sin(tilt)*h*0.55, cy, h*0.78),
                                        rotation=(tilt*2.2, 0, rnd.uniform(0, 6.28)))
        t = bpy.context.active_object; t.name = f"KelpTip{i}"
        t.scale = (1, 0.32, 1)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        t.data.materials.append(mats[(i+1) % 3])

def build_sub(loc=(0, 0, 1.0), yaw_deg=0.0, pitch_deg=0.0, open_hatch=False):
    """C-BUG, engineered like a real invention (Forbes/DeeperBlue: 9-ft pipe, 2-ft dia;
    finished sub 12 ft long, 5.5 ft wide, 6 ballast tanks, no motor/propellers).
    Hull 3.66 m long on a parent empty (yaw about Z, pitch about Y: pitch>0 = nose
    (+X) down). Every part has a purpose: strengthening rings + rivets, weld beads,
    6 tanks with valves + gauges + connecting pipes, hatch tower + wheel + hinges,
    periscope + snorkel mast, compressed-air tanks, fins + dive planes, brass-rimmed
    portholes, painted C-BUG stencil. Returns the parent empty."""
    import mathutils
    steel = tex_mat("SubSteel", "rusty_metal_04", rough=0.55, scale=2.0)
    dark_steel = flat_mat("SubDarkSteel", (0.16, 0.15, 0.14, 1), rough=0.5, metallic=0.6)
    light_steel = tex_mat("SubLightSteel", "rusty_metal_04", rough=0.6, scale=1.0, tint=(0.9, 0.93, 0.97, 1))
    tank_m = tex_mat("SubTank", "rusty_metal_04", rough=0.6, scale=1.0, tint=(0.5, 0.6, 0.55, 1))
    brass = flat_mat("SubBrass", (0.72, 0.55, 0.2, 1), rough=0.35, metallic=0.8)
    glass = flat_mat("SubGlass", (0.05, 0.12, 0.2, 1), rough=0.1, metallic=0.2)
    yellow = tex_mat("SubAirTank", "rusty_metal_04", rough=0.6, scale=1.0, tint=(0.9, 0.75, 0.4, 1))
    white_face = flat_mat("GaugeFace", (0.93, 0.92, 0.86, 1), rough=0.4)
    parent = bpy.data.objects.new("CBUG", None)
    bpy.context.collection.objects.link(parent)
    parent.location = loc
    parent.rotation_euler = (0, math.radians(pitch_deg), math.radians(yaw_deg))
    bpy.context.view_layer.update()
    parts = []
    def _parent(o):
        o.parent = parent
        o.matrix_parent_inverse = mathutils.Matrix.Identity(4)
        parts.append(o)
        return o
    # --- hull: 12 ft long, 2 ft diameter, rusted steel with variation ---
    hull = cyl("SubHull", (0, 0, 0), 0.305, 3.66, steel, rot=(0, math.radians(90), 0))
    _parent(hull)
    _ink = ink_outline(hull, 0.025)
    if _ink is not None:
        _parent(_ink)
    nose = sphere("SubNose", (1.83, 0, 0), 0.305, steel, scale=(0.6, 1, 1))
    _parent(nose)
    rear = cyl("SubRearCap", (-1.83, 0, 0), 0.29, 0.06, dark_steel, rot=(0, math.radians(90), 0))
    _parent(rear)
    # --- strengthening rings (5) + rivets + weld beads ---
    for i, x in enumerate((-1.5, -0.75, 0.0, 0.75, 1.5)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.315, minor_radius=0.035,
                                         major_segments=32, minor_segments=10, location=(x, 0, 0),
                                         rotation=(0, math.radians(90), 0))
        ring = bpy.context.active_object; ring.name = f"SubRing{i}"
        ring.data.materials.append(dark_steel)
        _parent(ring)
        for j in range(8):
            a = j * math.tau / 8
            rv = sphere(f"SubRivet{i}_{j}", (x, math.cos(a)*0.345, math.sin(a)*0.345), 0.018, dark_steel)
            _parent(rv)
    for x in (-0.95, 0.95):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.308, minor_radius=0.012,
                                         major_segments=32, minor_segments=8, location=(x, 0, 0),
                                         rotation=(0, math.radians(90), 0))
        wb = bpy.context.active_object; wb.name = f"SubWeld{x}"
        wb.data.materials.append(light_steel)
        _parent(wb)
    # --- 6 ballast tanks (3 per side) with valves, gauges, connecting pipes ---
    for i, x in enumerate((-1.0, 0.0, 1.0)):
        for side in (-1, 1):
            t = cyl(f"SubTank_{i}_{side}", (x, side*0.44, -0.06), 0.14, 1.1, tank_m,
                    rot=(math.radians(90), 0, 0))
            _parent(t)
            # end valve: stem + wheel handle on the outer end
            vx = x + (0.58 if i == 2 else -0.58 if i == 0 else 0.58)
            stem = cyl(f"SubValveStem_{i}_{side}", (vx, side*0.44, 0.08), 0.03, 0.1, dark_steel)
            _parent(stem)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.012,
                                             major_segments=16, minor_segments=8,
                                             location=(vx, side*0.44, 0.14))
            wh = bpy.context.active_object; wh.name = f"SubValveWheel_{i}_{side}"
            wh.data.materials.append(brass)
            _parent(wh)
            # gauge on top of the tank: white face + dark rim
            g = cyl(f"SubGauge_{i}_{side}", (x, side*0.44, 0.10), 0.055, 0.03, white_face)
            _parent(g)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.058, minor_radius=0.01,
                                             major_segments=16, minor_segments=8,
                                             location=(x, side*0.44, 0.115),
                                             rotation=(math.radians(90), 0, 0))
            gr = bpy.context.active_object; gr.name = f"SubGaugeRim_{i}_{side}"
            gr.data.materials.append(dark_steel)
            _parent(gr)
    for side in (-1, 1):
        p = cyl(f"SubManifold_{side}", (0, side*0.44, -0.18), 0.028, 2.3, dark_steel,
                rot=(0, math.radians(90), 0))
        _parent(p)
    # --- hatch tower + lid (open = hinged back, dark opening + ladder rungs) ---
    tower = cyl("SubHatchTower", (0.2, 0, 0.38), 0.24, 0.28, dark_steel)
    _parent(tower)
    _ink2 = ink_outline(tower, 0.015)
    if _ink2 is not None:
        _parent(_ink2)
    if open_hatch:
        lid = cyl("SubHatchLid", (-0.08, 0, 0.62), 0.22, 0.06, dark_steel,
                  rot=(0, math.radians(100), 0))
        _parent(lid)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.09, minor_radius=0.014,
                                         major_segments=20, minor_segments=8,
                                         location=(-0.12, 0, 0.66),
                                         rotation=(0, math.radians(100), 0))
        hw = bpy.context.active_object; hw.name = "SubHatchWheel"
        hw.data.materials.append(brass)
        _parent(hw)
        opening = cyl("SubHatchOpening", (0.2, 0, 0.50), 0.19, 0.04,
                      flat_mat("SubInteriorDark", (0.02, 0.02, 0.03, 1), rough=1.0))
        _parent(opening)
        for j, z in enumerate((0.42, 0.32, 0.22)):
            rung = cyl(f"SubLadderRung{j}", (0.2, 0, z), 0.015, 0.3, light_steel,
                       rot=(math.radians(90), 0, 0))
            _parent(rung)
    else:
        lid = cyl("SubHatchLid", (0.2, 0, 0.55), 0.22, 0.06, dark_steel)
        _parent(lid)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.09, minor_radius=0.014,
                                         major_segments=20, minor_segments=8,
                                         location=(0.2, 0, 0.59))
        hw = bpy.context.active_object; hw.name = "SubHatchWheel"
        hw.data.materials.append(brass)
        _parent(hw)
        for j in range(3):
            a = j * math.tau / 3
            sp = box(f"SubHatchSpoke{j}", (0.2 + math.cos(a)*0.045, math.sin(a)*0.045, 0.59),
                     (0.09, 0.015, 0.015), brass, rot=(0, 0, a))
            _parent(sp)
    # --- periscope + snorkel mast + compressed-air tanks ---
    peri = cyl("SubPeriscope", (-0.9, 0, 0.55), 0.045, 0.55, dark_steel)
    _parent(peri)
    _parent(box("SubPeriscopeTop", (-0.9, 0.05, 0.82), (0.05, 0.16, 0.07), dark_steel))
    _parent(cyl("SubSnorkel", (-1.2, 0.12, 0.5), 0.03, 0.4, light_steel))
    for s in (-1, 1):
        at = cyl(f"SubAirTank{s}", (-0.35, s*0.17, 0.40), 0.09, 0.6, yellow,
                 rot=(0, math.radians(90), 0))
        _parent(at)
        _parent(cyl(f"SubAirValve{s}", (0.0, s*0.17, 0.40), 0.03, 0.08, brass,
                    rot=(0, math.radians(90), 0)))
    # --- fins + dive planes ---
    _parent(box("SubTopFin", (-1.55, 0, 0.42), (0.55, 0.05, 0.4), steel, rot=(0, 0, math.radians(8))))
    for s in (-1, 1):
        _parent(box(f"SubSideFin{s}", (-1.55, s*0.32, 0.05), (0.55, 0.4, 0.05), steel, rot=(0, 0, math.radians(s*10))))
        _parent(box(f"SubDivePlane{s}", (1.35, s*0.30, 0.10), (0.4, 0.3, 0.04), steel, rot=(0, 0, math.radians(-s*8))))
    # --- portholes: brass rims + glass, camera side (+Y) ---
    for x in (-0.8, 0.0, 0.8):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.02,
                                         major_segments=24, minor_segments=8,
                                         location=(x, -0.30, 0.08),
                                         rotation=(math.radians(90), 0, 0))
        rim = bpy.context.active_object; rim.name = f"SubPortRim{x}"
        rim.data.materials.append(brass)
        _parent(rim)
        w = cyl(f"SubPort{x}", (x, -0.295, 0.08), 0.105, 0.02, glass, rot=(math.radians(90), 0, 0))
        _parent(w)
    # --- painted stencil "C-BUG" on the hull side (story text in the world) ---
    bpy.ops.object.text_add(location=(-0.2, -0.19, 0.22))
    t = bpy.context.active_object; t.name = "SubLabel_CBUG"
    t.data.body = "C-BUG"; t.data.size = 0.3; t.data.extrude = 0.01
    t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
    t.rotation_euler = (math.radians(40), 0, 0)
    t.data.materials.append(flat_mat("SubLabelMat", (0.92, 0.9, 0.82, 1), rough=0.7))
    _parent(t)
    return parent

def bubbles(loc, n=10):
    # glassy bubbles (transmission) — the old solid pale spheres read as
    # ping-pong balls floating in the water
    bm = bpy.data.materials.new("BubbleGlass")
    bm.use_nodes = True
    bsdf = bm.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.9, 0.97, 1.0, 1)
    bsdf.inputs["Transmission Weight"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.33
    for i in range(n):
        sphere(f"Bubble{i}", (loc[0]+(i % 4)*0.25-0.35, loc[1]+(i//4)*0.3-0.3, loc[2]+i*0.28),
               0.05 + (i % 3)*0.02, bm)

def light_shafts(n=5, color=(0.7, 0.9, 1.0, 1)):
    # narrow faint beams tilted to the sun slant — the old 0.35 m / alpha 0.06
    # shafts read as giant white ribbons across the frame
    m = flat_mat("Shaft", color, emission=color, alpha=0.03)
    for i in range(n):
        s = box(f"Shaft{i}", (-4+i*2.0, -1, 2.5), (0.12, 0.05, 6.0), m,
                rot=(math.radians(-12), math.radians(24), 0))

def sawhorses(x=0.0, y=0.0, z=0.0):
    wood = tex_mat("SawhorseWood", "rough_wood", rough=0.9, scale=1.0)
    for dx in (-1.0, 1.0):
        box("SawhorseTop", (x+dx, y, z+0.62), (0.5, 0.12, 0.08), wood)
        for s in (-1, 1):
            box("SawhorseLeg", (x+dx, y+s*0.18, z+0.3), (0.08, 0.08, 0.62), wood, rot=(math.radians(s*14), 0, 0))

def fence(length=14, y=-4.0):
    """Fence, engineered: planks + 2 rails + posts with caps every 2 m, a GATE on the
    path (gap + gate door ajar on hinges with a latch — the pipe is dragged through
    it in S8), and one loose plank leaning. No ink on fences ."""
    wood = tex_mat("FenceWood", "weathered_planks", rough=0.95, scale=2.0,
                  tint=(1.0, 0.85, 0.7, 1))
    post_m = tex_mat("FencePost", "rough_wood", rough=0.9, scale=1.0)
    n = int(length / 0.32)
    for i in range(n):
        x = -length/2 + i*0.32
        if abs(x) < 1.0:
            continue  # gate gap on the path
        tilt = math.radians(7) if i == n - 4 else 0.0  # one loose plank
        box(f"FencePlank{i}", (x, y, 0.85), (0.3, 0.05, 1.7), wood, rot=(tilt, 0, 0))
    for z in (0.4, 1.3):
        box("FenceRailL", (-length/4 - 0.5, y+0.04, z), (length/2 - 1.0, 0.06, 0.1), wood)
        box("FenceRailR", (length/4 + 0.5, y+0.04, z), (length/2 - 1.0, 0.06, 0.1), wood)
    for x in range(-6, 7, 2):
        if abs(x) < 1.0:
            continue
        box(f"FencePost{x}", (x, y, 0.95), (0.14, 0.14, 1.9), post_m)
        box(f"FencePostCap{x}", (x, y, 1.95), (0.2, 0.2, 0.08), post_m)
    # gate: frame + planks, ajar on hinges, latch
    gate_m = tex_mat("GateWood", "weathered_planks", rough=0.95, scale=1.5,
                     tint=(0.9, 0.85, 0.75, 1))
    gate = box("Gate", (-0.55, y-0.35, 0.85), (1.7, 0.06, 1.6), gate_m, rot=(0, 0, math.radians(-18)))
    box("GateLatch", (-1.35, y-0.15, 1.2), (0.12, 0.08, 0.2),
        flat_mat("GateLatch", (0.2, 0.2, 0.2, 1), rough=0.4, metallic=0.7))

def yard_dressing(seed=1, footprints=True, berm_tint=(0.5, 0.9, 0.35, 1)):
    """Ground-meets-fence berm + leaves/debris + footprints (yard sets 01/02/12/13).
    The berm guarantees continuous ground into the fence base: no gap, no
    sky-coloured band, no hollow before the fence (producer verdict on the
    open-code test). Leaves/twigs/footprints make the lawn lived-in, not flat."""
    import random
    rnd = random.Random(seed)
    berm_m = tex_mat("FenceBerm", "leafy_grass", rough=1.0, scale=3.0, tint=berm_tint)
    box("FenceBerm", (0, 6.0, 0.075), (16, 0.8, 0.15), berm_m)
    leaf_cols = [(0.35, 0.25, 0.12, 1), (0.45, 0.32, 0.14, 1), (0.22, 0.32, 0.14, 1)]
    for i in range(24):
        x = rnd.uniform(-6, 6); y = rnd.uniform(-4, 5.4)
        if -1.5 < x < 1.9 and -0.9 < y < 2.5:
            continue  # keep the dirt patch clear
        cyl(f"Leaf{i}", (x, y, 0.015), rnd.uniform(0.03, 0.06), 0.01,
            flat_mat(f"LeafMat{i % 3}", leaf_cols[i % 3], rough=1.0))
    for i in range(6):
        x = rnd.uniform(-5, 5); y = rnd.uniform(-3, 5)
        cyl(f"Twig{i}", (x, y, 0.02), 0.015, 0.3,
            flat_mat("Twig", (0.35, 0.28, 0.2, 1), rough=1.0),
            rot=(math.radians(90), 0, rnd.uniform(0, 6.28)))
    if footprints:
        for i in range(9):
            y = 0.5 + i * 0.35
            x = -0.2 if i % 2 == 0 else 0.6
            box(f"Footprint{i}", (x, y, 0.02), (0.12, 0.22, 0.01),
                flat_mat("Footprint", (0.3, 0.24, 0.18, 1), rough=1.0))

def house():
    """The parents' suburban house, FULLY engineered — not half-built: stone
    foundation, plaster walls with corner trim, pitched roof with shingle courses +
    ridge cap + chimney + gutters + downspout, framed windows with muntins +
    shutters + sills, front door with frame + porch roof on posts + lantern + stone
    steps, and a slab path to the camera. Reads as a real house from every angle
    the yard cameras see (front + sides)."""
    plaster = tex_mat("HousePlaster", "white_plaster_rough_01", rough=0.9, scale=3.0,
                     tint=(1.0, 0.9, 0.75, 1))
    brick = tex_mat("HouseBrick", "castle_brick_01", rough=0.95, scale=2.0)
    roof_m = tex_mat("HouseRoof", "weathered_plank_siding", rough=0.9, scale=2.0,
                     tint=(0.4, 0.22, 0.16, 1))
    trim_m = flat_mat("HouseTrim", (0.93, 0.92, 0.88, 1), rough=0.7)
    shutter_m = flat_mat("HouseShutter", (0.2, 0.35, 0.22, 1), rough=0.85)
    # foundation + body + corner trim
    box("HouseFoundation", (0, 9.5, 0.25), (9.4, 5.4, 0.5), brick)
    body = box("House", (0, 9.5, 1.9), (9.0, 5.0, 3.8), plaster)
    ink_outline(body, 0.03)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("HouseCornerTrim", (sx*4.45, 9.5+sy*2.45, 1.9), (0.16, 0.16, 3.8), trim_m)
    # roof: eave slab + 2 pitched slabs + ridge cap + shingle courses + chimney
    box("HouseRoof", (0, 9.5, 4.15), (9.6, 5.6, 0.3), roof_m)
    slab1 = box("RoofSlabL", (0, 8.2, 4.55), (9.8, 3.1, 0.14), roof_m, rot=(math.radians(28), 0, 0))
    slab2 = box("RoofSlabR", (0, 10.8, 4.55), (9.8, 3.1, 0.14), roof_m, rot=(math.radians(-28), 0, 0))
    ink_outline(slab1, 0.02); ink_outline(slab2, 0.02)
    box("RoofRidge", (0, 9.5, 5.05), (9.8, 0.3, 0.16),
        flat_mat("Ridge", (0.35, 0.18, 0.14, 1), rough=0.9))
    shingle_m = tex_mat("HouseShingle", "weathered_plank_siding", rough=0.95, scale=2.0, tint=(0.35, 0.2, 0.14, 1))
    for si, z in enumerate((4.35, 4.6, 4.85)):
        for sgn, y in ((1, 8.55), (-1, 10.45)):
            box(f"ShingleCourse{si}_{sgn}", (0, y, z), (9.7, 0.55, 0.06), shingle_m,
                rot=(math.radians(sgn*28), 0, 0))
    box("HouseChimney", (3.0, 10.6, 5.4), (0.8, 0.8, 1.6), brick)
    box("HouseChimneyCap", (3.0, 10.6, 6.25), (1.0, 1.0, 0.12),
        flat_mat("ChimneyCap", (0.4, 0.38, 0.36, 1), rough=0.9))
    # gutters along both eaves + downspout at the right corner
    for y in (6.85, 12.15):
        cyl("HouseGutter", (0, y, 4.05), 0.07, 9.6,
            flat_mat("Gutter", (0.75, 0.75, 0.72, 1), rough=0.5, metallic=0.5),
            rot=(0, math.radians(90), 0))
    cyl("HouseDownspout", (4.45, 6.9, 2.0), 0.06, 4.0,
        flat_mat("Gutter2", (0.75, 0.75, 0.72, 1), rough=0.5, metallic=0.5))
    # windows: frame + glass + muntin cross + shutters + sill (front x2, side x1)
    win_m = glass_mat("HouseWindow")
    for x in (-2.8, 2.8):
        box("HouseWindowFrame", (x, 6.98, 2.1), (1.4, 0.06, 1.4), trim_m)
        box("HouseWindow", (x, 6.93, 2.1), (1.2, 0.08, 1.2), win_m)
        box("HouseMuntinV", (x, 6.90, 2.1), (0.05, 0.04, 1.2), trim_m)
        box("HouseMuntinH", (x, 6.90, 2.1), (1.2, 0.04, 0.05), trim_m)
        box("HouseSill", (x, 6.94, 1.42), (1.5, 0.16, 0.08), trim_m)
        for s in (-1, 1):
            box("HouseShutter", (x + s*0.85, 6.95, 2.1), (0.35, 0.06, 1.3), shutter_m)
    # front door: frame + green door + knob + porch roof on posts + lantern + steps
    box("HouseDoorFrame", (0, 6.98, 1.35), (1.3, 0.06, 2.5), trim_m)
    door = box("HouseDoor", (0, 6.93, 1.35), (1.0, 0.08, 2.2),
               flat_mat("Door", (0.3, 0.45, 0.25, 1), rough=0.8))
    sphere("HouseDoorknob", (0.38, 6.9, 1.3), 0.05,
           flat_mat("Doorknob", (0.8, 0.65, 0.25, 1), rough=0.3, metallic=0.8))
    panel_m = flat_mat("DoorPanel", (0.22, 0.36, 0.19, 1), rough=0.8)
    for px in (-0.22, 0.22):
        box("HouseDoorPanel", (px, 6.88, 1.35), (0.34, 0.02, 0.9), panel_m)
    box("HouseDoorPanelTop", (0, 6.88, 2.0), (0.8, 0.02, 0.25), panel_m)
    for sx in (-1, 1):
        box("PorchPost", (sx*0.9, 6.3, 1.15), (0.12, 0.12, 2.3),
            tex_mat("PorchWood", "rough_wood", rough=0.9, scale=1.0))
    box("PorchRoof", (0, 6.35, 2.4), (2.2, 1.2, 0.1), roof_m, rot=(math.radians(12), 0, 0))
    box("PorchLantern", (0.75, 6.9, 2.2), (0.14, 0.14, 0.22),
        flat_mat("PorchLantern", (0.15, 0.12, 0.1, 1), rough=0.6,
                 emission=(1.0, 0.7, 0.35, 1)))
    for i, (z, w) in enumerate(((0.08, 1.6), (0.2, 1.9))):
        box(f"HouseStep{i}", (0, 6.55, z), (w, 0.7, 0.16),
            tex_mat("HouseStep", "castle_brick_01", rough=0.95, scale=1.0))
    # slab path from the steps toward the camera
    path_m = tex_mat("HousePath", "castle_brick_01", rough=1.0, scale=1.0, tint=(0.5, 0.42, 0.35, 1))
    for i, y in enumerate((5.2, 3.9, 2.6, 1.3)):
        box(f"PathSlab{i}", (0.15 if i % 2 else -0.15, y, 0.03), (1.3, 1.1, 0.06), path_m)
    return body

# ---------------------------------------------------------------- sets (v2)
# Every still is rendered FROM its shot camera (phase2_camera_design.md).
# Light per set: one hard sun/moon + bounce_fill 0.4x at 60 deg + practicals.
# one_shadow_check() runs in the main block after every build.
RIG_DIR = os.path.join(ROOT, "cards")
KARL_TEEN = os.path.join(RIG_DIR, "karl_teen.png")
KEVIN_WELDER = os.path.join(RIG_DIR, "kevin_welder.png")
MARTIN_OFFICER = os.path.join(RIG_DIR, "martin_officer.png")
SUNSET_GRAD = ((1.0, 0.55, 0.2, 1), (0.95, 0.45, 0.35, 1), (0.35, 0.25, 0.55, 1))
DAY_GRAD = ((0.85, 0.9, 1.0, 1), (0.7, 0.8, 1.0, 1), (0.55, 0.7, 1.0, 1))  # horizon, mid, overhead

def set_backyard_day():
    """S1/S4/S6/S8 — backyard day. Shot camera S1 land key (INSERT on the pipe)."""
    sc = clean()
    sc.view_settings.exposure = 0.3
    world_hdri(DAY_HDRI, strength=0.9, sat=1.4, grad=DAY_GRAD)
    ground_blend(size=46, tint=(0.45, 1.0, 0.3, 1))
    bpy.ops.mesh.primitive_plane_add(size=3.5, location=(0.2, 0.8, 0.01))
    d = bpy.context.active_object; d.name = "DirtPatch"
    d.data.materials.append(tex_mat("DirtPatch", "park_dirt", scale=2.0, tint=(0.85, 0.8, 0.75, 1)))
    # drag marks in the dirt where the pipe is hauled
    for i, x in enumerate((-0.4, 0.2, 0.8)):
        box(f"DragMark{i}", (x, 1.5, 0.02), (0.18, 9.0, 0.02),
            flat_mat(f"Drag{i}", (0.35, 0.28, 0.2, 1), rough=1.0))
    sun("Sun", 8.0, (1.0, 0.93, 0.82, 1), 35, -35)
    fill("BounceFill", 2.4, (0.75, 0.85, 1.0, 1), 145, 22)
    haze_box((0, 0, 6), (40, 40, 10), 0.0006, (1.0, 0.9, 0.75, 1))
    house(); fence(16, y=6.0)
    hills()
    grass_scatter(48, 36, region=((-6, 6), (-4, 6)), avoid=((-2.5, 2.5), (-1, 3)), seed=1, fence_row=True)
    yard_dressing(seed=1)
    build_pipe(loc=(0.2, 0.8, 0.35), rot_z=math.radians(12))
    sawhorses(2.8, -1.0)
    # toolbox (box + handle + latch) + garden hose coil + watering can (PH)
    box("Toolbox", (3.0, -2.2, 0.15), (0.55, 0.3, 0.3),
        tex_mat("ToolboxMetal", "rusty_metal_04", rough=0.7, scale=1.0, tint=(0.55, 0.5, 0.45, 1)))
    box("ToolboxHandle", (3.0, -2.2, 0.36), (0.3, 0.05, 0.06),
        flat_mat("ToolboxHandle", (0.2, 0.2, 0.2, 1), rough=0.5, metallic=0.6))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.45, minor_radius=0.07, location=(-3.5, 3.0, 0.08),
                                     rotation=(math.radians(90), 0, 0))
    hose = bpy.context.active_object; hose.name = "HoseCoil"
    hose.data.materials.append(flat_mat("Hose", (0.15, 0.35, 0.15, 1), rough=0.9))
    objs = import_gltf("wooden_crate_01", "wooden_crate_01_1k.gltf"); place_gltf(objs, (3.4, 2.2, 0), 1.2)
    objs = import_gltf("barrel_03", "barrel_03_1k.gltf"); place_gltf(objs, (-3.2, 2.4, 0), 1.0)
    objs = import_gltf("dl_ph_models/street_lamp_01", "street_lamp_01_1k.gltf"); place_gltf(objs, (-4.2, -3.8, 0), 1.0)
    objs = import_gltf("dl_ph_models/watering_can_metal_01", "watering_can_metal_01_1k.gltf"); place_gltf(objs, (-2.5, 3.5, 0), 1.0)
    camera("Cam", (3.4, -4.6, 1.75), (0.2, 0.8, 0.7), lens=35)
    card(KARL_TEEN, (1.6, 0.8, 0), height=1.55)
    return sc

def set_backyard_night():
    """S9/S10 — backyard night welding. Moon + sky_fill, exposure 0.95, warm practicals."""
    sc = clean()
    sc.view_settings.exposure = 1.05
    world_hdri(NIGHT_HDRI, strength=0.5, sat=1.25, tint=(0.3, 0.35, 0.6, 1))
    ground_blend(size=46, tint=(0.35, 0.45, 0.6, 1))
    sun("Moon", 4.2, (0.72, 0.8, 1.0, 1), 32, 140, angle=0.01)
    fill("SkyFill", 0.7, (0.48, 0.57, 0.85, 1), 320, 22)
    haze_box((0, 0, 6), (40, 40, 10), 0.0006, (0.6, 0.65, 0.85, 1))
    sun_disc(140, 32, 60, 2.2, (1.0, 0.95, 0.85, 1), 5.0)
    house(); fence(16, y=6.0)
    grass_scatter(16, 18, region=((-6, 6), (-4, 6)), avoid=((-2.5, 2.5), (-1, 3)), seed=2, fence_row=True)
    yard_dressing(seed=2, footprints=False, berm_tint=(0.25, 0.35, 0.45, 1))
    sawhorses(-1.0, 0.5); sawhorses(1.0, 0.5)
    build_sub(loc=(0, 0.5, 0.95), yaw_deg=5, pitch_deg=0)
    # welding glow: practical point + spark burst at the hull + work light on tripod
    point("WeldGlow", 60, (1.0, 0.6, 0.15, 1), (-0.9, 0.9, 1.2), radius=0.3)
    spark_m = flat_mat("Spark", (1, 1, 1, 1), emission=(1.0, 0.75, 0.3, 1))
    for i in range(10):
        sphere(f"Spark{i}", (-0.9 + (i % 4)*0.12, 0.9 + (i//4)*0.1, 1.05 + i*0.06), 0.03, spark_m)
    cyl("WorkLightPole", (2.6, -1.2, 1.0), 0.04, 2.0,
        flat_mat("WorkLightPole", (0.2, 0.2, 0.2, 1), rough=0.5, metallic=0.6))
    box("WorkLightHead", (2.6, -1.2, 2.05), (0.22, 0.15, 0.18),
        flat_mat("WorkLightHead", (0.15, 0.15, 0.15, 1), emission=(0.6, 0.45, 0.25, 1)))
    point("WorkLight", 40, (1.0, 0.75, 0.45, 1), (2.6, -1.2, 2.0), radius=0.4)
    point("HouseWindowGlow", 15, (1.0, 0.65, 0.3, 1), (-2.8, 6.5, 2.1), radius=0.5)
    objs = import_gltf("Lantern_01", "Lantern_01_1k.gltf"); place_gltf(objs, (2.2, -0.6, 0.62), 1.0)
    point("LanternLight", 25, (1.0, 0.65, 0.3, 1), (2.2, -0.6, 1.0), radius=0.4)
    objs = import_gltf("barrel_03", "barrel_03_1k.gltf"); place_gltf(objs, (-3.2, 2.4, 0), 1.0)
    camera("Cam", (4.2, -6.2, 2.0), (0, 0.6, 1.0), lens=35)
    card(KARL_TEEN, (1.4, 1.6, 0), height=1.55)
    return sc

def set_metal_shop():
    """S2 — metal shop, warm interior. Shot camera S2 land key (INSERT on the pipe)."""
    sc = clean()
    sc.view_settings.exposure = 0.9
    world_hdri(DAY_HDRI, strength=1.0, sat=1.0)
    ground("dirt_floor", size=20, scale=4.0, tint=(1.08, 0.92, 0.76, 1))
    wall_m = tex_mat("ShopWall", "rough_wood", rough=0.95, scale=3.0, tint=(1.08, 0.92, 0.76, 1))
    box("ShopBackWall", (0, 6, 2.0), (14, 0.3, 4.0), wall_m)
    box("ShopSideWallL", (-7, 0, 2.0), (0.3, 12, 4.0), wall_m)
    box("ShopSideWallR", (7, 0, 2.0), (0.3, 12, 4.0), wall_m)
    # ceiling beams + hanging "METAL WORKS" sign + pegboard with tools
    beam_m = tex_mat("ShopBeam", "rough_wood", rough=0.9, scale=2.0, tint=(0.82, 0.78, 0.72, 1))
    for x in (-4.5, 0.0, 4.5):
        box("ShopBeam", (x, 0, 3.9), (0.25, 12, 0.25), beam_m)
    # ceiling over the BACK half only (y 0..6) — a full ceiling + the low sun left
    # the interior nearly black; the open front half lets the sun in over the counter
    box("ShopCeiling", (0, 3, 4.05), (14, 6, 0.15), wall_m)
    box("ShopSignBoard", (0, 5.8, 3.2), (3.4, 0.08, 0.8),
        tex_mat("ShopSignWood", "rough_wood", rough=0.9, scale=1.0, tint=(0.85, 0.75, 0.6, 1)))
    text_sign("METAL WORKS", (0, 5.72, 3.2), size=0.35, color=(0.12, 0.1, 0.08, 1), facing="-Y")
    box("Pegboard", (-3.5, 5.8, 2.2), (3.0, 0.08, 1.6),
        tex_mat("Pegboard", "rough_wood", rough=0.95, scale=1.0, tint=(0.65, 0.55, 0.45, 1)))
    rust = tex_mat("ToolMetal", "rusty_metal_04", rough=0.7, scale=1.5)
    wood = tex_mat("ShelfWood", "rough_wood", rough=0.9, scale=2.0)
    for i, (x, kind) in enumerate(((-4.4, "wrench"), (-3.8, "hammer"), (-3.2, "wrench"), (-2.6, "saw"))):
        if kind == "wrench":
            box(f"PegTool{i}", (x, 5.75, 2.3), (0.12, 0.08, 0.7), rust)
        elif kind == "hammer":
            box(f"PegTool{i}", (x, 5.75, 2.35), (0.14, 0.08, 0.5), wood)
            box(f"PegToolHead{i}", (x, 5.75, 2.6), (0.3, 0.1, 0.16), rust)
        else:
            box(f"PegTool{i}", (x, 5.75, 2.3), (0.5, 0.06, 0.3), rust)
    sun("Sun", 9.5, (1.0, 0.88, 0.7, 1), 50, -70)  # warm light over the front, down onto the counter
    fill("WarmFill", 4.5, (1.0, 0.9, 0.75, 1), 250, 22)
    haze_box((0, 0, 2), (12, 10, 4), 0.002, (1.0, 0.9, 0.75, 1))
    motes((0, 0, 2), (8, 8, 3), 20, (1.0, 0.85, 0.6, 1), seed=4)
    cherry = tex_mat("CounterWood", "lacquered_cherry_wood", rough=0.4, scale=2.0, tint=(0.9, 0.95, 1.0, 1))
    counter = box("Counter", (0, 0.8, 0.55), (4.6, 1.1, 1.1), cherry)
    ink_outline(counter, 0.02)
    box("CounterTop", (0, 0.8, 1.12), (4.8, 1.3, 0.08), cherry)
    build_pipe(loc=(0, 0.8, 1.35), rot_z=math.radians(90))
    # money stack on the counter + workbench with vise on the right wall
    green = flat_mat("Money", (0.35, 0.55, 0.3, 1), rough=0.8)
    for i in range(3):
        box(f"BillStack{i}", (1.9, 0.8, 1.2 + i*0.03), (0.35, 0.16, 0.03), green)
    box("Workbench", (6.2, -1.0, 0.45), (1.2, 3.0, 0.9), wood)
    box("ViseBase", (6.2, -2.2, 0.95), (0.3, 0.4, 0.15), rust)
    box("ViseJaw", (6.2, -2.2, 1.1), (0.3, 0.08, 0.25), rust)
    for z in (1.6, 2.5):
        box("Shelf", (0, 5.7, z), (6.0, 0.4, 0.08), wood)
        for i, x in enumerate((-2.2, -1.1, 0.0, 1.1, 2.2)):
            box(f"Tool{i}_{z}", (x, 5.7, z+0.25), (0.18, 0.18, 0.5), rust if i % 2 else wood)
    # oil stain under the counter
    bpy.ops.mesh.primitive_circle_add(vertices=24, radius=0.7, location=(0.5, 0.8, 0.015))
    stain = bpy.context.active_object; stain.name = "OilStain"
    stain.data.materials.append(flat_mat("OilStain", (0.08, 0.07, 0.06, 1), rough=0.4, alpha=0.6))
    objs = import_gltf("Lantern_01", "Lantern_01_1k.gltf"); place_gltf(objs, (-2.0, 0.8, 1.16), 0.9)
    point("LanternLight", 70, (1.0, 0.8, 0.6, 1), (-2.0, 0.8, 1.5), radius=0.4)
    # hanging bulb over the counter (the shop's work light)
    cyl("CounterBulbCord", (0, 0.8, 3.5), 0.015, 1.0,
        flat_mat("BulbCord", (0.1, 0.1, 0.1, 1), rough=0.8))
    sphere("CounterBulb", (0, 0.8, 3.0), 0.07,
           flat_mat("CounterBulbMat", (1.0, 0.85, 0.6, 1), emission=(1.0, 0.8, 0.5, 1)))
    point("CounterBulbLight", 70, (1.0, 0.85, 0.6, 1), (0, 0.8, 2.9), radius=0.4)
    sphere("BenchBulb", (6.2, -1.0, 3.0), 0.07,
           flat_mat("BenchBulbMat", (1.0, 0.85, 0.6, 1), emission=(1.0, 0.8, 0.5, 1)))
    point("BenchBulbLight", 45, (1.0, 0.85, 0.6, 1), (6.2, -1.0, 2.9), radius=0.4)
    objs = import_gltf("barrel_03", "barrel_03_1k.gltf"); place_gltf(objs, (5.2, 4.0, 0), 1.0)
    camera("Cam", (6.2, -2.5, 2.2), (0, 0.8, 1.1), lens=35)
    card(KEVIN_WELDER, (-2.5, 0.0, 0), height=1.75)
    return sc

def set_icecream_shop():
    """S7 — ice-cream shop, bright interior. Shot camera S7 land key."""
    sc = clean()
    sc.view_settings.exposure = 0.12
    world_hdri(DAY_HDRI, strength=0.7, sat=1.4, grad=DAY_GRAD)
    ground("white_plaster_rough_01", size=16, scale=4.0, tint=(1.0, 0.38, 0.2, 1))
    wall_m = glass_mat("ShopWallRose", (0.78, 0.2, 0.3, 1), (0.68, 0.13, 0.23, 1))
    box("ShopBackWall", (0, 5, 2.0), (12, 0.3, 4.0), wall_m)
    box("ShopSideWallL", (-6, 0, 2.0), (0.3, 10, 4.0), wall_m)
    box("ShopSideWallR", (6, 0, 2.0), (0.3, 10, 4.0), wall_m)
    # NO ceiling (it blocked the light and made the shop nearly black) — instead the
    # back wall is raised to 5.5 m so the sky does not show above it
    box("ShopBackWallTall", (0, 5, 4.75), (12, 0.3, 1.5), wall_m)
    # wainscot strip + "ICE CREAM" painted sign + shelf with jars
    box("Wainscot", (0, 4.82, 0.7), (12, 0.06, 1.4),
        glass_mat("WainscotTeal", (0.01, 0.32, 0.4, 1), (0.01, 0.2, 0.3, 1)))
    text_sign("ICE CREAM", (-1.0, 4.8, 3.75), size=0.3, color=(0.75, 0.2, 0.25, 1), facing="-Y")
    box("JarShelf", (2.5, 4.8, 2.0), (4.0, 0.35, 0.07),
        tex_mat("JarShelfWood", "rough_wood", rough=0.9, scale=1.0))
    jar_cols = [(0.9, 0.3, 0.3, 1), (0.9, 0.7, 0.2, 1), (0.5, 0.8, 0.4, 1), (0.85, 0.6, 0.9, 1)]
    for i, x in enumerate((1.0, 1.9, 2.8, 3.7)):
        cyl(f"Jar{i}", (x, 4.8, 2.2), 0.14, 0.35,
            flat_mat(f"JarGlass{i}", (0.9, 0.95, 1.0, 1), rough=0.1, alpha=0.4))
        cyl(f"JarFill{i}", (x, 4.8, 2.12), 0.11, 0.2, flat_mat(f"JarFill{i}", jar_cols[i], rough=0.6))
    sun("Sun", 9.0, (1.0, 0.97, 0.9, 1), 55, -15)
    fill("BrightFill", 4.0, (1.0, 0.98, 0.92, 1), 250, 22)
    haze_box((0, 0, 2), (11, 9, 4), 0.002, (1.0, 0.97, 0.9, 1))
    for x in (-2.0, 2.0):
        # cord + shade so the pendant reads as a lamp, not a floating white ball
        cyl(f"PendantCord{x}", (x, 0.6, 3.5), 0.015, 1.0,
            flat_mat("PendantCord", (0.1, 0.1, 0.1, 1), rough=0.8))
        cone(f"PendantShade{x}", (x, 0.6, 3.15), 0.16, 0.18,
             flat_mat("PendantShade", (0.2, 0.25, 0.3, 1), rough=0.5, metallic=0.4))
        sphere(f"Pendant{x}", (x, 0.6, 3.0), 0.12,
               flat_mat("Pendant", (1.0, 0.95, 0.8, 1), emission=(1.0, 0.9, 0.7, 1)))
        point(f"PendantLight{x}", 25, (1.0, 0.9, 0.7, 1), (x, 0.6, 2.9), radius=0.3)
    cherry = tex_mat("CounterWood", "lacquered_cherry_wood", rough=0.35, scale=2.0, tint=(1.15, 0.72, 0.68, 1))
    counter = box("Counter", (0, 0.6, 0.55), (5.2, 1.0, 1.1), cherry)
    ink_outline(counter, 0.02)
    box("CounterTop", (0, 0.6, 1.12), (5.4, 1.2, 0.08),
        flat_mat("CounterTop", (0.85, 0.32, 0.38, 1), rough=0.3))
    cone_m = flat_mat("Cone", (0.85, 0.6, 0.3, 1), rough=0.8)
    scoop_cols = [(0.9, 0.35, 0.45, 1), (0.3, 0.7, 0.45, 1), (0.45, 0.28, 0.15, 1)]
    for i, x in enumerate((-1.6, -0.9, -0.2)):
        cone(f"Cone{i}", (x, 0.6, 1.3), 0.11, 0.28, cone_m, rot=(math.radians(180), 0, 0))
        sphere(f"Scoop{i}", (x, 0.6, 1.48), 0.12, flat_mat(f"Scoop{i}", scoop_cols[i], rough=0.6))
    # tip jar: short glass jar, coins visible above the rim (the submarine fund)
    glass = flat_mat("JarGlass", (0.9, 0.95, 1.0, 1), rough=0.1, alpha=0.4)
    cyl("TipJar", (1.6, 0.6, 1.28), 0.16, 0.25, glass)
    gold = flat_mat("Coins", (0.9, 0.75, 0.25, 1), rough=0.3, metallic=0.8)
    for i in range(7):
        cyl(f"Coin{i}", (1.6 + (i % 3)*0.07 - 0.07, 0.6 + (i//3)*0.07 - 0.03, 1.34 + i*0.015),
            0.05, 0.015, gold)
    # menu board with flavour list (painted into the world) + napkin dispenser
    board = box("MenuBoard", (-3.2, 4.8, 2.6), (2.6, 0.08, 1.6),
                flat_mat("MenuBoard", (0.05, 0.25, 0.3, 1), rough=0.9))
    text_sign("VANILLA  CHOC  MINT", (-3.2, 4.74, 2.75), size=0.2, color=(0.95, 0.92, 0.85, 1), facing="-Y")
    text_sign("STRAWBERRY  $1", (-3.2, 4.74, 2.35), size=0.2, color=(0.95, 0.92, 0.85, 1), facing="-Y")
    box("NapkinDispenser", (2.2, 0.6, 1.3), (0.25, 0.18, 0.3),
        flat_mat("Napkin", (0.85, 0.85, 0.8, 1), rough=0.5, metallic=0.4))
    for x in (-1.5, 0.5, 2.5):
        objs = import_gltf("painted_wooden_stool", "painted_wooden_stool_1k.gltf")
        place_gltf(objs, (x, -1.6, 0), 1.0)
    objs = import_gltf("ceramic_vase_02", "ceramic_vase_02_1k.gltf"); place_gltf(objs, (2.4, 0.6, 1.16), 0.8)
    camera("Cam", (4.0, -5.5, 2.2), (-0.4, 0.6, 1.3), lens=35)
    card(KARL_TEEN, (-1.2, -1.2, 0), height=1.55)
    return sc

def set_underwater_day():
    """S11/S12 — underwater day-blue. Sub NOSE-DOWN 25 deg, gliding DOWN, bubbles UP."""
    sc = clean()
    sc.view_settings.exposure = 0.55
    world_color((0.03, 0.19, 0.39, 1), strength=1.0)
    ground(None, size=40, color=(0.35, 0.3, 0.22, 1))
    bpy.context.active_object.data.materials.clear()
    bpy.context.active_object.data.materials.append(tex_mat("Seabed", "park_dirt", scale=6.0, tint=(0.25, 0.38, 0.52, 1)))
    sun("SunThroughWater", 9.0, (0.5, 0.75, 1.0, 1), 60, -30, angle=0.15)
    fill("WaterFill", 4.0, (0.3, 0.55, 0.8, 1), 150, 22)
    haze_box((0, 0, 2.5), (24, 24, 8), 0.002, (0.05, 0.3, 0.6, 1))
    light_shafts(n=5)
    motes((0, 0, 2.5), (8, 8, 4), 50, (0.7, 0.85, 1.0, 1), seed=5)
    kelp(18, seed=1)
    objs = import_gltf("boulder_01", "boulder_01_1k.gltf"); place_gltf(objs, (-4.5, -2.0, 0), 1.6)
    objs = import_gltf("rock_07", "rock_07_1k.gltf"); place_gltf(objs, (4.2, -1.5, 0), 1.2)
    objs = import_gltf("stone_01", "stone_01_1k.gltf"); place_gltf(objs, (2.8, 2.8, 0), 1.0)
    build_sub(loc=(0, 0, 1.6), yaw_deg=8, pitch_deg=25)
    bubbles((0.8, 0.4, 1.9), 16)
    paper = flat_mat("Paper", (0.95, 0.95, 0.9, 1), rough=0.7)
    box("PaperPlane", (1.8, 1.2, 2.1), (0.5, 0.02, 0.3), paper, rot=(0, math.radians(20), math.radians(-12)))
    fish_m = flat_mat("Fish", (0.65, 0.75, 0.85, 1), rough=0.6)
    for i, (x, y, z) in enumerate([(-2.8, 1.8, 2.8), (3.0, -1.2, 1.4)]):
        sphere(f"FishBody{i}", (x, y, z), 0.14, fish_m, scale=(1.8, 0.6, 0.8))
        cone(f"FishTail{i}", (x - 0.28, y, z), 0.1, 0.2, fish_m, rot=(0, math.radians(-90), 0))
    camera("Cam", (5.5, -8.0, 3.0), (0, 0, 1.6), lens=35)
    return sc

def set_florida_coast():
    """S14/S15/S18 — Florida coast surface. Shot camera S14 land key (WS)."""
    sc = clean()
    world_hdri(DAY_HDRI, strength=0.7, sat=1.4, grad=DAY_GRAD)
    ocean(70, color=(0.01, 0.16, 0.34, 1), rough=0.1)
    sun("Sun", 8.5, (1.0, 0.96, 0.88, 1), 55, -30)
    fill("BounceFill", 3.4, (0.75, 0.85, 1.0, 1), 150, 22)
    haze_box((0, 0, 6), (44, 44, 10), 0.0006, (1.0, 0.95, 0.85, 1))
    bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 26, 0.15))
    shore = bpy.context.active_object; shore.name = "Shore"
    shore.scale = (2.0, 0.42, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    shore.data.materials.append(sand_mat("ShoreSand", base=(0.45, 0.38, 0.28, 1)))
    hills(color=(0.2, 0.35, 0.2, 1), dist=30, n=5)
    # separate hill mounds behind the shore (the ring torus alone reads as a
    # flat green wall); flattened spheres, varied heights
    hill_m = flat_mat("CoastHill", (0.18, 0.32, 0.18, 1), rough=1.0)
    for hx, hy, hr, hz in ((-12, 29, 6, 1.2), (0, 31, 8, 2.2), (12, 29, 5, 1.0)):
        sphere(f"CoastHill{hx}", (hx, hy, 0), hr, hill_m, scale=(1, 1, hz / hr))
    build_sub(loc=(0, 0, 0.45), yaw_deg=45, pitch_deg=0)
    # wake rings around the sub + orange buoy
    ring_m = flat_mat("Wake", (0.9, 0.95, 1.0, 1), rough=0.2, alpha=0.15)
    for i, r in enumerate((1.4, 2.0, 2.8)):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.03, location=(0, 0, 0.12))
        o = bpy.context.active_object; o.name = f"Wake{i}"
        o.data.materials.append(ring_m)
    cone("Buoy", (3.5, 2.5, 0.35), 0.25, 0.6, flat_mat("Buoy", (0.95, 0.4, 0.1, 1), rough=0.6))
    sphere("BuoyTop", (3.5, 2.5, 0.75), 0.08, flat_mat("BuoyTop", (0.95, 0.4, 0.1, 1), rough=0.6))
    build_boat(loc=(-4, 2.5, 0), rot_z=math.radians(25))
    build_boat(loc=(2.8, 2.2, 0), rot_z=math.radians(-140))
    build_boat(loc=(-1.5, 8, 0), rot_z=math.radians(100))
    camera("Cam", (6, -10, 2.4), (0, 1.5, 0.5), lens=32)
    return sc

def set_coastguard_deck():
    """S16/S17 — Coast Guard deck, harsh day. Shot camera S16 land key (MCU on book)."""
    sc = clean()
    world_hdri(DAY_HDRI, strength=0.9, sat=1.4, grad=DAY_GRAD)
    ocean(70, color=(0.01, 0.14, 0.34, 1), rough=0.1)
    sun("Sun", 9.0, (1.0, 0.97, 0.9, 1), 65, -25)  # harsh midday
    fill("BounceFill", 3.6, (0.8, 0.88, 1.0, 1), 155, 22)
    haze_box((0, 0, 6), (44, 44, 10), 0.0006, (1.0, 0.97, 0.9, 1))
    planks = tex_mat("DeckPlanks", "weathered_planks", rough=0.9, scale=2.0, tint=(1.35, 0.75, 0.45, 1))
    deck = box("Deck", (0, 0, 0.15), (7.0, 4.0, 0.3), planks)
    ink_outline(deck, 0.02)
    # cabin wall behind the deck (white, window, door) + rail + life ring + rope coil
    cabin_m = glass_mat("CabinWallBlue", (0.25, 0.45, 0.8, 1), (0.15, 0.35, 0.72, 1))
    box("CabinWall", (0, 1.9, 1.5), (7.0, 0.2, 2.4), cabin_m)
    # orange Coast Guard stripe along the cabin wall
    box("CabinStripe", (0, 1.78, 1.0), (7.0, 0.06, 0.25),
        flat_mat("CGOrange", (0.85, 0.3, 0.05, 1), rough=0.6))
    box("CabinWindowFrame", (-1.5, 1.78, 1.8), (1.35, 0.06, 1.05),
        flat_mat("WindowFrame", (0.15, 0.15, 0.14, 1), rough=0.5))
    box("CabinWindow", (-1.5, 1.76, 1.8), (1.2, 0.06, 0.9), glass_mat("CabinGlass"))
    box("CabinDoorFrame", (1.8, 1.78, 1.2), (1.05, 0.06, 1.95),
        flat_mat("DoorFrame", (0.15, 0.15, 0.14, 1), rough=0.5))
    box("CabinDoor", (1.8, 1.78, 1.2), (0.9, 0.06, 1.8),
        flat_mat("CabinDoor", (0.1, 0.16, 0.32, 1), rough=0.6))
    # (awning removed — it shaded the deck and its flat blue underside broke the
    # no-flat-colours rule; the wall carries the blue instead)
    white = flat_mat("RailNavy", (0.08, 0.18, 0.4, 1), rough=0.5)
    for x in (-3.4, -1.7, 0.0, 1.7, 3.4):
        box("RailPost", (x, -1.9, 1.0), (0.08, 0.08, 1.4), white)
    box("RailTop", (0, -1.9, 1.7), (7.0, 0.08, 0.08), white)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.35, minor_radius=0.08, location=(2.5, -1.9, 1.2),
                                     rotation=(math.radians(90), 0, 0))
    lr = bpy.context.active_object; lr.name = "LifeRing"
    lr.data.materials.append(flat_mat("LifeRing", (0.95, 0.4, 0.1, 1), rough=0.6))
    for i, z in enumerate((0.32, 0.42, 0.52)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.05, location=(2.2, 1.2, z))
        rc = bpy.context.active_object; rc.name = f"RopeCoil{i}"
        rc.data.materials.append(tex_mat("Rope", "rough_linen", rough=1.0, scale=1.0, tint=(0.8, 0.7, 0.55, 1)))
    # hero prop: the little rule book, open, on a crate — pages with ruled lines
    crate_m = tex_mat("BookCrate", "rough_wood", rough=0.9, scale=1.0, tint=(1.2, 0.8, 0.55, 1))
    box("BookCrate", (-0.5, -0.6, 0.6), (0.9, 0.9, 0.6), crate_m)
    cover = flat_mat("BookCover", (0.15, 0.2, 0.45, 1), rough=0.7)
    page = flat_mat("BookPage", (0.96, 0.94, 0.88, 1), rough=0.9)
    box("BookCoverL", (-0.85, -0.6, 0.93), (0.55, 0.4, 0.03), cover, rot=(0, 0, math.radians(8)))
    box("BookPageL", (-0.85, -0.6, 0.95), (0.5, 0.36, 0.015), page, rot=(0, 0, math.radians(8)))
    box("BookCoverR", (-0.15, -0.6, 0.93), (0.55, 0.4, 0.03), cover, rot=(0, 0, math.radians(-8)))
    box("BookPageR", (-0.15, -0.6, 0.95), (0.5, 0.36, 0.015), page, rot=(0, 0, math.radians(-8)))
    for i, y in enumerate((-0.72, -0.66, -0.60, -0.54, -0.48)):
        box(f"BookLine{i}", (-0.5, y, 0.96), (0.85, 0.012, 0.004),
            flat_mat(f"BookLine{i}", (0.55, 0.55, 0.6, 1), rough=0.9))
    dark = flat_mat("Binoc", (0.1, 0.1, 0.12, 1), rough=0.5)
    cyl("BinocL", (0.6, -0.6, 1.0), 0.07, 0.3, dark, rot=(math.radians(90), 0, 0))
    cyl("BinocR", (0.85, -0.6, 1.0), 0.07, 0.3, dark, rot=(math.radians(90), 0, 0))
    camera("Cam", (3.2, -5.2, 2.2), (-0.5, -0.3, 0.8), lens=35)
    card(MARTIN_OFFICER, (-2.2, 1.2, 0.3), height=1.85, base_z=0.3)
    return sc

def set_caribbean_sunset():
    """S19 — Caribbean sea, LOCKED time-lapse to sunset. Gradient sky + low sun disc."""
    sc = clean()
    sc.view_settings.exposure = 0.65
    world_hdri(DAY_HDRI, strength=0.85, sat=1.4, tint=(1.0, 0.78, 0.55, 1), grad=SUNSET_GRAD)
    ocean(80, color=(0.08, 0.13, 0.25, 1), rough=0.06)
    sun("SunsetSun", 9.0, (1.0, 0.55, 0.25, 1), 12, 252)  # low golden sun
    fill("WarmFill", 4.5, (1.0, 0.6, 0.35, 1), 72, 22)
    haze_box((0, -10, 6), (48, 48, 10), 0.0006, (1.0, 0.7, 0.45, 1))
    sun_disc(252, 8, 60, 3.0, (1.0, 0.5, 0.15, 1), 8.0)
    # cloud cards removed — they read as white UFO discs; the HDRI gives sunset clouds
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=7, radius2=0, depth=2.6, location=(-6, -16, 0.3))
    isl = bpy.context.active_object; isl.name = "Island"
    isl.data.materials.append(tex_mat("IslandGround", "forest_ground_04", scale=4.0, tint=(0.5, 0.8, 0.45, 1)))
    # beach disc (flat sand) — the old torus sand ring read as a giant white donut
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=8.5, depth=0.25, location=(-6, -16, 0.12))
    sand = bpy.context.active_object; sand.name = "IslandBeach"
    sand.data.materials.append(sand_mat("IslandSand", base=(0.5, 0.4, 0.22, 1)))
    for (x, y) in [(-8, -16), (-4, -17), (-6.5, -14.5)]:
        objs = import_gltf("island_tree_02", "island_tree_02_1k.gltf")
        place_gltf(objs, (x, y, 1.2), 1.4)
    build_boat(loc=(-4, -13.5, 0), rot_z=math.radians(-30), coast_guard=False)
    camera("Cam", (8, -15, 3.6), (-5, -14, 1.8), lens=35)
    return sc

def set_caribbean_dock():
    """S20 — Caribbean dock, sunset. Sub ON the dock on sawhorses, hatch open for tourists."""
    sc = clean()
    sc.view_settings.exposure = 0.7
    world_hdri(DAY_HDRI, strength=0.85, sat=1.4, tint=(1.0, 0.78, 0.55, 1), grad=SUNSET_GRAD)
    ocean(70, color=(0.05, 0.18, 0.38, 1), rough=0.06, spec=0.15)
    sun("SunsetSun", 9.5, (1.0, 0.6, 0.3, 1), 30, 80)
    fill("WarmFill", 4.5, (1.0, 0.65, 0.4, 1), 260, 22)
    haze_box((0, 0, 6), (44, 44, 10), 0.0006, (1.0, 0.7, 0.45, 1))
    sun_disc(80, 10, 60, 3.0, (1.0, 0.55, 0.2, 1), 8.0)
    # cloud cards removed — they read as white UFO discs; the HDRI gives sunset clouds
    planks = tex_mat("DockPlanks", "weathered_planks", rough=0.9, scale=2.0)
    deck = box("Dock", (0, 0, 0.9), (3.2, 10.0, 0.18), planks)
    ink_outline(deck, 0.02)
    # plank gaps read: thin dark strips across the dock every 1 m
    for i, y in enumerate((-4, -3, -2, -1, 0, 1, 2, 3, 4)):
        box(f"DockGap{i}", (0, y, 0.99), (3.2, 0.03, 0.01),
            flat_mat(f"DockGap{i}", (0.05, 0.04, 0.03, 1), rough=1.0))
    for z, x in ((0.1, -1.5), (0.1, 1.5)):
        box("DockPost", (x, -4.5, z), (0.18, 0.18, 1.6),
            tex_mat("DockPostWood", "rough_wood", rough=0.9, scale=1.0))
        box("DockPost2", (x, 4.5, z), (0.18, 0.18, 1.6),
            tex_mat("DockPostWood2", "rough_wood", rough=0.9, scale=1.0))
    reed = tex_mat("ReedRoof", "reed_roof_04", rough=0.95, scale=2.0)
    for x in (-1.4, 1.4):
        box("ShelterPost", (x, 4.2, 1.9), (0.14, 0.14, 1.8),
            tex_mat("ShelterWood", "rough_wood", rough=0.9, scale=1.0))
    box("ShelterRoof", (0, 4.2, 2.9), (3.6, 2.6, 0.12), reed, rot=(math.radians(10), 0, 0))
    # the sub ON the dock, on sawhorses, hatch open (tourists climb in here)
    sawhorses(0, 0.5, 0.99)
    build_sub(loc=(0, 0.5, 1.85), yaw_deg=0, pitch_deg=0, open_hatch=True)
    # rope coils + money table + "DIVES $500" sign + crates/barrels/palm
    for i, z in enumerate((1.02, 1.12)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.05, location=(-1.0, 2.5, z))
        rc = bpy.context.active_object; rc.name = f"DockRope{i}"
        rc.data.materials.append(tex_mat("DockRope", "rough_linen", rough=1.0, scale=1.0, tint=(0.8, 0.7, 0.55, 1)))
    box("MoneyTable", (1.1, -2.5, 1.35), (0.7, 0.5, 0.7),
        tex_mat("MoneyTableWood", "rough_wood", rough=0.9, scale=1.0))
    green = flat_mat("Money2", (0.35, 0.55, 0.3, 1), rough=0.8)
    for i in range(3):
        box(f"DockBill{i}", (1.1, -2.5, 1.72 + i*0.03), (0.35, 0.16, 0.03), green)
    box("DiveSignPost", (0.15, -2.3, 1.6), (0.1, 0.1, 1.4),
        tex_mat("DiveSignPost", "rough_wood", rough=0.9, scale=1.0))
    box("DiveSignBoard", (0.15, -2.3, 2.2), (1.1, 0.06, 0.6),
        tex_mat("DiveSignWood", "rough_wood", rough=0.9, scale=1.0, tint=(0.9, 0.85, 0.7, 1)))
    text_sign("DIVES $500", (0.15, -2.35, 2.2), size=0.2, color=(0.12, 0.1, 0.08, 1), facing="-Y")
    objs = import_gltf("dl_ph_models/wooden_barrels_01", "wooden_barrels_01_1k.gltf"); place_gltf(objs, (-1.1, 3.6, 0.99), 1.0)
    objs = import_gltf("wooden_crate_01", "wooden_crate_01_1k.gltf"); place_gltf(objs, (1.1, -3.2, 0.99), 1.0)
    objs = import_gltf("island_tree_02", "island_tree_02_1k.gltf"); place_gltf(objs, (-5, -6, 0), 1.6)
    camera("Cam", (4.5, -7.5, 2.5), (0.5, 0.5, 1.0), lens=32)
    card(KARL_TEEN, (0.6, -1.8, 0.99), height=1.55, base_z=0.99)
    return sc

def set_deep_underwater():
    """S21/S22/S23 — deep underwater, dark blue. Sub nose-down 20 deg, its own light."""
    sc = clean()
    sc.view_settings.exposure = 0.5
    world_color((0.10, 0.13, 0.17, 1), strength=1.0)
    ground(None, size=40, color=(0.05, 0.08, 0.14, 1))
    sun("SunFaint", 4.0, (0.25, 0.45, 0.75, 1), 70, -30, angle=0.15)
    fill("DeepFill", 2.0, (0.2, 0.35, 0.6, 1), 150, 22)
    haze_box((0, 0, 2.5), (24, 24, 10), 0.004, (0.02, 0.08, 0.2, 1))
    light_shafts(n=3)
    kelp(10, area=6, seed=2)
    objs = import_gltf("boulder_01", "boulder_01_1k.gltf"); place_gltf(objs, (-4, -2, 0), 1.4)
    objs = import_gltf("rock_07", "rock_07_1k.gltf"); place_gltf(objs, (4.0, -1.5, 0), 1.2)
    build_sub(loc=(0, 0, 2.2), yaw_deg=10, pitch_deg=20)
    point("SubLight", 30, (0.5, 0.7, 1.0, 1), (0.5, 1.2, 2.6), radius=0.5)
    bubbles((0.8, 0.4, 2.5), 16)
    fish_m = flat_mat("Fish", (0.7, 0.75, 0.8, 1), rough=0.7)
    for i, (x, y, z) in enumerate([(-2.5, 1.5, 3.0), (2.8, -1.0, 1.6), (-1.2, -2.5, 3.6), (1.8, 2.2, 1.2)]):
        fb = sphere(f"FishBody{i}", (x, y, z), 0.16, fish_m, scale=(1.8, 0.6, 0.8))
        cone(f"FishTail{i}", (x - 0.32, y, z), 0.12, 0.22, fish_m, rot=(0, math.radians(-90), 0))
    camera("Cam", (5.5, -8, 3.2), (0, 0, 2.2), lens=35)
    return sc

def set_open_water():
    """S24 — open water, payoff CU on the canoe."""
    sc = clean()
    world_hdri(DAY_HDRI, strength=0.7, sat=1.4, grad=DAY_GRAD)
    ocean(70, color=(0.01, 0.12, 0.28, 1), rough=0.08)
    sun("Sun", 8.5, (1.0, 0.96, 0.88, 1), 55, -30)
    fill("BounceFill", 3.4, (0.75, 0.85, 1.0, 1), 150, 22)
    haze_box((0, 0, 6), (44, 44, 10), 0.0006, (1.0, 0.95, 0.85, 1))
    bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 26, 0.1))
    shore = bpy.context.active_object; shore.name = "Shore"
    shore.scale = (2.0, 0.42, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    shore.data.materials.append(sand_mat("ShoreSand2", base=(0.45, 0.38, 0.28, 1)))
    hills(color=(0.2, 0.35, 0.2, 1), dist=30, n=5)
    build_canoe(loc=(0, 0, 0.02), rot_z=math.radians(10))
    ring_m = flat_mat("Ripple", (0.9, 0.95, 1.0, 1), rough=0.2, alpha=0.1)
    for i, r in enumerate((1.2, 1.9, 2.7)):
        t = bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.015, location=(0, 0, 0.1))
        o = bpy.context.active_object; o.name = f"Ripple{i}"
        o.data.materials.append(ring_m)
    for i, (x, y) in enumerate(((1.8, 1.2), (-1.5, -1.0))):
        cyl(f"LilyPad{i}", (x, y, 0.05), 0.25, 0.02, flat_mat(f"Lily{i}", (0.15, 0.4, 0.15, 1), rough=0.9))
    camera("Cam", (3.4, -4.8, 2.8), (0, 0, 0.1), lens=40)
    return sc

def set_sub_scale():
    """S0 — SCALE SHOT. Low camera: the finished C-BUG towers over Karl-teen."""
    sc = clean()
    sc.view_settings.exposure = 0.35
    world_hdri(DAY_HDRI, strength=0.9, sat=1.4, grad=DAY_GRAD)
    ground_blend(size=46, tint=(0.45, 1.0, 0.3, 1))
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0.5, 2.0, 0.01))
    d = bpy.context.active_object; d.name = "DirtPatch"
    d.data.materials.append(tex_mat("DirtPatch2", "park_dirt", scale=2.0, tint=(0.85, 0.8, 0.75, 1)))
    sun("Sun", 8.0, (1.0, 0.93, 0.82, 1), 35, -35)
    fill("BounceFill", 2.4, (0.75, 0.85, 1.0, 1), 145, 22)
    haze_box((0, 0, 6), (40, 40, 10), 0.0006, (1.0, 0.9, 0.75, 1))
    house(); fence(16, y=6.0)
    hills()
    grass_scatter(36, 24, region=((-6, 6), (-4, 6)), avoid=((-2.5, 2.5), (-1, 3)), seed=5, fence_row=True)
    yard_dressing(seed=5, footprints=False)
    sawhorses(0, 0.6, 0)
    build_sub(loc=(0, 0.6, 0.95), yaw_deg=10, pitch_deg=0)
    box("Toolbox2", (3.0, -2.2, 0.15), (0.55, 0.3, 0.3),
        tex_mat("ToolboxMetal2", "rusty_metal_04", rough=0.7, scale=1.0, tint=(0.55, 0.5, 0.45, 1)))
    camera("Cam", (4.0, -7.5, 1.5), (0, 0.9, 1.1), lens=35)
    card(KARL_TEEN, (2.3, 0.2, 0), height=1.55)
    return sc

def set_sub_hatch():
    """HATCH / ENTRY. Hatch open, Karl-teen on a step stool reaching in, ladder rungs visible."""
    sc = clean()
    sc.view_settings.exposure = 0.35
    world_hdri(DAY_HDRI, strength=0.9, sat=1.4, grad=DAY_GRAD)
    ground_blend(size=46, tint=(0.45, 1.0, 0.3, 1))
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0.5, 2.0, 0.01))
    d = bpy.context.active_object; d.name = "DirtPatch3"
    d.data.materials.append(tex_mat("DirtPatch3", "park_dirt", scale=2.0, tint=(0.85, 0.8, 0.75, 1)))
    sun("Sun", 8.0, (1.0, 0.93, 0.82, 1), 35, -35)
    fill("BounceFill", 2.4, (0.75, 0.85, 1.0, 1), 145, 22)
    haze_box((0, 0, 6), (40, 40, 10), 0.0006, (1.0, 0.9, 0.75, 1))
    house(); fence(16, y=6.0)
    hills()
    grass_scatter(28, 18, region=((-6, 6), (-4, 6)), avoid=((-2.5, 2.5), (-1, 3)), seed=6, fence_row=True)
    yard_dressing(seed=6, footprints=False)
    sawhorses(0, 0.5, 0)
    build_sub(loc=(0, 0.5, 0.95), yaw_deg=5, pitch_deg=0, open_hatch=True)
    # step stool for Karl + welding torch + rag by the hatch
    box("StepStool", (1.2, -0.9, 0.15), (0.45, 0.45, 0.3),
        tex_mat("StoolWood", "rough_wood", rough=0.9, scale=1.0))
    cyl("WeldTorch", (1.3, 0.2, 1.0), 0.03, 0.35,
        flat_mat("Torch", (0.2, 0.2, 0.2, 1), rough=0.4, metallic=0.7),
        rot=(math.radians(60), 0, math.radians(20)))
    box("Rag", (-1.3, 0.9, 0.97), (0.3, 0.25, 0.05),
        flat_mat("Rag", (0.85, 0.85, 0.8, 1), rough=1.0))
    camera("Cam", (4.0, -7.0, 2.2), (0.3, 0.5, 1.2), lens=35)
    card(KARL_TEEN, (1.2, -0.9, 0.3), height=1.55, base_z=0.3)
    return sc

def set_sub_interior():
    """INTERIOR CUTAWAY. Top half of the hull removed: bench, panel, pipes, viewport, bulb.
    The cutaway sits on sawhorses in the yard (day sky + house behind), camera from
    the side and above, looking DOWN INTO the open top — the old camera was nearly
    end-on to the tube, so the cutaway read as a closed log against a flat grey void."""
    sc = clean()
    sc.view_settings.exposure = 0.6
    world_hdri(DAY_HDRI, strength=0.9, sat=1.4, grad=DAY_GRAD)
    ground_blend(size=46, tint=(0.45, 1.0, 0.3, 1))
    sun("Key", 5.0, (0.9, 0.92, 1.0, 1), 70, -30)
    fill("SoftFill", 1.6, (0.6, 0.65, 0.8, 1), 150, 22)
    house(); fence(16, y=6.0)
    haze_box((0, 0, 6), (40, 40, 10), 0.0006, (1.0, 0.9, 0.75, 1))
    sawhorses(0, 0, 0)
    build_sub_interior(loc=(0, 0, 0.95))
    point("CutawayWorkLight", 25, (1.0, 0.85, 0.6, 1), (0, 0, 2.2), radius=0.5)
    camera("Cam", (0.5, -3.5, 3.8), (0, 0, 0.9), lens=28)
    card(KARL_TEEN, (2.0, -0.5, 0), height=1.55)
    return sc

SETS = {
    "01_backyard_day": set_backyard_day,
    "02_backyard_night": set_backyard_night,
    "03_metal_shop": set_metal_shop,
    "04_icecream_shop": set_icecream_shop,
    "05_underwater_day": set_underwater_day,
    "06_florida_coast": set_florida_coast,
    "07_coastguard_deck": set_coastguard_deck,
    "08_caribbean_sunset": set_caribbean_sunset,
    "09_caribbean_dock": set_caribbean_dock,
    "10_deep_underwater": set_deep_underwater,
    "11_open_water_canoe": set_open_water,
    "12_sub_scale": set_sub_scale,
    "13_sub_hatch": set_sub_hatch,
    "14_sub_interior": set_sub_interior,
}

