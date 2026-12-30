#!/usr/bin/env python3
"""THE BIG WAR — Blender 5.3+ Headless Procedural Asset Generator.
Generates glTF 2.0 (.glb) assets with painterly procedural textures (diffuse,
normal, roughness), 24-bone rigs, 6 facial blendshapes, and 2 LODs for Mali-G57.

Usage:
  blender --background --python tools/blender/generate_pass2_assets.py -- <target>
Targets: lukas | emile | oliver | trench | gewehr98 | leeenfield | all
"""

import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHAR_DIR = os.path.join(REPO_ROOT, "assets", "characters")
ENV_DIR = os.path.join(REPO_ROOT, "assets", "environments")
WEAP_DIR = os.path.join(REPO_ROOT, "assets", "weapons")
for d in (CHAR_DIR, ENV_DIR, WEAP_DIR):
    os.makedirs(d, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_painterly_material(name, base_rgb, accent_rgb, roughness_val=0.84, tex_size=256, seed=42):
    """Create a Principled BSDF with generated painterly diffuse, normal, and roughness maps."""
    rng = random.Random(seed)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.05
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Painterly diffuse image
    diff_img = bpy.data.images.new(f"{name}_diff", width=tex_size, height=tex_size, alpha=False)
    norm_img = bpy.data.images.new(f"{name}_norm", width=tex_size, height=tex_size, alpha=False)
    rough_img = bpy.data.images.new(f"{name}_rough", width=tex_size, height=tex_size, alpha=False)
    norm_img.colorspace_settings.name = "Non-Color"
    rough_img.colorspace_settings.name = "Non-Color"

    diff_px = [0.0] * (tex_size * tex_size * 4)
    norm_px = [0.0] * (tex_size * tex_size * 4)
    rough_px = [0.0] * (tex_size * tex_size * 4)

    for y in range(tex_size):
        fy = y / float(tex_size)
        for x in range(tex_size):
            fx = x / float(tex_size)
            stroke = math.sin(fx * 28.0 + math.sin(fy * 14.0) * 1.4) * 0.5 + 0.5
            grain = rng.uniform(-0.04, 0.04)
            blend = max(0.0, min(1.0, stroke * 0.35 + fy * 0.25 + grain))
            r = max(0.0, min(1.0, base_rgb[0] * (1.0 - blend) + accent_rgb[0] * blend))
            g = max(0.0, min(1.0, base_rgb[1] * (1.0 - blend) + accent_rgb[1] * blend))
            b = max(0.0, min(1.0, base_rgb[2] * (1.0 - blend) + accent_rgb[2] * blend))
            idx = (y * tex_size + x) * 4
            diff_px[idx] = r
            diff_px[idx + 1] = g
            diff_px[idx + 2] = b
            diff_px[idx + 3] = 1.0

            nx = 0.5 + math.cos(fx * 28.0) * 0.08
            ny = 0.5 + math.sin(fy * 22.0) * 0.08
            norm_px[idx] = nx
            norm_px[idx + 1] = ny
            norm_px[idx + 2] = 0.96
            norm_px[idx + 3] = 1.0

            rv = max(0.3, min(0.98, roughness_val + grain * 1.2))
            rough_px[idx] = rv
            rough_px[idx + 1] = rv
            rough_px[idx + 2] = rv
            rough_px[idx + 3] = 1.0

    diff_img.pixels.foreach_set(diff_px)
    norm_img.pixels.foreach_set(norm_px)
    rough_img.pixels.foreach_set(rough_px)
    diff_img.pack()
    norm_img.pack()
    rough_img.pack()

    tex_diff = nodes.new("ShaderNodeTexImage")
    tex_diff.image = diff_img
    links.new(tex_diff.outputs["Color"], bsdf.inputs["Base Color"])

    tex_rough = nodes.new("ShaderNodeTexImage")
    tex_rough.image = rough_img
    links.new(tex_rough.outputs["Color"], bsdf.inputs["Roughness"])

    tex_norm = nodes.new("ShaderNodeTexImage")
    tex_norm.image = norm_img
    norm_map = nodes.new("ShaderNodeNormalMap")
    norm_map.inputs["Strength"].default_value = 0.35
    links.new(tex_norm.outputs["Color"], norm_map.inputs["Color"])
    links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def add_prim(kind, name, loc, scale, rot=(0.0, 0.0, 0.0), mat=None, segs=16):
    if kind == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=0.5, depth=1.0, location=loc, rotation=rot)
    elif kind == "uvsphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=max(8, segs // 2), radius=0.5, location=loc, rotation=rot)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=0.5, radius2=0.08, depth=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def count_tris(objs):
    deps = bpy.context.evaluated_depsgraph_get()
    total = 0
    for o in objs:
        if o.type != "MESH":
            continue
        eo = o.evaluated_get(deps)
        mesh = eo.to_mesh()
        mesh.calc_loop_triangles()
        total += len(mesh.loop_triangles)
        eo.to_mesh_clear()
    return total


