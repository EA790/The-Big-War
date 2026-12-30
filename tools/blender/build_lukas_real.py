#!/usr/bin/env python3
"""THE BIG WAR — Real Anatomical Lukas Bauer Builder (MakeHuman MPFB2 CC0 Base Mesh).

Uses MakeHuman's CC0 hm08 sculpted human topology (base.obj), caucasian-male-young
morph targets, official 53-bone game_engine rig + artist weights, real eyeballs &
hair shell, tailored WW1 German 1910 feldgrau uniform derived directly from body
anatomy, 2048x2048 hand-painted Telltale-style UV textures, and Cycles 64-sample
1024x1024 preview renders.

Zero primitive spheres or cylinders are used for the body, head, or hands.
"""

import gzip
import json
import math
import os
import random
import bpy
import bmesh
import numpy as np
from mathutils import Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MPFB_DATA = os.path.expanduser("~/.local/opt/mpfb2/src/mpfb/data")
OUT_GLB = os.path.join(REPO_ROOT, "assets", "characters", "lukas_real.glb")
OUT_RENDERS = os.path.join(REPO_ROOT, "docs", "renders_pass4")
os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
os.makedirs(OUT_RENDERS, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_smooth(obj):
    if obj.type != "MESH":
        return
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()


def load_hm08_base():
    """Load MakeHuman CC0 base.obj in raw vertex order (preserving exact indices for
    morph targets, vertex groups, and official game_engine skinning weights)."""
    obj_path = os.path.join(MPFB_DATA, "3dobjs", "base.obj")
    verts = []
    uvs = []
    faces = []
    face_uvs = []

    with open(obj_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("v "):
                parts = line.split()
                # MakeHuman uses Y-up, decimeters (1 unit = 10cm = 0.1m).
                # Convert to Blender Z-up meters: (x, -z, y) * 0.1
                x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                verts.append(Vector((x * 0.1, -z * 0.1, y * 0.1)))
            elif line.startswith("vt "):
                parts = line.split()
                uvs.append((float(parts[1]), float(parts[2])))
            elif line.startswith("f "):
                parts = line.split()[1:]
                f_v = []
                f_uv = []
                for p in parts:
                    toks = p.split("/")
                    f_v.append(int(toks[0]) - 1)
                    f_uv.append(int(toks[1]) - 1 if len(toks) > 1 and toks[1] else 0)
                faces.append(f_v)
                face_uvs.append(f_uv)

    # Apply young European male morph targets (18yo lean Bavarian soldier)
    targets = [
        ("targets/macrodetails/caucasian-male-young.target.gz", 0.95),
        ("targets/macrodetails/universal-male-young-averagemuscle-averageweight.target.gz", 0.75),
    ]
    for rel_t, weight in targets:
        tpath = os.path.join(MPFB_DATA, rel_t)
        if not os.path.exists(tpath):
            continue
        with gzip.open(tpath, "rt", encoding="utf-8") as tf:
            for line in tf:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                parts = s.split()
                if len(parts) != 4:
                    continue
                vid = int(parts[0])
                dx, dy, dz = float(parts[1]), float(parts[2]), float(parts[3])
                if 0 <= vid < len(verts):
                    verts[vid] += Vector((dx * 0.1 * weight, -dz * 0.1 * weight, dy * 0.1 * weight))

    # Ground feet at Z = 0 and scale cleanly to Lukas's height (1.78m)
    vg_data = json.load(open(os.path.join(MPFB_DATA, "mesh_metadata", "basemesh_vertex_groups.json")))
    body_start, body_end = vg_data["body"][0]
    body_zs = [verts[i].z for i in range(body_start, body_end + 1)]
    min_z, max_z = min(body_zs), max(body_zs)
    cur_h = max_z - min_z
    scale_h = 1.78 / cur_h if cur_h > 0.1 else 1.0
    for i in range(len(verts)):
        v = verts[i]
        verts[i] = Vector((v.x * scale_h, v.y * scale_h, (v.z - min_z) * scale_h))

    return verts, uvs, faces, face_uvs, vg_data


def build_submesh_from_ranges(name, verts, uvs, faces, face_uvs, ranges):
    """Extract a clean Blender mesh object from hm08 vertex index ranges."""
    allowed = set()
    for a, b in ranges:
        allowed.update(range(a, b + 1))

    old_to_new = {}
    sub_verts = []
    sub_faces = []
    sub_fuvs = []
    for f, fuv in zip(faces, face_uvs):
        if all(v in allowed for v in f):
            nf = []
            for v in f:
                if v not in old_to_new:
                    old_to_new[v] = len(sub_verts)
                    sub_verts.append(verts[v])
                nf.append(old_to_new[v])
            sub_faces.append(nf)
            sub_fuvs.append(fuv)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(sub_verts, [], sub_faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly, fuv in zip(mesh.polygons, sub_fuvs):
        for li, uv_idx in zip(poly.loop_indices, fuv):
            if 0 <= uv_idx < len(uvs):
                uv_layer.data[li].uv = uvs[uv_idx]

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    set_smooth(obj)
    return obj, old_to_new


def paint_lukas_skin_textures(body_obj, tex_size=2048):
    """Paint a smooth, continuous 2048x2048 hand-painted Telltale-style skin & face
    texture directly onto the real hm08 UV map using MPFB2's official UV masks
    (zero per-vertex blocky dots)."""
    def load_mask(fname):
        img = bpy.data.images.load(os.path.join(MPFB_DATA, "textures", fname))
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))[:, :, 0]
        bpy.data.images.remove(img)
        if w != tex_size or h != tex_size:
            ys = (np.linspace(0, h - 1, tex_size)).astype(int)
            xs = (np.linspace(0, w - 1, tex_size)).astype(int)
            px = px[np.ix_(ys, xs)]
        return px

    mask_eyelids = load_mask("mpfb_eyelids.jpg")
    mask_lips = load_mask("mpfb_lips.jpg")
    mask_ears = load_mask("mpfb_ears.jpg")

    # Smooth painterly gouache skin base
    yy, xx = np.mgrid[0:tex_size, 0:tex_size].astype(np.float32)
    yn = yy / float(tex_size)
    xn = xx / float(tex_size)
    stroke = np.sin(xn * 65.0 + np.sin(yn * 32.0) * 1.4) * 0.5 + 0.5
    fine = np.sin(xn * 180.0) * np.cos(yn * 160.0) * 0.010

    base_r = np.full((tex_size, tex_size), 0.79, dtype=np.float32) + (stroke - 0.5) * 0.032 + fine
    base_g = np.full((tex_size, tex_size), 0.62, dtype=np.float32) + (stroke - 0.5) * 0.026 + fine
    base_b = np.full((tex_size, tex_size), 0.51, dtype=np.float32) + (stroke - 0.5) * 0.022 + fine

    # Subtle warmth in ears
    ew = np.clip(mask_ears * 0.16, 0.0, 1.0)
    base_r = base_r * (1.0 - ew) + 0.77 * ew
    base_g = base_g * (1.0 - ew) + 0.52 * ew
    base_b = base_b * (1.0 - ew) + 0.43 * ew

    # Natural muted male lips
    lip_w = np.clip(mask_lips * 0.78, 0.0, 1.0)
    base_r = base_r * (1.0 - lip_w) + 0.68 * lip_w
    base_g = base_g * (1.0 - lip_w) + 0.44 * lip_w
    base_b = base_b * (1.0 - lip_w) + 0.40 * lip_w

    # Crisp dark upper/lower lash rim inside eyelid mask
    lash_w = np.clip(mask_eyelids * 0.58, 0.0, 1.0)
    base_r = base_r * (1.0 - lash_w) + 0.18 * lash_w
    base_g = base_g * (1.0 - lash_w) + 0.13 * lash_w
    base_b = base_b * (1.0 - lash_w) + 0.10 * lash_w

    # Compute EXACT UV centers of both eyes from mpfb_eyelids.jpg (in Blender bottom-up row order)
    ey, ex = np.where(mask_eyelids > 0.35)
    if len(ex) > 0:
        ymid = 0.5 * (ey.min() + ey.max())
        eye_x_mean = float(ex.mean())
        # In hm08 UV space, forehead is toward smaller X (left of eyelids), nose/lips toward larger X
        brow_x = eye_x_mean - 36.0
        for side_mask in (ey < ymid, ey >= ymid):
            cy = float(ey[side_mask].mean())
            # Smooth elliptical blond-brown eyebrow arch right above each eye
            dy = (yy - cy) / 36.0
            dx = (xx - (brow_x + (dy * dy) * 7.0)) / 9.5
            brow_field = np.exp(-0.5 * (dx * dx + dy * dy) * 2.2)
            # Add fine hair-strand modulation along brow
            strand = 0.78 + 0.22 * np.sin(yy * 0.85 + xx * 0.25)
            bw = np.clip(brow_field * strand * 0.88, 0.0, 0.90)
            base_r = base_r * (1.0 - bw) + 0.36 * bw
            base_g = base_g * (1.0 - bw) + 0.26 * bw
            base_b = base_b * (1.0 - bw) + 0.16 * bw

        # Soft rosy warmth & subtle freckles across nose bridge + upper cheeks (between & below eyes)
        nose_x = eye_x_mean + 52.0
        dy_c = (yy - ymid) / 95.0
        dx_c = (xx - nose_x) / 38.0
        cheek_w = np.clip(np.exp(-0.5 * (dx_c * dx_c + dy_c * dy_c) * 1.8) * 0.16, 0.0, 0.16)
        base_r = base_r * (1.0 - cheek_w) + 0.82 * cheek_w
        base_g = base_g * (1.0 - cheek_w) + 0.54 * cheek_w
        base_b = base_b * (1.0 - cheek_w) + 0.44 * cheek_w

        # Delicate natural freckles (small soft dots, never blocky)
        rng = np.random.default_rng(1914)
        for _ in range(55):
            fx = nose_x + rng.normal(0.0, 20.0)
            fy = ymid + rng.normal(0.0, 58.0)
            r_px = rng.uniform(1.8, 3.2)
            x0, x1 = max(0, int(fx - 5)), min(tex_size, int(fx + 6))
            y0, y1 = max(0, int(fy - 5)), min(tex_size, int(fy + 6))
            sub_y, sub_x = np.mgrid[y0:y1, x0:x1]
            d2 = ((sub_x - fx) ** 2 + (sub_y - fy) ** 2) / (r_px * r_px)
            fw = np.exp(-d2 * 1.4) * 0.26
            base_r[y0:y1, x0:x1] *= (1.0 - fw * 0.45)
            base_g[y0:y1, x0:x1] *= (1.0 - fw * 0.60)
            base_b[y0:y1, x0:x1] *= (1.0 - fw * 0.70)

    rgba = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    rgba[:, :, 0] = np.clip(base_r, 0.0, 1.0)
    rgba[:, :, 1] = np.clip(base_g, 0.0, 1.0)
    rgba[:, :, 2] = np.clip(base_b, 0.0, 1.0)

    diff_img = bpy.data.images.new("Lukas_Skin_Diff", width=tex_size, height=tex_size, alpha=False)
    diff_img.pixels.foreach_set(rgba.ravel())
    diff_img.pack()

    mat = bpy.data.materials.new("Lukas_Skin_Mat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.64
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = diff_img
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_eye_material():
    """Crisp dark pupil + deep blue-grey iris + dark limbal ring + realistic sclera."""
    mat = bpy.data.materials.new("Lukas_Eye_Mat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Coat Weight"].default_value = 1.0

    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    sub_x = nodes.new("ShaderNodeMath")
    sub_x.operation = "SUBTRACT"
    sub_x.inputs[1].default_value = 0.5
    links.new(sep.outputs["X"], sub_x.inputs[0])

    mul_x = nodes.new("ShaderNodeMath")
    mul_x.operation = "MULTIPLY"
    links.new(sub_x.outputs["Value"], mul_x.inputs[0])
    links.new(sub_x.outputs["Value"], mul_x.inputs[1])

    sub_z = nodes.new("ShaderNodeMath")
    sub_z.operation = "SUBTRACT"
    sub_z.inputs[1].default_value = 0.5
    links.new(sep.outputs["Z"], sub_z.inputs[0])

    mul_z = nodes.new("ShaderNodeMath")
    mul_z.operation = "MULTIPLY"
    links.new(sub_z.outputs["Value"], mul_z.inputs[0])
    links.new(sub_z.outputs["Value"], mul_z.inputs[1])

    add_r = nodes.new("ShaderNodeMath")
    add_r.operation = "ADD"
    links.new(mul_x.outputs["Value"], add_r.inputs[0])
    links.new(mul_z.outputs["Value"], add_r.inputs[1])

    sqrt_r = nodes.new("ShaderNodeMath")
    sqrt_r.operation = "SQRT"
    links.new(add_r.outputs["Value"], sqrt_r.inputs[0])

    ramp = nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.00
    cr.elements[0].color = (0.015, 0.018, 0.022, 1.0)  # Solid dark pupil
    e_pup = cr.elements.new(0.115)
    e_pup.color = (0.018, 0.022, 0.028, 1.0)           # Crisp pupil edge
    cr.elements[1].position = 0.135
    cr.elements[1].color = (0.16, 0.30, 0.42, 1.0)     # Deep blue-grey iris
    e_iris2 = cr.elements.new(0.24)
    e_iris2.color = (0.24, 0.39, 0.50, 1.0)            # Outer iris glow
    e_limb = cr.elements.new(0.285)
    e_limb.color = (0.09, 0.15, 0.20, 1.0)             # Dark limbal ring
    e_scl = cr.elements.new(0.32)
    e_scl.color = (0.91, 0.89, 0.86, 1.0)              # Natural sclera

    links.new(sqrt_r.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_painterly_cloth_material(name, base_rgb, mud_rgb, piping_rgb=None, roughness=0.86, seed=1914):
    """Hand-painted Telltale-style wool/leather texture with subtle brushwork & mud wear."""
    size = 512
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    stroke = np.sin(xx * 58.0 + np.sin(yy * 26.0) * 1.4) * 0.5 + 0.5
    rng = np.random.default_rng(seed)
    noise = rng.uniform(-0.028, 0.028, (size, size)).astype(np.float32)

    mud_mask = np.clip((0.28 - yy) * 1.8 + (stroke - 0.5) * 0.28, 0.0, 0.45)
    rgba = np.ones((size, size, 4), dtype=np.float32)
    for c in range(3):
        col = base_rgb[c] * (1.0 - mud_mask) + mud_rgb[c] * mud_mask + (stroke - 0.5) * 0.042 + noise
        rgba[:, :, c] = np.clip(col, 0.0, 1.0)

    img = bpy.data.images.new(f"{name}_diff", width=size, height=size, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.04
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def extract_garment_from_body(body_obj, name, face_filter, offset_m, thickness_m, mat, flare_bottom_z=None, smooth_iters=3):
    """Derive tailored WW1 clothing directly from the real anatomical human mesh
    (zero primitive cylinders/spheres for body/garments)."""
    dup = body_obj.copy()
    dup.data = body_obj.data.copy()
    dup.name = name
    bpy.context.collection.objects.link(dup)

    bm = bmesh.new()
    bm.from_mesh(dup.data)
    bm.faces.ensure_lookup_table()
    to_del = [f for f in bm.faces if not face_filter(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=to_del, context="FACES")

    bm.verts.ensure_lookup_table()
    bm.normal_update()
    for v in bm.verts:
        extra = 0.0
        if flare_bottom_z is not None and v.co.z < flare_bottom_z:
            extra = (flare_bottom_z - v.co.z) * 0.16
        v.co += v.normal * (offset_m + extra)

    bm.to_mesh(dup.data)
    bm.free()

    sm = dup.modifiers.new("Smooth", "SMOOTH")
    sm.factor = 0.5
    sm.iterations = smooth_iters
    sol = dup.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = thickness_m
    sol.offset = 1.0
    bpy.context.view_layer.objects.active = dup
    bpy.ops.object.modifier_apply(modifier=sm.name)
    bpy.ops.object.modifier_apply(modifier=sol.name)

    dup.data.materials.clear()
    dup.data.materials.append(mat)
    set_smooth(dup)
    return dup


def build_hair_from_scalp(body_obj, mat_hair):
    """Sculpt Lukas's short messy 1914 blond-brown hair directly from the anatomical
    scalp surface so it hugs his skull naturally beneath the helmet."""
    def is_scalp(c):
        if c.z < 1.625:
            return False
        if c.y < -0.042 and c.z < 1.715:
            return False
        if abs(c.x) > 0.072 and c.z < 1.685:
            return False
        return True

    hair = extract_garment_from_body(body_obj, "Lukas_Hair", is_scalp, 0.004, 0.012, mat_hair, smooth_iters=5)
    for v in hair.data.vertices:
        wave = math.sin(v.co.x * 75.0 + v.co.z * 40.0) * 0.003
        v.co.x += wave * 0.4
        v.co.y += wave
    hair.data.update()
    set_smooth(hair)
    return hair


def build_pickelhaube_and_gear(body_obj, mat_helm, mat_brass, mat_leather, mat_red):
    """Build smooth-rimmed 1914 Pickelhaube (seated cleanly above brows), smooth
    standing feldgrau collar + red piping, brass buttons, leather belt, pouches,
    bread bag, and canteen fitted to Lukas's exact anatomical measurements."""
    gear = []
    head_vs = [v.co for v in body_obj.data.vertices if v.co.z > 1.56]
    head_top = max(c.z for c in head_vs)
    head_cx = sum(c.x for c in head_vs) / len(head_vs)
    head_cy = sum(c.y for c in head_vs) / len(head_vs)

    # 1. Smooth sculpted Pickelhaube dome + visor brim + leather chinstrap + brass spike
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=18, radius=0.114, location=(head_cx, head_cy + 0.006, head_top - 0.068))
    helm = bpy.context.active_object
    helm.name = "Lukas_Pickelhaube"
    # Keep upper hemisphere only + stretch slightly front-to-back for authentic cranium fit
    bm = bmesh.new()
    bm.from_mesh(helm.data)
    to_del = [f for f in bm.faces if f.calc_center_median().z < -0.008]
    bmesh.ops.delete(bm, geom=to_del, context="FACES")
    for v in bm.verts:
        v.co.y *= 1.12
        v.co.z *= 0.96
        if v.co.z < 0.015 and v.co.y < -0.05:
            v.co.y -= 0.022
            v.co.z -= 0.006
    bm.to_mesh(helm.data)
    bm.free()
    sol = helm.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.006
    bpy.ops.object.modifier_apply(modifier=sol.name)
    helm.data.materials.append(mat_helm)
    set_smooth(helm)
    gear.append(helm)

    # Smooth brass rim trim + Pickelhaube spike
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.022, radius2=0.004, depth=0.082, location=(head_cx, head_cy + 0.006, head_top + 0.070))
    spike = bpy.context.active_object
    spike.name = "Pickelhaube_Spike"
    spike.data.materials.append(mat_brass)
    set_smooth(spike)
    gear.append(spike)

    # 2. Smooth standing German military collar + crisp red piping ring
    neck_vs = [v.co for v in body_obj.data.vertices if 1.48 < v.co.z < 1.54 and abs(v.co.x) < 0.12]
    neck_cy = sum(c.y for c in neck_vs) / max(1, len(neck_vs))
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.074, depth=0.055, location=(0.0, neck_cy, 1.515))
    collar = bpy.context.active_object
    collar.name = "Tunic_StandingCollar"
    collar.data.materials.append(mat_helm)
    set_smooth(collar)
    gear.append(collar)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.0045, major_segments=32, minor_segments=10, location=(0.0, neck_cy, 1.542))
    piping = bpy.context.active_object
    piping.name = "Tunic_CollarRedPiping"
    piping.data.materials.append(mat_red)
    set_smooth(piping)
    gear.append(piping)

    # 6 brass tunic buttons along real chest contour
    front_chest = [v.co for v in body_obj.data.vertices if abs(v.co.x) < 0.014 and 1.03 < v.co.z < 1.48 and v.co.y < 0.0]
    for bz in np.linspace(1.06, 1.46, 6):
        nearest = min(front_chest, key=lambda p: abs(p.z - bz))
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.009, depth=0.005, location=(0.0, nearest.y - 0.016, bz), rotation=(math.pi / 2, 0, 0))
        btn = bpy.context.active_object
        btn.name = f"Tunic_Button_{bz:.2f}"
        btn.data.materials.append(mat_brass)
        set_smooth(btn)
        gear.append(btn)

    # 3. Leather waist belt + brass buckle + ammo pouches + bread bag + canteen
    def is_belt_band(c):
        return 0.995 < c.z < 1.050 and abs(c.x) < 0.22
    belt = extract_garment_from_body(body_obj, "Lukas_Belt", is_belt_band, 0.015, 0.008, mat_leather, smooth_iters=5)
    gear.append(belt)

    waist_front = min([v.co for v in body_obj.data.vertices if abs(v.co.x) < 0.02 and 1.00 < v.co.z < 1.05 and v.co.y < 0.0], key=lambda p: p.y)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, waist_front.y - 0.024, 1.022))
    buckle = bpy.context.active_object
    buckle.scale = (0.056, 0.014, 0.048)
    bpy.ops.object.transform_apply(scale=True)
    buckle.data.materials.append(mat_brass)
    gear.append(buckle)

    for sx in (-0.095, 0.095):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, waist_front.y - 0.018, 1.015))
        pouch = bpy.context.active_object
        pouch.scale = (0.078, 0.036, 0.072)
        bpy.ops.object.transform_apply(scale=True)
        pouch.data.materials.append(mat_leather)
        gear.append(pouch)

    waist_back = max([v.co for v in body_obj.data.vertices if abs(v.co.x) < 0.05 and 0.94 < v.co.z < 1.04 and v.co.y > 0.0], key=lambda p: p.y)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.09, waist_back.y + 0.04, 0.96))
    bbag = bpy.context.active_object
    bbag.scale = (0.14, 0.065, 0.14)
    bpy.ops.object.transform_apply(scale=True)
    bbag.data.materials.append(mat_helm)
    gear.append(bbag)

    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.042, depth=0.14, location=(0.11, waist_back.y + 0.035, 0.95))
    canteen = bpy.context.active_object
    canteen.scale = (1.0, 0.65, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    canteen.data.materials.append(mat_leather)
    set_smooth(canteen)
    gear.append(canteen)

    return gear


def build_official_game_engine_rig(verts, vg_data):
    """Build MakeHuman's official 53-bone game_engine rig positioned accurately
    from the morphed hm08 joint cubes & vertices."""
    rig_json = json.load(open(os.path.join(MPFB_DATA, "rigs", "standard", "rig.game_engine.json")))
    arm_data = bpy.data.armatures.new("Lukas_GameEngine_Rig")
    arm_obj = bpy.data.objects.new("Lukas_Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def resolve_pos(spec):
        strat = spec.get("strategy", "")
        if strat == "CUBE":
            cname = spec.get("cube_name", "")
            if cname in vg_data:
                pts = []
                for a, b in vg_data[cname]:
                    pts.extend(verts[a:b + 1])
                if pts:
                    return sum(pts, Vector((0, 0, 0))) / float(len(pts))
        if strat in ("MEAN", "VERTEX") and "vertex_indices" in spec:
            pts = [verts[i] for i in spec["vertex_indices"] if 0 <= i < len(verts)]
            if pts:
                return sum(pts, Vector((0, 0, 0))) / float(len(pts))
        dp = spec.get("default_position", [0, 0, 0])
        return Vector((dp[0], dp[1], dp[2]))

    # Pass 1: create all bones
    for bname, binfo in rig_json.items():
        b = eb.new(bname)
        h = resolve_pos(binfo["head"])
        t = resolve_pos(binfo["tail"])
        if (t - h).length < 0.005:
            t = h + Vector((0, 0, 0.04))
        b.head = h
        b.tail = t
        b.roll = float(binfo.get("roll", 0.0))

    # Pass 2: parent hierarchy
    for bname, binfo in rig_json.items():
        pname = binfo.get("parent", "")
        if pname and pname in eb:
            eb[bname].parent = eb[pname]

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def apply_official_weights(body_obj, body_map, arm_obj):
    """Apply MakeHuman's official artist-painted game_engine weights to body_obj."""
    wdata = json.load(open(os.path.join(MPFB_DATA, "rigs", "standard", "weights.game_engine.json")))
    weights_dict = wdata.get("weights", wdata)
    for bname, pairs in weights_dict.items():
        if bname not in arm_obj.data.bones:
            continue
        vg = body_obj.vertex_groups.new(name=bname)
        for old_vid, w in pairs:
            if old_vid in body_map and w > 0.001:
                vg.add([body_map[old_vid]], float(w), "REPLACE")
    body_obj.parent = arm_obj
    mod = body_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj


def transfer_weights(src_body, target_obj, arm_obj):
    """Transfer artist skinning weights from the real human body onto uniform/gear."""
    for vg in src_body.vertex_groups:
        if vg.name not in target_obj.vertex_groups:
            target_obj.vertex_groups.new(name=vg.name)
    dt = target_obj.modifiers.new("TransferWeights", "DATA_TRANSFER")
    dt.object = src_body
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=dt.name)
    target_obj.parent = arm_obj
    mod = target_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj


def add_facial_blendshapes(body_obj):
    body_obj.shape_key_add(name="Basis", from_mix=False)
    head_top = max(v.co.z for v in body_obj.data.vertices)
    mouth_z = head_top - 0.161
    brow_z = head_top - 0.083
    for exp_name, (mouth_dz, brow_dz) in {
        "smile": (0.005, 0.002),
        "angry": (-0.003, -0.006),
        "sad": (-0.005, 0.004),
        "shock": (-0.008, 0.007),
        "pain": (-0.004, -0.005),
        "tired": (-0.002, -0.003),
    }.items():
        sk = body_obj.shape_key_add(name=exp_name, from_mix=False)
        for v in sk.data:
            if v.co.y < -0.04 and abs(v.co.x) < 0.06:
                if abs(v.co.z - mouth_z) < 0.025:
                    w = 1.0 - abs(v.co.z - mouth_z) / 0.025
                    v.co.z += mouth_dz * w
                if abs(v.co.z - brow_z) < 0.020:
                    w = 1.0 - abs(v.co.z - brow_z) / 0.020
                    v.co.z += brow_dz * w


def render_four_views():
    """Render 4 Cycles 64-sample 1024x1024 views with subtle Telltale Freestyle ink outlines."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.image_settings.file_format = "PNG"

    # Subtle Telltale ink outline
    scene.render.use_freestyle = True
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    if not vl.freestyle_settings.linesets:
        vl.freestyle_settings.linesets.new("InkOutline")
    ls = vl.freestyle_settings.linesets[0]
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("InkStyle")
    ls.linestyle.thickness = 1.15
    ls.linestyle.color = (0.06, 0.055, 0.05)

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.18, 0.175, 0.165, 1.0)
    bg.inputs[1].default_value = 0.7

    # Three-point cinematic studio lighting
    def area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
        return lo

    area("KeyLight", (2.0, -2.6, 2.4), (0, 0, 1.25), 180.0, 2.2, (1.0, 0.95, 0.88))
    area("FillLight", (-2.2, -2.0, 1.8), (0, 0, 1.20), 75.0, 2.5, (0.80, 0.88, 1.0))
    area("RimLight", (0.8, 2.4, 2.2), (0, 0, 1.35), 140.0, 2.0, (0.95, 0.90, 0.82))

    # Studio floor
    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0, 0, 0))
    floor = bpy.context.active_object
    fmat = make_painterly_cloth_material("StudioFloor", (0.24, 0.23, 0.21), (0.18, 0.17, 0.16), None, 0.92, 99)
    floor.data.materials.append(fmat)

    cam_data = bpy.data.cameras.new("RenderCam")
    cam_obj = bpy.data.objects.new("RenderCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    views = [
        ("lukas_front.png", (0.0, -2.85, 1.02), (0.0, 0.0, 0.96), 52.0),
        ("lukas_side.png", (2.85, -0.15, 1.02), (0.0, 0.0, 0.96), 52.0),
        ("lukas_rear.png", (0.0, 2.85, 1.02), (0.0, 0.0, 0.96), 52.0),
        ("lukas_face_closeup.png", (0.14, -0.72, 1.66), (0.0, -0.02, 1.64), 85.0),
    ]
    for fname, loc, target, lens in views:
        cam_data.lens = lens
        cam_obj.location = Vector(loc)
        cam_obj.rotation_euler = (Vector(target) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        out_path = os.path.join(OUT_RENDERS, fname)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print("RENDER_OK:", out_path)


def main():
    clear_scene()
    verts, uvs, faces, face_uvs, vg_data = load_hm08_base()

    # 1. Real anatomical body, eyeballs, and hair
    body_obj, body_map = build_submesh_from_ranges("Lukas_Body", verts, uvs, faces, face_uvs, vg_data["body"])
    eye_l, _ = build_submesh_from_ranges("Lukas_Eye_L", verts, uvs, faces, face_uvs, vg_data["helper-l-eye"])
    eye_r, _ = build_submesh_from_ranges("Lukas_Eye_R", verts, uvs, faces, face_uvs, vg_data["helper-r-eye"])

    mat_skin = paint_lukas_skin_textures(body_obj, tex_size=2048)
    mat_eye = make_eye_material()
    body_obj.data.materials.append(mat_skin)
    eye_l.data.materials.append(mat_eye)
    eye_r.data.materials.append(mat_eye)

    # 2. Painterly WW1 German 1910 materials
    mat_feldgrau = make_painterly_cloth_material("Lukas_Feldgrau", (0.34, 0.38, 0.32), (0.20, 0.17, 0.13), (0.58, 0.14, 0.14), 0.86, 1914)
    mat_trousers = make_painterly_cloth_material("Lukas_Trousers", (0.30, 0.33, 0.29), (0.18, 0.15, 0.11), None, 0.88, 1915)
    mat_boots = make_painterly_cloth_material("Lukas_Jackboots", (0.11, 0.10, 0.09), (0.22, 0.18, 0.13), None, 0.44, 1916)
    mat_leather = make_painterly_cloth_material("Lukas_Leather", (0.20, 0.13, 0.08), (0.12, 0.08, 0.05), None, 0.48, 1917)
    mat_helm = make_painterly_cloth_material("Lukas_Helmet", (0.38, 0.39, 0.32), (0.22, 0.20, 0.15), None, 0.62, 1918)
    mat_brass = make_painterly_cloth_material("Lukas_Brass", (0.64, 0.52, 0.24), (0.35, 0.28, 0.12), None, 0.35, 1919)
    mat_red = make_painterly_cloth_material("Lukas_RedPiping", (0.62, 0.13, 0.13), (0.35, 0.08, 0.08), None, 0.82, 1920)
    mat_hair = make_painterly_cloth_material("Lukas_HairMat", (0.46, 0.35, 0.21), (0.28, 0.20, 0.12), None, 0.78, 1921)

    # 3. Tailored WW1 1910 feldgrau tunic, trousers, jackboots & hair derived from real anatomy
    tunic = extract_garment_from_body(
        body_obj, "Lukas_Tunic",
        lambda c: (0.80 < c.z < 1.505 and abs(c.x) < 0.455),
        offset_m=0.009, thickness_m=0.006, mat=mat_feldgrau, flare_bottom_z=1.00, smooth_iters=4,
    )
    trousers = extract_garment_from_body(
        body_obj, "Lukas_Trousers",
        lambda c: (0.34 < c.z < 0.98 and abs(c.x) < 0.28),
        offset_m=0.007, thickness_m=0.005, mat=mat_trousers, smooth_iters=4,
    )
    boots = extract_garment_from_body(
        body_obj, "Lukas_Jackboots",
        lambda c: (c.z <= 0.38 and abs(c.x) < 0.28),
        offset_m=0.012, thickness_m=0.008, mat=mat_boots, smooth_iters=9,
    )
    hair = build_hair_from_scalp(body_obj, mat_hair)
    gear = build_pickelhaube_and_gear(body_obj, mat_helm, mat_brass, mat_leather, mat_red)

    # 4. Official 53-bone MakeHuman game_engine rig + artist weights + 6 blendshapes
    arm_obj = build_official_game_engine_rig(verts, vg_data)
    apply_official_weights(body_obj, body_map, arm_obj)
    add_facial_blendshapes(body_obj)

    for part in [eye_l, eye_r, tunic, trousers, boots, hair] + gear:
        transfer_weights(body_obj, part, arm_obj)

    # Count total triangles
    deps = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for o in [body_obj, eye_l, eye_r, tunic, trousers, boots, hair] + gear:
        eo = o.evaluated_get(deps)
        m = eo.to_mesh()
        m.calc_loop_triangles()
        total_tris += len(m.loop_triangles)
        eo.to_mesh_clear()

    # 5. Export lukas_real.glb BEFORE adding studio lights/floor
    bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", export_morph=True, export_skins=True)
    print(f"LUKAS_REAL_OK: bones={len(arm_obj.data.bones)} blendshapes=6 total_tris={total_tris} glb={OUT_GLB}")

    # 6. Render 4 Cycles 64-sample 1024x1024 views
    render_four_views()


if __name__ == "__main__":
    main()
