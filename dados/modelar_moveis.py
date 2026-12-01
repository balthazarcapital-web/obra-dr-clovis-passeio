# -*- coding: utf-8 -*-
"""Modela um kit de móveis com proporções reais, bevel e materiais PBR. Blender 4.2 headless."""
import bpy, math, os, sys

TEX = "/workspace/prototipo-obra-clovis/passeio-interno/modelo/tex"
OUT = "/workspace/prototipo-obra-clovis/passeio-interno/modelo/moveis-kit.glb"

def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.lights, bpy.data.cameras, bpy.data.curves):
        for b in list(coll):
            coll.remove(b)

def empty(name):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.25
    e.empty_display_type = 'PLAIN_AXES'
    bpy.context.collection.objects.link(e)
    return e

def load_img(path, noncolor=False):
    if not path or not os.path.exists(path):
        return None
    # reuse if already loaded
    for im in bpy.data.images:
        if im.filepath == path or im.name == os.path.basename(path):
            return im
    im = bpy.data.images.load(path)
    if noncolor:
        im.colorspace_settings.name = 'Non-Color'
    return im

def mat_pbr(name, color=(0.8, 0.8, 0.8, 1), rough=0.5, metal=0.0, trans=0.0, alpha=1.0,
            col_tex=None, rough_tex=None, nor_tex=None, uv_scale=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if alpha < 0.999 or trans > 0:
        mat.blend_method = 'BLEND'
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if 'Transmission Weight' in bsdf.inputs:
        bsdf.inputs['Transmission Weight'].default_value = trans
    if 'Alpha' in bsdf.inputs:
        bsdf.inputs['Alpha'].default_value = alpha
    mapping = None
    def img_node(path, noncolor=False):
        nonlocal mapping
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = load_img(path, noncolor)
        if n.image and noncolor:
            n.image.colorspace_settings.name = 'Non-Color'
        if uv_scale != 1.0:
            if mapping is None:
                tc = nt.nodes.new('ShaderNodeTexCoord')
                mapping = nt.nodes.new('ShaderNodeMapping')
                mapping.inputs['Scale'].default_value = (uv_scale, uv_scale, uv_scale)
                nt.links.new(tc.outputs['UV'], mapping.inputs['Vector'])
            nt.links.new(mapping.outputs['Vector'], n.inputs['Vector'])
        return n
    if col_tex:
        n = img_node(col_tex, False)
        if n.image:
            nt.links.new(n.outputs['Color'], bsdf.inputs['Base Color'])
    if rough_tex:
        n = img_node(rough_tex, True)
        if n.image:
            nt.links.new(n.outputs['Color'], bsdf.inputs['Roughness'])
    if nor_tex:
        n = img_node(nor_tex, True)
        if n.image:
            nor = nt.nodes.new('ShaderNodeNormalMap')
            nor.inputs['Strength'].default_value = 0.8
            nt.links.new(n.outputs['Color'], nor.inputs['Color'])
            nt.links.new(nor.outputs['Normal'], bsdf.inputs['Normal'])
    return mat

def finish(ob, mat, par, bevel=0.0, smooth=True):
    if mat:
        if ob.data.materials:
            ob.data.materials[0] = mat
        else:
            ob.data.materials.append(mat)
    if par:
        ob.parent = par
    if bevel > 0:
        md = ob.modifiers.new('bev', 'BEVEL')
        md.width = bevel
        md.segments = 2
        md.limit_method = 'ANGLE'
        md.angle_limit = 0.7
        md.miter_outer = 'MITER_ARC'
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        try:
            bpy.ops.object.modifier_apply(modifier=md.name)
        except Exception as e:
            print('bevel fail', ob.name, e)
        ob.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    if smooth:
        try:
            bpy.ops.object.shade_smooth()
        except Exception:
            pass
    try:
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.047, island_margin=0.03)
        bpy.ops.object.mode_set(mode='OBJECT')
    except Exception as e:
        print('uv fail', ob.name, e)
        try:
            bpy.ops.object.mode_set(mode='OBJECT')
        except Exception:
            pass
    ob.select_set(False)
    return ob