def build_humanoid_rig(name, height_m):
    """64-bone production humanoid rig:
    7 core spine/head + 3 face (jaw, eyes) + 10 arms/twist + 30 fingers
    + 8 legs/feet + 6 secondary overlap & weapon sockets = 64 bones."""
    s = height_m / 1.78
    arm_data = bpy.data.armatures.new(f"{name}_Rig")
    arm_obj = bpy.data.objects.new(f"{name}_Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def bone(bname, head, tail, parent=None):
        b = eb.new(bname)
        b.head = Vector(head) * s
        b.tail = Vector(tail) * s
        if parent:
            b.parent = eb[parent]
        return b

    # 1. Core Root & Spine Chain (7)
    bone("Root", (0, 0, 0.0), (0, 0, 0.12))
    bone("Pelvis", (0, 0, 0.92), (0, 0, 1.04), "Root")
    bone("Spine", (0, 0, 1.04), (0, 0, 1.20), "Pelvis")
    bone("Spine1", (0, 0, 1.20), (0, 0, 1.36), "Spine")
    bone("Chest", (0, 0, 1.36), (0, 0, 1.52), "Spine1")
    bone("Neck", (0, 0, 1.52), (0, 0, 1.60), "Chest")
    bone("Head", (0, 0, 1.60), (0, 0, 1.78), "Neck")

    # 2. Facial Articulation (3)
    bone("Jaw", (0, -0.02, 1.63), (0, -0.09, 1.59), "Head")
    bone("Eye_L", (-0.032, -0.075, 1.685), (-0.032, -0.105, 1.685), "Head")
    bone("Eye_R", (0.032, -0.075, 1.685), (0.032, -0.105, 1.685), "Head")

    # 3. Arms + Forearm Twist (10) & Full 5-Finger Articulated Hands (30)
    finger_offsets = [
        ("Thumb", -0.030, -0.022, 0.895, 0.022),
        ("Index", -0.018, -0.010, 0.855, 0.025),
        ("Middle", -0.004, -0.008, 0.850, 0.027),
        ("Ring", 0.010, -0.006, 0.853, 0.025),
        ("Pinky", 0.022, -0.004, 0.860, 0.020),
    ]
    for side, sign in (("L", -1.0), ("R", 1.0)):
        bone(f"Clavicle_{side}", (0.04 * sign, 0, 1.46), (0.17 * sign, 0, 1.46), "Chest")
        bone(f"UpperArm_{side}", (0.17 * sign, 0, 1.46), (0.20 * sign, 0, 1.18), f"Clavicle_{side}")
        bone(f"Forearm_{side}", (0.20 * sign, 0, 1.18), (0.215 * sign, 0, 1.04), f"UpperArm_{side}")
        bone(f"ForearmTwist_{side}", (0.215 * sign, 0, 1.04), (0.225 * sign, 0, 0.92), f"Forearm_{side}")
        bone(f"Hand_{side}", (0.225 * sign, 0, 0.92), (0.230 * sign, 0, 0.85), f"ForearmTwist_{side}")

        for fname, fy, fx_off, fz, seg_len in finger_offsets:
            bx = (0.228 + fx_off) * sign
            bone(f"{fname}_01_{side}", (bx, fy, fz), (bx, fy, fz - seg_len), f"Hand_{side}")
            bone(f"{fname}_02_{side}", (bx, fy, fz - seg_len), (bx, fy, fz - seg_len * 1.85), f"{fname}_01_{side}")
            bone(f"{fname}_03_{side}", (bx, fy, fz - seg_len * 1.85), (bx, fy, fz - seg_len * 2.55), f"{fname}_02_{side}")

    # 4. Legs & Feet (8)
    for side, sign in (("L", -1.0), ("R", 1.0)):
        bone(f"Thigh_{side}", (0.10 * sign, 0, 0.90), (0.10 * sign, 0, 0.48), "Pelvis")
        bone(f"Shin_{side}", (0.10 * sign, 0, 0.48), (0.10 * sign, 0, 0.10), f"Thigh_{side}")
        bone(f"Foot_{side}", (0.10 * sign, 0, 0.10), (0.10 * sign, -0.14, 0.03), f"Shin_{side}")
        bone(f"Toe_{side}", (0.10 * sign, -0.14, 0.03), (0.10 * sign, -0.22, 0.02), f"Foot_{side}")

    # 5. Secondary Overlap (Coat Tails / Pack) & Weapon Sockets (6)
    bone("CoatTail_L", (-0.14, 0.02, 0.94), (-0.16, 0.04, 0.68), "Pelvis")
    bone("CoatTail_R", (0.14, 0.02, 0.94), (0.16, 0.04, 0.68), "Pelvis")
    bone("CoatTail_B", (0.0, 0.12, 0.94), (0.0, 0.15, 0.64), "Pelvis")
    bone("GearPack", (0.0, 0.13, 1.32), (0.0, 0.22, 1.24), "Chest")
    bone("WeaponSocket_R", (0.23, -0.02, 0.88), (0.23, -0.12, 0.88), "Hand_R")
    bone("WeaponSocket_L", (-0.23, -0.02, 0.88), (-0.23, -0.12, 0.88), "Hand_L")

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def add_facial_blendshapes(mesh_obj, head_z):
    mesh_obj.shape_key_add(name="Basis", from_mix=False)
    expressions = {
        "smile": (0.008, -0.006, 0.006),
        "angry": (-0.005, -0.008, -0.008),
        "sad": (-0.004, -0.004, -0.010),
        "shock": (0.004, -0.012, 0.012),
        "pain": (-0.006, -0.010, -0.006),
        "tired": (-0.002, -0.004, -0.005),
    }
    for exp_name, (dx, dy, dz) in expressions.items():
        sk = mesh_obj.shape_key_add(name=exp_name, from_mix=False)
        for v in sk.data:
            if v.co.z > head_z - 0.10 and v.co.y < -0.04:
                w = max(0.0, 1.0 - abs(v.co.z - head_z) / 0.12)
                v.co.x += dx * w * (1.0 if v.co.x >= 0 else -1.0)
                v.co.y += dy * w
                v.co.z += dz * w


def assign_smooth_bone_weights(mesh_obj, arm_obj, max_influences=4):
    """Smooth distance-blended multi-bone skinning (up to 4 bones per vertex)
    against bone segments so elbows, knees, shoulders, and fingers deform organically."""
    skip = {"Root", "WeaponSocket_R", "WeaponSocket_L"}
    bone_segs = []
    for b in arm_obj.data.bones:
        if b.name in skip:
            continue
        bone_segs.append((b.name, b.head_local.copy(), b.tail_local.copy()))
    vgroups = {b.name: mesh_obj.vertex_groups.new(name=b.name) for b in arm_obj.data.bones}

    for v in mesh_obj.data.vertices:
        p = v.co
        scored = []
        for bname, h, t in bone_segs:
            ab = t - h
            ab_len2 = ab.length_squared
            if ab_len2 < 1e-8:
                d2 = (p - h).length_squared
            else:
                proj = max(0.0, min(1.0, (p - h).dot(ab) / ab_len2))
                closest = h + ab * proj
                d2 = (p - closest).length_squared
            scored.append((d2, bname))
        scored.sort(key=lambda item: item[0])
        top = scored[:max_influences]
        inv_w = [1.0 / (d2 + 0.0006) for d2, _ in top]
        w_sum = sum(inv_w)
        for (d2, bname), w in zip(top, inv_w):
            nw = w / w_sum
            if nw >= 0.02:
                vgroups[bname].add([v.index], nw, "REPLACE")


def generate_protagonist(char_id, height_m, uniform_rgb, trim_rgb, skin_rgb, headgear, seed):
    clear_scene()
    s = height_m / 1.78
    mat_uni = make_painterly_material(f"{char_id}_Uniform", uniform_rgb, trim_rgb, 0.86, 256, seed)
    mat_skin = make_painterly_material(f"{char_id}_Skin", skin_rgb, (skin_rgb[0] * 0.82, skin_rgb[1] * 0.76, skin_rgb[2] * 0.72), 0.78, 256, seed + 1)
    mat_leather = make_painterly_material(f"{char_id}_Leather", (0.20, 0.14, 0.10), (0.12, 0.08, 0.06), 0.52, 256, seed + 2)
    mat_metal = make_painterly_material(f"{char_id}_Metal", (0.30, 0.31, 0.28), (0.16, 0.17, 0.15), 0.42, 256, seed + 3)

    parts = []
    # Detailed Torso, chest, collar, tunic skirt, lapels
    parts.append(add_prim("cyl", "Torso", (0, 0, 1.24 * s), (0.35 * s, 0.22 * s, 0.48 * s), mat=mat_uni, segs=24))
    parts.append(add_prim("uvsphere", "ChestSculpt", (0, -0.02 * s, 1.36 * s), (0.37 * s, 0.24 * s, 0.24 * s), mat=mat_uni, segs=20))
    parts.append(add_prim("cyl", "TunicSkirt", (0, 0, 0.89 * s), (0.37 * s, 0.25 * s, 0.30 * s), mat=mat_uni, segs=24))
    parts.append(add_prim("cyl", "Collar", (0, 0, 1.50 * s), (0.16 * s, 0.16 * s, 0.065 * s), mat=mat_uni, segs=20))
    parts.append(add_prim("cyl", "Neck", (0, 0, 1.55 * s), (0.11 * s, 0.11 * s, 0.12 * s), mat=mat_skin, segs=18))

    # Sculpted Head: cranium, jaw, cheekbones, brow ridge, nose, ears
    parts.append(add_prim("uvsphere", "Head", (0, -0.01 * s, 1.68 * s), (0.18 * s, 0.21 * s, 0.23 * s), mat=mat_skin, segs=28))
    parts.append(add_prim("uvsphere", "Jaw", (0, -0.03 * s, 1.605 * s), (0.135 * s, 0.15 * s, 0.09 * s), mat=mat_skin, segs=20))
    parts.append(add_prim("cube", "BrowRidge", (0, -0.095 * s, 1.705 * s), (0.115 * s, 0.035 * s, 0.024 * s), mat=mat_skin))
    parts.append(add_prim("uvsphere", "Nose", (0, -0.112 * s, 1.665 * s), (0.030 * s, 0.042 * s, 0.052 * s), mat=mat_skin, segs=14))
    for sign in (-1.0, 1.0):
        parts.append(add_prim("uvsphere", f"Ear_{sign}", (0.092 * sign * s, 0.005 * s, 1.67 * s), (0.024 * s, 0.042 * s, 0.062 * s), mat=mat_skin, segs=12))
        parts.append(add_prim("uvsphere", f"EyeBall_{sign}", (0.032 * sign * s, -0.092 * s, 1.685 * s), (0.024 * s, 0.022 * s, 0.022 * s), mat=mat_metal, segs=12))

    # Belt, buckle, ammo pouches, canteen, bread bag
    parts.append(add_prim("cyl", "Belt", (0, 0, 1.02 * s), (0.37 * s, 0.25 * s, 0.06 * s), mat=mat_leather, segs=24))
    parts.append(add_prim("cube", "BeltBuckle", (0, -0.13 * s, 1.02 * s), (0.062 * s, 0.022 * s, 0.052 * s), mat=mat_metal))
    for px in (-0.11, -0.05, 0.05, 0.11):
        parts.append(add_prim("cube", f"Pouch_{px}", (px * s, -0.135 * s, 1.01 * s), (0.048 * s, 0.042 * s, 0.076 * s), mat=mat_leather))
    parts.append(add_prim("uvsphere", "Canteen", (0.14 * s, 0.11 * s, 0.96 * s), (0.08 * s, 0.06 * s, 0.14 * s), mat=mat_metal, segs=14))
    parts.append(add_prim("cube", "BreadBag", (-0.12 * s, 0.12 * s, 0.95 * s), (0.14 * s, 0.07 * s, 0.15 * s), mat=mat_uni))

    # Arms, elbows, cuffs, hands + articulated 5-finger geometry, legs, knees, boots
    for side, sign in (("L", -1.0), ("R", 1.0)):
        parts.append(add_prim("uvsphere", f"Shoulder_{side}", (0.195 * sign * s, 0, 1.44 * s), (0.135 * s, 0.135 * s, 0.135 * s), mat=mat_uni, segs=18))
        parts.append(add_prim("cyl", f"UpperArm_{side}", (0.205 * sign * s, 0, 1.29 * s), (0.105 * s, 0.105 * s, 0.28 * s), mat=mat_uni, segs=18))
        parts.append(add_prim("uvsphere", f"Elbow_{side}", (0.212 * sign * s, 0, 1.16 * s), (0.095 * s, 0.095 * s, 0.095 * s), mat=mat_uni, segs=14))
        parts.append(add_prim("cyl", f"Forearm_{side}", (0.220 * sign * s, 0, 1.04 * s), (0.088 * s, 0.088 * s, 0.24 * s), mat=mat_uni, segs=18))
        parts.append(add_prim("cyl", f"Cuff_{side}", (0.224 * sign * s, 0, 0.93 * s), (0.096 * s, 0.096 * s, 0.045 * s), mat=mat_uni, segs=16))
        parts.append(add_prim("cube", f"Palm_{side}", (0.228 * sign * s, -0.005 * s, 0.88 * s), (0.042 * s, 0.072 * s, 0.075 * s), mat=mat_skin))
        for fi, fy in enumerate((-0.028, -0.016, -0.004, 0.008, 0.020)):
            flen = 0.055 if fi != 0 else 0.042
            parts.append(add_prim("cyl", f"Finger_{side}_{fi}", (0.230 * sign * s, fy * s, (0.835 if fi != 0 else 0.870) * s), (0.014 * s, 0.014 * s, flen * s), mat=mat_skin, segs=8))

        parts.append(add_prim("cyl", f"Thigh_{side}", (0.10 * sign * s, 0, 0.67 * s), (0.15 * s, 0.15 * s, 0.39 * s), mat=mat_uni, segs=20))
        parts.append(add_prim("uvsphere", f"Knee_{side}", (0.10 * sign * s, -0.01 * s, 0.48 * s), (0.125 * s, 0.125 * s, 0.12 * s), mat=mat_uni, segs=16))
        parts.append(add_prim("cyl", f"Shin_{side}", (0.10 * sign * s, 0, 0.29 * s), (0.12 * s, 0.12 * s, 0.38 * s), mat=mat_leather, segs=20))
        parts.append(add_prim("cube", f"Boot_{side}", (0.10 * sign * s, -0.05 * s, 0.055 * s), (0.11 * s, 0.25 * s, 0.105 * s), mat=mat_leather))
        parts.append(add_prim("cube", f"BootSole_{side}", (0.10 * sign * s, -0.05 * s, 0.012 * s), (0.118 * s, 0.26 * s, 0.024 * s), mat=mat_metal))

    # Nation-specific headgear & gear
    if headgear == "pickelhaube":
        parts.append(add_prim("uvsphere", "HelmetDome", (0, -0.01 * s, 1.745 * s), (0.215 * s, 0.235 * s, 0.17 * s), mat=mat_metal, segs=24))
        parts.append(add_prim("cyl", "HelmetRim", (0, -0.01 * s, 1.71 * s), (0.23 * s, 0.25 * s, 0.025 * s), mat=mat_metal, segs=24))
        parts.append(add_prim("cone", "PickelSpike", (0, -0.01 * s, 1.875 * s), (0.048 * s, 0.048 * s, 0.115 * s), mat=mat_metal, segs=16))
        parts.append(add_prim("cyl", "BlanketRoll", (0.0, 0.02 * s, 1.24 * s), (0.105 * s, 0.105 * s, 0.58 * s), rot=(0.0, 0.65, 0.0), mat=mat_leather, segs=18))
    elif headgear == "adrian":
        parts.append(add_prim("uvsphere", "AdrianDome", (0, -0.01 * s, 1.745 * s), (0.225 * s, 0.255 * s, 0.155 * s), mat=mat_metal, segs=24))
        parts.append(add_prim("cyl", "AdrianBrim", (0, -0.01 * s, 1.715 * s), (0.255 * s, 0.285 * s, 0.018 * s), mat=mat_metal, segs=24))
        parts.append(add_prim("cube", "AdrianComb", (0, -0.01 * s, 1.825 * s), (0.032 * s, 0.19 * s, 0.042 * s), mat=mat_metal))
        parts.append(add_prim("cube", "SketchbookPack", (0, 0.155 * s, 1.26 * s), (0.25 * s, 0.11 * s, 0.29 * s), mat=mat_leather))
    elif headgear == "officer_cap":
        parts.append(add_prim("cyl", "CapCrown", (0, -0.01 * s, 1.785 * s), (0.225 * s, 0.235 * s, 0.082 * s), mat=mat_uni, segs=24))
        parts.append(add_prim("cyl", "CapBand", (0, -0.01 * s, 1.745 * s), (0.205 * s, 0.215 * s, 0.035 * s), mat=mat_leather, segs=24))
        parts.append(add_prim("cube", "CapVisor", (0, -0.125 * s, 1.74 * s), (0.175 * s, 0.085 * s, 0.016 * s), rot=(0.2, 0.0, 0.0), mat=mat_leather))
        parts.append(add_prim("cube", "SamBrowneStrap", (0, 0.0, 1.24 * s), (0.042 * s, 0.255 * s, 0.55 * s), rot=(0.0, -0.58, 0.0), mat=mat_leather))

    # Join into single skinned character mesh
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = f"{char_id}_Mesh"

    # Subsurf level 1 -> ~18k-21k tris LOD0
    sub = body.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    bpy.ops.object.modifier_apply(modifier=sub.name)

    # Smart UV project
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Add 64-bone rig + smooth 4-bone weights + 6 facial blendshapes
    arm_obj = build_humanoid_rig(char_id, height_m)
    assign_smooth_bone_weights(body, arm_obj, max_influences=4)
    body.parent = arm_obj
    arm_mod = body.modifiers.new("Armature", "ARMATURE")
    arm_mod.object = arm_obj
    add_facial_blendshapes(body, 1.68 * s)

    lod0_tris = count_tris([body])
    lod0_path = os.path.join(CHAR_DIR, f"{char_id}_lod0.glb")
    bpy.ops.export_scene.gltf(filepath=lod0_path, export_format="GLB", export_morph=True, export_skins=True)

    # LOD1 (~10k tris target: decimate ratio scaled to hit ~10,000 tris)
    body_lod1 = body.copy()
    body_lod1.data = body.data.copy()
    bpy.context.collection.objects.link(body_lod1)
    if body_lod1.data.shape_keys:
        body_lod1.shape_key_clear()
    target_lod1 = 10200.0
    dec_ratio = max(0.35, min(0.85, target_lod1 / max(1.0, float(lod0_tris))))
    dec = body_lod1.modifiers.new("DecimateLOD1", "DECIMATE")
    dec.ratio = dec_ratio
    bpy.context.view_layer.objects.active = body_lod1
    bpy.ops.object.modifier_apply(modifier=dec.name)
    bpy.data.objects.remove(body, do_unlink=True)

    lod1_tris = count_tris([body_lod1])
    lod1_path = os.path.join(CHAR_DIR, f"{char_id}_lod1.glb")
    bpy.ops.export_scene.gltf(filepath=lod1_path, export_format="GLB", export_skins=True)
    print(f"ASSET_OK {char_id}: bones={len(arm_obj.data.bones)} blendshapes=6 lod0_tris={lod0_tris} lod1_tris={lod1_tris}")


def generate_trench():
    clear_scene()
    mat_mud = make_painterly_material("Trench_Mud", (0.24, 0.19, 0.14), (0.14, 0.11, 0.08), 0.88, 256, 101)
    mat_wood = make_painterly_material("Trench_Wood", (0.31, 0.23, 0.16), (0.18, 0.13, 0.09), 0.85, 256, 102)
    mat_sandbag = make_painterly_material("Trench_Sandbag", (0.48, 0.43, 0.34), (0.32, 0.28, 0.21), 0.90, 256, 103)
    mat_wire = make_painterly_material("Trench_Wire", (0.22, 0.18, 0.15), (0.12, 0.10, 0.09), 0.58, 128, 104)

    objs = []
    # Displaced mud ground + embankments
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=48, size=18.0, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "MudGround"
    ground.data.materials.append(mat_mud)
    for v in ground.data.vertices:
        # Carve central trench channel along Y axis (width ~2.6m, depth 0.0 -> embankments +1.6m)
        ax = abs(v.co.x)
        if ax < 1.3:
            v.co.z = -0.05 + math.sin(v.co.y * 1.4 + v.co.x * 2.1) * 0.03
        elif ax < 2.2:
            t = (ax - 1.3) / 0.9
            v.co.z = t * 1.55 + math.sin(v.co.y * 0.9) * 0.08
        else:
            v.co.z = 1.55 + math.sin(v.co.x * 0.7) * math.cos(v.co.y * 0.6) * 0.25
    objs.append(ground)

    # Timber trench walls + vertical posts
    for side in (-1.35, 1.35):
        for z_h in (0.22, 0.56, 0.90, 1.24):
            objs.append(add_prim("cube", f"WallPlank_{side}_{z_h}", (side, 0.0, z_h), (0.08, 14.0, 0.28), mat=mat_wood))
        for py in range(-6, 7, 2):
            objs.append(add_prim("cyl", f"Post_{side}_{py}", (side * 0.95, float(py), 0.78), (0.12, 0.12, 1.65), mat=mat_wood, segs=12))

    # Wooden duckboards along trench floor
    for dy in range(-22, 23):
        objs.append(add_prim("cube", f"Duckboard_{dy}", (0.0, dy * 0.28, 0.03), (1.15, 0.20, 0.045), mat=mat_wood))

    # Stacked sandbags along both parapets (~160 rounded bags for authentic silhouette & ~55k+ tris)
    rng = random.Random(1914)
    for side in (-1.75, 1.75):
        for layer in range(3):
            for bi in range(-12, 13):
                jitter_x = rng.uniform(-0.06, 0.06)
                jitter_r = rng.uniform(-0.12, 0.12)
                bag = add_prim(
                    "uvsphere",
                    f"Sandbag_{side}_{layer}_{bi}",
                    (side + jitter_x, bi * 0.52 + (layer % 2) * 0.24, 1.58 + layer * 0.18),
                    (0.36, 0.50, 0.20),
                    rot=(0.0, 0.0, jitter_r),
                    mat=mat_sandbag,
                    segs=14,
                )
                objs.append(bag)

    # Barbed wire X-stakes & coils on no-man's-land rim
    for wy in (-4.5, -1.5, 1.5, 4.5):
        for side in (-3.2, 3.2):
            objs.append(add_prim("cyl", f"StakeA_{side}_{wy}", (side, wy, 1.95), (0.07, 0.07, 1.25), rot=(0.45, 0.0, 0.2), mat=mat_wood, segs=10))
            objs.append(add_prim("cyl", f"StakeB_{side}_{wy}", (side, wy, 1.95), (0.07, 0.07, 1.25), rot=(-0.45, 0.0, 0.2), mat=mat_wood, segs=10))
            bpy.ops.mesh.primitive_torus_add(major_radius=0.38, minor_radius=0.015, major_segments=24, minor_segments=8, location=(side, wy, 2.05), rotation=(0.4, 0.2, 0.0))
            coil = bpy.context.active_object
            coil.data.materials.append(mat_wire)
            objs.append(coil)

    # Splintered dead tree on left parapet
    objs.append(add_prim("cyl", "DeadTreeTrunk", (-4.2, -2.5, 3.0), (0.48, 0.44, 3.4), rot=(0.05, 0.08, 0.0), mat=mat_wood, segs=16))
    objs.append(add_prim("cyl", "DeadBranch1", (-3.8, -2.3, 4.2), (0.14, 0.14, 1.4), rot=(0.3, -0.75, 0.2), mat=mat_wood, segs=12))
    objs.append(add_prim("cyl", "DeadBranch2", (-4.6, -2.7, 3.8), (0.12, 0.12, 1.2), rot=(-0.2, 0.8, 0.1), mat=mat_wood, segs=12))

    tris = count_tris(objs)
    out_path = os.path.join(ENV_DIR, "french_trench_lod0.glb")
    bpy.ops.export_scene.gltf(filepath=out_path, export_format="GLB")
    print(f"ASSET_OK french_trench: objects={len(objs)} lod0_tris={tris}")


def generate_rifle(weapon_id, barrel_len, has_box_mag, seed):
    clear_scene()
    mat_wood = make_painterly_material(f"{weapon_id}_Wood", (0.34, 0.21, 0.12), (0.20, 0.11, 0.06), 0.72, 256, seed)
    mat_steel = make_painterly_material(f"{weapon_id}_Steel", (0.20, 0.21, 0.22), (0.10, 0.11, 0.12), 0.42, 256, seed + 1)

    parts = []
    # Buttstock, wrist, forend
    parts.append(add_prim("cube", "Buttstock", (0.0, 0.36, -0.04), (0.042, 0.34, 0.11), rot=(0.08, 0.0, 0.0), mat=mat_wood))
    parts.append(add_prim("cube", "Forend", (0.0, -0.18, -0.015), (0.040, 0.62, 0.052), mat=mat_wood))
    # Receiver, barrel, muzzle, sights
    parts.append(add_prim("cyl", "Receiver", (0.0, 0.08, 0.02), (0.036, 0.036, 0.22), rot=(math.pi / 2, 0, 0), mat=mat_steel, segs=18))
    parts.append(add_prim("cyl", "Barrel", (0.0, -0.34, 0.022), (0.022, 0.022, barrel_len), rot=(math.pi / 2, 0, 0), mat=mat_steel, segs=18))
    parts.append(add_prim("cyl", "BoltHandle", (0.038, 0.10, 0.01), (0.012, 0.012, 0.07), rot=(0, math.pi / 2, 0), mat=mat_steel, segs=12))
    parts.append(add_prim("uvsphere", "BoltKnob", (0.075, 0.10, 0.01), (0.022, 0.022, 0.022), mat=mat_steel, segs=12))
    parts.append(add_prim("cube", "FrontSight", (0.0, -0.34 - barrel_len * 0.46, 0.042), (0.008, 0.02, 0.025), mat=mat_steel))
    parts.append(add_prim("cube", "TriggerGuard", (0.0, 0.11, -0.045), (0.016, 0.09, 0.04), mat=mat_steel))
    if has_box_mag:
        parts.append(add_prim("cube", "BoxMag10", (0.0, 0.02, -0.06), (0.030, 0.085, 0.075), mat=mat_steel))

    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    rifle = bpy.context.active_object
    rifle.name = f"{weapon_id}_Mesh"

    sub = rifle.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    bpy.ops.object.modifier_apply(modifier=sub.name)

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")

    tris = count_tris([rifle])
    out_path = os.path.join(WEAP_DIR, f"{weapon_id}_lod0.glb")
    bpy.ops.export_scene.gltf(filepath=out_path, export_format="GLB")
    print(f"ASSET_OK {weapon_id}: lod0_tris={tris}")


def main():
    argv = sys.argv
    target = argv[argv.index("--") + 1] if "--" in argv and argv.index("--") + 1 < len(argv) else "all"
    if target in ("lukas", "all"):
        generate_protagonist("lukas_bauer", 1.78, (0.36, 0.39, 0.33), (0.24, 0.25, 0.21), (0.80, 0.65, 0.56), "pickelhaube", 11)
    if target in ("emile", "all"):
        generate_protagonist("emile_laurent", 1.75, (0.35, 0.45, 0.55), (0.23, 0.30, 0.38), (0.79, 0.64, 0.54), "adrian", 22)
    if target in ("oliver", "all"):
        generate_protagonist("oliver_hargreaves", 1.83, (0.48, 0.43, 0.31), (0.33, 0.28, 0.20), (0.81, 0.66, 0.56), "officer_cap", 33)
    if target in ("trench", "all"):
        generate_trench()
    if target in ("gewehr98", "all"):
        generate_rifle("gewehr_98", 0.74, False, 44)
    if target in ("leeenfield", "all"):
        generate_rifle("lee_enfield", 0.64, True, 55)


if __name__ == "__main__":
    main()