def cube(name, size, loc, mat, par, bevel=0.003, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(ob, mat, par, bevel=bevel)

def cyl(name, r, depth, loc, mat, par, verts=16, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.active_object
    ob.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(ob, mat, par, bevel=bevel)

def cone(name, r1, r2, depth, loc, mat, par, verts=16, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.active_object
    ob.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(ob, mat, par, bevel=0.0)

def sphere(name, r, loc, mat, par, segs=14, rings=10, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=segs, ring_count=rings)
    ob = bpy.context.active_object
    ob.name = name
    if scale != (1, 1, 1):
        ob.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(ob, mat, par, bevel=0.0, smooth=True)

def torus(name, maj, minr, loc, mat, par, rot=(0, 0, 0), majseg=18, minseg=10):
    bpy.ops.mesh.primitive_torus_add(major_radius=maj, minor_radius=minr, location=loc, rotation=rot,
                                     major_segments=majseg, minor_segments=minseg)
    ob = bpy.context.active_object
    ob.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return finish(ob, mat, par, bevel=0.0)

# ---------- kit pieces (origem no chão, centro; frente = +Y) ----------

def make_cadeira(name, mats, kids=False):
    p = empty(name)
    s = 0.72 if kids else 1.0
    # legs (metal)
    leg_h = 0.42 * s
    leg_r = 0.013 if not kids else 0.01
    dx, dy = 0.175 * s, 0.155 * s
    for i, (x, y) in enumerate(((-dx, -dy), (dx, -dy), (-dx, dy), (dx, dy))):
        cyl(f'{name}_leg{i}', leg_r, leg_h, (x, y, leg_h/2), mats['metal'], p, verts=10)
    # stretchers
    for y in (-dy, dy):
        cyl(f'{name}_st{y}', 0.007, dx*2-0.02, (0, y, 0.14*s), mats['metal'], p, verts=8, rot=(0, math.pi/2, 0))
    # seat
    cube(f'{name}_seat', (0.46*s, 0.42*s, 0.045*s), (0, 0.01*s, 0.445*s), mats['fabric'], p, bevel=0.008)
    # back slightly tilted
    back = cube(f'{name}_back', (0.46*s, 0.045*s, 0.40*s), (0, -0.195*s, 0.68*s), mats['fabric'], p, bevel=0.008)
    back.rotation_euler[0] = math.radians(-8)
    # back posts
    for x in (-0.19*s, 0.19*s):
        cyl(f'{name}_post{x}', 0.012, 0.36*s, (x, -0.195*s, 0.62*s), mats['metal'], p, verts=8)
    return p

def make_cadeira_braco(name, mats):
    p = make_cadeira(name, mats, kids=False)
    # armrests
    for i, x in enumerate((-0.23, 0.23)):
        cyl(f'{name}_armpost{i}', 0.011, 0.20, (x, 0.05, 0.55), mats['metal'], p, verts=8)
        cube(f'{name}_arm{i}', (0.05, 0.32, 0.03), (x, 0.04, 0.66), mats['fabric'], p, bevel=0.006)
    return p

def make_mesa(name, mats, with_monitor=True):
    p = empty(name)
    # top
    cube(f'{name}_top', (1.42, 0.72, 0.03), (0, 0, 0.74), mats['wood'], p, bevel=0.004)
    # right pedestal
    cube(f'{name}_ped', (0.40, 0.64, 0.70), (0.48, 0, 0.35), mats['wood'], p, bevel=0.003)
    # 3 drawers
    for i, z in enumerate((0.16, 0.35, 0.54)):
        cube(f'{name}_dr{i}', (0.38, 0.02, 0.15), (0.48, 0.331, z), mats['wood'], p, bevel=0.002)
        cyl(f'{name}_h{i}', 0.008, 0.08, (0.48, 0.345, z), mats['metal'], p, verts=8, rot=(math.pi/2, 0, 0))
    # left panel + rear foot
    cube(f'{name}_L', (0.04, 0.64, 0.70), (-0.66, 0, 0.35), mats['wood'], p, bevel=0.002)
    # modesty panel
    cube(f'{name}_mod', (0.95, 0.016, 0.38), (-0.15, -0.28, 0.40), mats['wood'], p, bevel=0.002)
    if with_monitor:
        # stand + screen facing +Y (towards visitor)
        cube(f'{name}_base', (0.16, 0.14, 0.016), (0.10, -0.08, 0.763), mats['metal'], p, bevel=0.002)
        cyl(f'{name}_stem', 0.012, 0.22, (0.10, -0.12, 0.87), mats['metal'], p, verts=10)
        cube(f'{name}_scr', (0.50, 0.03, 0.30), (0.10, -0.14, 1.05), mats['screen'], p, bevel=0.003)
        cube(f'{name}_bezel', (0.52, 0.022, 0.32), (0.10, -0.155, 1.05), mats['metal'], p, bevel=0.002)
    return p

def make_maca(name, mats):
    p = empty(name)
    # metal frame
    for y in (-0.26, 0.26):
        cube(f'{name}_rail{y}', (1.78, 0.03, 0.04), (0, y, 0.58), mats['metal'], p, bevel=0.002)
    for x in (-0.82, 0.82):
        cube(f'{name}_cx{x}', (0.03, 0.55, 0.04), (x, 0, 0.58), mats['metal'], p, bevel=0.002)
    # 4 legs with feet
    for i, (x, y) in enumerate(((-0.80, -0.26), (0.80, -0.26), (-0.80, 0.26), (0.80, 0.26))):
        cyl(f'{name}_leg{i}', 0.018, 0.56, (x, y, 0.28), mats['metal'], p, verts=10)
        cyl(f'{name}_foot{i}', 0.03, 0.02, (x, y, 0.015), mats['metal'], p, verts=10)
    # mattress
    cube(f'{name}_mat', (1.70, 0.64, 0.11), (0.04, 0, 0.68), mats['leather_light'], p, bevel=0.015)
    # raised head cushion (at -Y / head toward -Y? head at -X so it sits along the long axis = X)
    # long axis is X; head at -X
    cube(f'{name}_head', (0.32, 0.62, 0.08), (-0.78, 0, 0.78), mats['leather_light'], p, bevel=0.012).rotation_euler[1] = math.radians(12)
    # paper roll at head
    cyl(f'{name}_roll', 0.035, 0.50, (-0.95, 0, 0.78), mats['porcelain'], p, verts=12, rot=(math.pi/2, 0, 0))
    return p

def make_vaso(name, mats):
    p = empty(name)
    # bowl body
    sphere(f'{name}_bowl', 0.20, (0, 0.06, 0.22), mats['porcelain'], p, segs=18, rings=12, scale=(0.90, 1.15, 0.85))
    # inner darker water
    sphere(f'{name}_water', 0.12, (0, 0.08, 0.30), mats['water'], p, segs=12, rings=8, scale=(0.9, 1.0, 0.25))
    # base
    cone(f'{name}_base', 0.14, 0.10, 0.10, (0, 0.04, 0.05), mats['porcelain'], p, verts=16)
    # trap / rear connector
    cube(f'{name}_trap', (0.16, 0.16, 0.14), (0, -0.18, 0.16), mats['porcelain'], p, bevel=0.02)
    # tank
    cube(f'{name}_tank', (0.36, 0.15, 0.38), (0, -0.30, 0.58), mats['porcelain'], p, bevel=0.012)
    # lid of tank
    cube(f'{name}_tlid', (0.36, 0.15, 0.02), (0, -0.30, 0.78), mats['porcelain'], p, bevel=0.004)
    cyl(f'{name}_btn', 0.018, 0.01, (0, -0.30, 0.795), mats['metal'], p, verts=10)
    # seat
    torus(f'{name}_seat', 0.135, 0.028, (0, 0.07, 0.40), mats['porcelain'], p, rot=(0, 0, 0), majseg=18, minseg=8)
    return p

def make_lavatorio(name, mats):
    p = empty(name)
    # cabinet
    cube(f'{name}_cab', (0.76, 0.44, 0.70), (0, 0, 0.35), mats['wood'], p, bevel=0.003)
    # two doors
    for i, x in enumerate((-0.19, 0.19)):
        cube(f'{name}_door{i}', (0.35, 0.016, 0.62), (x, 0.228, 0.36), mats['wood'], p, bevel=0.002)
        cyl(f'{name}_dh{i}', 0.007, 0.06, (x + (0.12 if i==0 else -0.12), 0.242, 0.36), mats['metal'], p, verts=8)
    # countertop
    cube(f'{name}_top', (0.82, 0.50, 0.04), (0, 0.02, 0.72), mats['porcelain'], p, bevel=0.004)
    # basin (bowl on top, slightly sunken look)
    cone(f'{name}_basin', 0.16, 0.10, 0.08, (0, 0.04, 0.72), mats['porcelain'], p, verts=16)
    sphere(f'{name}_binner', 0.12, (0, 0.04, 0.71), mats['water'], p, segs=12, rings=8, scale=(1, 1, 0.25))
    # faucet
    cyl(f'{name}_fbase', 0.018, 0.03, (0, -0.14, 0.755), mats['metal'], p, verts=10)
    cyl(f'{name}_fcol', 0.012, 0.14, (0, -0.14, 0.83), mats['metal'], p, verts=10)
    cyl(f'{name}_fspout', 0.01, 0.12, (0, -0.08, 0.90), mats['metal'], p, verts=8, rot=(math.pi/2, 0, 0))
    cyl(f'{name}_ftip', 0.008, 0.03, (0, -0.02, 0.885), mats['metal'], p, verts=8)
    return p

def make_espelho(name, mats):
    p = empty(name)
    # origin at floor; glass center at z=1.55 (we'll place the empty on the floor against the wall)
    cube(f'{name}_frame', (0.58, 0.03, 0.72), (0, 0, 1.50), mats['metal'], p, bevel=0.003)
    cube(f'{name}_glass', (0.50, 0.012, 0.64), (0, 0.012, 1.50), mats['mirror'], p, bevel=0.001)
    return p

def make_poltrona(name, mats):
    p = empty(name)
    # 4 legs
    for i, (x, y) in enumerate(((-0.26, -0.28), (0.26, -0.28), (-0.26, 0.35), (0.26, 0.35))):
        cyl(f'{name}_leg{i}', 0.016, 0.32, (x, y, 0.16), mats['metal'], p, verts=10)
        cyl(f'{name}_foot{i}', 0.025, 0.02, (x, y, 0.015), mats['metal'], p, verts=8)
    # seat
    cube(f'{name}_seat', (0.62, 0.58, 0.13), (0, 0.05, 0.42), mats['leather'], p, bevel=0.018)
    # reclined back (toward -Y)
    back = cube(f'{name}_back', (0.62, 0.12, 0.70), (0, -0.32, 0.78), mats['leather'], p, bevel=0.018)
    back.rotation_euler[0] = math.radians(-28)
    # footrest toward +Y
    cube(f'{name}_foot', (0.54, 0.38, 0.08), (0, 0.52, 0.38), mats['leather'], p, bevel=0.012)
    # arms
    for i, x in enumerate((-0.34, 0.34)):
        cube(f'{name}_arm{i}', (0.08, 0.58, 0.08), (x, 0.02, 0.62), mats['leather'], p, bevel=0.01)
        # support
        cube(f'{name}_armp{i}', (0.05, 0.05, 0.22), (x, -0.18, 0.52), mats['metal'], p, bevel=0.003)
    return p

def make_sofa(name, mats, width=1.80):
    p = empty(name)
    w = width
    # legs
    inset = 0.12
    for i, (x, y) in enumerate(((-w/2+inset, -0.30), (w/2-inset, -0.30), (-w/2+inset, 0.30), (w/2-inset, 0.30))):
        cyl(f'{name}_leg{i}', 0.02, 0.08, (x, y, 0.04), mats['metal'], p, verts=8)
    # base
    cube(f'{name}_base', (w-0.04, 0.78, 0.12), (0, 0, 0.14), mats['fabric'], p, bevel=0.008)
    # two seat cushions
    cw = (w-0.20)/2
    cube(f'{name}_c1', (cw, 0.58, 0.13), (-(cw/2+0.02), 0.04, 0.26), mats['fabric'], p, bevel=0.02)
    cube(f'{name}_c2', (cw, 0.58, 0.13), ( (cw/2+0.02), 0.04, 0.26), mats['fabric'], p, bevel=0.02)
    # back
    cube(f'{name}_back', (w-0.08, 0.18, 0.42), (0, -0.30, 0.52), mats['fabric'], p, bevel=0.02)
    # arms
    for i, x in enumerate((-(w/2-0.06), (w/2-0.06))):
        cube(f'{name}_arm{i}', (0.12, 0.78, 0.44), (x, 0, 0.40), mats['fabric'], p, bevel=0.016)
    return p

def make_balcao(name, mats):
    p = empty(name)
    # front high panel
    cube(f'{name}_front', (2.20, 0.04, 1.08), (0, 0.28, 0.54), mats['wood'], p, bevel=0.003)
    # sides
    for i, x in enumerate((-1.08, 1.08)):
        cube(f'{name}_side{i}', (0.04, 0.68, 1.08), (x, -0.02, 0.54), mats['wood'], p, bevel=0.002)
    # inner carcass / desk height volume
    cube(f'{name}_body', (2.12, 0.58, 0.72), (0, -0.04, 0.36), mats['wood'], p, bevel=0.002)
    # work surface (behind, lower)
    cube(f'{name}_work', (2.16, 0.50, 0.03), (0, -0.08, 0.735), mats['wood'], p, bevel=0.003)
    # transaction top (front, higher) — porcelain/stone
    cube(f'{name}_tx', (2.24, 0.36, 0.04), (0, 0.18, 1.10), mats['porcelain'], p, bevel=0.004)
    # front kick
    cube(f'{name}_kick', (2.16, 0.02, 0.10), (0, 0.29, 0.05), mats['wood'], p, bevel=0.001)
    # small monitor on worktop
    cube(f'{name}_scr', (0.42, 0.03, 0.26), (0.35, -0.18, 0.95), mats['screen'], p, bevel=0.002)
    return p

def make_banco(name, mats, width=1.50):
    p = empty(name)
    w = width
    # metal legs (two inverted frames)
    for i, x in enumerate((-w/2+0.08, w/2-0.08)):
        cyl(f'{name}_l1{i}', 0.012, 0.42, (x, -0.18, 0.21), mats['metal'], p, verts=8)
        cyl(f'{name}_l2{i}', 0.012, 0.42, (x,  0.16, 0.21), mats['metal'], p, verts=8)
        cyl(f'{name}_lx{i}', 0.010, 0.36, (x, 0, 0.08), mats['metal'], p, verts=8, rot=(math.pi/2, 0, 0))
    cube(f'{name}_seat', (w, 0.46, 0.05), (0, 0, 0.44), mats['fabric'], p, bevel=0.006)
    cube(f'{name}_back', (w, 0.04, 0.36), (0, -0.21, 0.64), mats['fabric'], p, bevel=0.006)
    return p

def make_armario(name, mats, h=1.80, w=0.90, d=0.40):
    p = empty(name)
    cube(f'{name}_body', (w, d, h-0.04), (0, 0, h/2), mats['wood'], p, bevel=0.003)
    # two doors
    for i, x in enumerate((-w/4, w/4)):
        cube(f'{name}_d{i}', (w/2-0.03, 0.016, h-0.14), (x, d/2+0.001, h/2+0.01), mats['wood'], p, bevel=0.002)
        cyl(f'{name}_h{i}', 0.007, 0.10, (x + (w/6 if i==0 else -w/6), d/2+0.016, h/2), mats['metal'], p, verts=8)
    # plinth
    cube(f'{name}_pl', (w-0.04, d-0.04, 0.06), (0, 0, 0.03), mats['wood'], p, bevel=0.002)
    return p

def make_planta(name, mats):
    p = empty(name)
    cone(f'{name}_pot', 0.13, 0.10, 0.26, (0, 0, 0.14), mats['pot'], p, verts=16)
    cyl(f'{name}_soil', 0.095, 0.02, (0, 0, 0.26), mats['soil'], p, verts=12)
    cyl(f'{name}_stem', 0.012, 0.22, (0, 0, 0.36), mats['leaf'], p, verts=8)
    # foliage clusters
    spots = [
        (0.00, 0.00, 0.62, 0.18),
        (0.08, 0.04, 0.70, 0.14),
        (-0.07, -0.03, 0.68, 0.13),
        (0.04, -0.08, 0.58, 0.12),
        (-0.06, 0.07, 0.56, 0.12),
        (0.02, 0.06, 0.80, 0.11),
        (-0.03, -0.05, 0.78, 0.10),
    ]
    for i, (x, y, z, r) in enumerate(spots):
        sphere(f'{name}_f{i}', r, (x, y, z), mats['leaf'] if i % 2 == 0 else mats['leaf2'], p, segs=10, rings=8)
    return p

def make_quadro(name, mats, art):
    p = empty(name)
    # hangs with center at z=1.50; empty on floor
    cube(f'{name}_frame', (0.66, 0.03, 0.48), (0, 0, 1.50), mats['wood'], p, bevel=0.002)
    cube(f'{name}_art', (0.58, 0.012, 0.40), (0, 0.010, 1.50), art, p, bevel=0.0)
    return p

def make_mesinha(name, mats):
    p = empty(name)
    cube(f'{name}_top', (0.55, 0.55, 0.03), (0, 0, 0.42), mats['wood'], p, bevel=0.004)
    for i, (x, y) in enumerate(((-0.22, -0.22), (0.22, -0.22), (-0.22, 0.22), (0.22, 0.22))):
        cyl(f'{name}_leg{i}', 0.014, 0.41, (x, y, 0.205), mats['metal'], p, verts=8)
    return p

def make_mesa_kids(name, mats):
    p = empty(name)
    cube(f'{name}_top', (0.70, 0.70, 0.03), (0, 0, 0.48), mats['wood'], p, bevel=0.004)
    for i, (x, y) in enumerate(((-0.28, -0.28), (0.28, -0.28), (-0.28, 0.28), (0.28, 0.28))):
        cyl(f'{name}_leg{i}', 0.016, 0.47, (x, y, 0.235), mats['wood'], p, verts=8)
    return p

def make_trocador(name, mats):
    p = empty(name)
    cube(f'{name}_body', (0.90, 0.50, 0.82), (0, 0, 0.41), mats['wood'], p, bevel=0.003)
    cube(f'{name}_pad', (0.86, 0.46, 0.05), (0, 0, 0.845), mats['leather_light'], p, bevel=0.008)
    for i, x in enumerate((-0.22, 0.22)):
        cube(f'{name}_d{i}', (0.40, 0.016, 0.70), (x, 0.258, 0.42), mats['wood'], p, bevel=0.002)
        cyl(f'{name}_h{i}', 0.007, 0.08, (x, 0.272, 0.42), mats['metal'], p, verts=8)
    return p

def make_bancada(name, mats, w=1.20):
    p = empty(name)
    cube(f'{name}_body', (w, 0.48, 0.84), (0, 0, 0.42), mats['wood'], p, bevel=0.003)
    cube(f'{name}_top', (w+0.04, 0.52, 0.04), (0, 0.01, 0.86), mats['porcelain'], p, bevel=0.003)
    n = 2 if w < 1.1 else 3
    span = w - 0.08
    dw = span / n
    for i in range(n):
        x = -span/2 + dw/2 + i*dw
        cube(f'{name}_d{i}', (dw-0.02, 0.016, 0.70), (x, 0.248, 0.40), mats['wood'], p, bevel=0.002)
        cyl(f'{name}_h{i}', 0.007, 0.07, (x, 0.262, 0.40), mats['metal'], p, verts=8)
    return p

def make_materials():
    T = TEX
    wood = mat_pbr('wood', col_tex=f'{T}/wood_color.jpg', rough_tex=f'{T}/wood_rough.jpg',
                   nor_tex=f'{T}/wood_nor.jpg', uv_scale=1.4, rough=0.45)
    fabric = mat_pbr('fabric', col_tex=f'{T}/fabric_color.jpg', rough_tex=f'{T}/fabric_rough.jpg',
                     uv_scale=2.5, rough=0.7, color=(0.42, 0.48, 0.50, 1))
    leather = mat_pbr('leather', col_tex=f'{T}/leather_color.jpg', rough_tex=f'{T}/leather_rough.jpg',
                      uv_scale=2.0, rough=0.45, color=(0.25, 0.16, 0.12, 1))
    leather_light = mat_pbr('leather_light', color=(0.86, 0.84, 0.80, 1), rough=0.55)
    metal = mat_pbr('metal', col_tex=f'{T}/metal_color.jpg', rough_tex=f'{T}/metal_rough.jpg',
                    nor_tex=f'{T}/metal_nor.jpg', uv_scale=3.0, metal=1.0, rough=0.28, color=(0.6, 0.62, 0.64, 1))
    porcelain = mat_pbr('porcelain', color=(0.93, 0.93, 0.91, 1), rough=0.18)
    mirror = mat_pbr('mirror', color=(0.85, 0.88, 0.90, 1), rough=0.06, metal=0.95)
    screen = mat_pbr('screen', color=(0.05, 0.07, 0.10, 1), rough=0.15)
    water = mat_pbr('water', color=(0.45, 0.55, 0.58, 1), rough=0.08, trans=0.4, alpha=0.7)
    pot = mat_pbr('pot', color=(0.45, 0.28, 0.20, 1), rough=0.6)
    soil = mat_pbr('soil', color=(0.12, 0.09, 0.06, 1), rough=0.9)
    leaf = mat_pbr('leaf', color=(0.20, 0.38, 0.18, 1), rough=0.55)
    leaf2 = mat_pbr('leaf2', color=(0.28, 0.46, 0.22, 1), rough=0.55)
    arts = [
        mat_pbr('art1', col_tex=f'{T}/art1.jpg', rough=0.7),
        mat_pbr('art2', col_tex=f'{T}/art2.jpg', rough=0.7),
        mat_pbr('art3', col_tex=f'{T}/art3.jpg', rough=0.7),
    ]
    return dict(wood=wood, fabric=fabric, leather=leather, leather_light=leather_light,
                metal=metal, porcelain=porcelain, mirror=mirror, screen=screen,
                water=water, pot=pot, soil=soil, leaf=leaf, leaf2=leaf2, arts=arts)

def main():
    clear()
    scn = bpy.context.scene
    scn.unit_settings.system = 'METRIC'
    scn.unit_settings.scale_length = 1.0
    scn.render.engine = 'CYCLES'
    mats = make_materials()
    kits = []
    kits.append(make_cadeira('kit_cadeira', mats))
    kits.append(make_cadeira_braco('kit_cadeira_braco', mats))
    kits.append(make_cadeira('kit_cadeira_kids', mats, kids=True))
    kits.append(make_mesa('kit_mesa', mats))
    kits.append(make_maca('kit_maca', mats))
    kits.append(make_vaso('kit_vaso', mats))
    kits.append(make_lavatorio('kit_lavatorio', mats))
    kits.append(make_espelho('kit_espelho', mats))
    kits.append(make_poltrona('kit_poltrona', mats))
    kits.append(make_sofa('kit_sofa', mats, 1.80))
    kits.append(make_sofa('kit_sofa_2', mats, 1.40))
    kits.append(make_balcao('kit_balcao', mats))
    kits.append(make_banco('kit_banco', mats, 1.50))
    kits.append(make_banco('kit_banco_curto', mats, 1.10))
    kits.append(make_armario('kit_armario', mats))
    kits.append(make_armario('kit_armario_baixo', mats, h=1.10, w=0.80, d=0.38))
    kits.append(make_planta('kit_planta', mats))
    kits.append(make_quadro('kit_quadro1', mats, mats['arts'][0]))
    kits.append(make_quadro('kit_quadro2', mats, mats['arts'][1]))
    kits.append(make_quadro('kit_quadro3', mats, mats['arts'][2]))
    kits.append(make_mesinha('kit_mesinha', mats))
    kits.append(make_mesa_kids('kit_mesa_kids', mats))
    kits.append(make_trocador('kit_trocador', mats))
    kits.append(make_bancada('kit_bancada', mats, 1.20))
    kits.append(make_bancada('kit_bancada_curta', mats, 0.80))

    # park side by side (local child coords remain origin-based)
    for i, k in enumerate(kits):
        k.location = (i * 3.0, 0, 0)

    # print bounds of each kit in local space (before parking? after parking, children still local)
    print('--- kit local bounds ---')
    for k in kits:
        xs, ys, zs = [], [], []
        for ch in k.children:
            for v in ch.bound_box:
                wp = ch.matrix_world @ Vector_safe(v)
                # use local: ch.location already applied in mesh
                for c in ch.bound_box:
                    loc = ch.matrix_local @ Vector_safe(c)
                    xs.append(loc.x); ys.append(loc.y); zs.append(loc.z)
        if xs:
            print(f"{k.name}: x[{min(xs):.3f},{max(xs):.3f}] y[{min(ys):.3f},{max(ys):.3f}] z[{min(zs):.3f},{max(zs):.3f}]")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=OUT,
        export_format='GLB',
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_image_format='JPEG',
        export_jpeg_quality=82,
        export_cameras=False,
        export_lights=False,
        export_extras=False,
        export_animations=False,
        export_skins=False,
    )
    print('exported', OUT, 'bytes', os.path.getsize(OUT) if os.path.exists(OUT) else 0)

def Vector_safe(v):
    from mathutils import Vector
    return Vector(v)

if __name__ == '__main__':
    main()
