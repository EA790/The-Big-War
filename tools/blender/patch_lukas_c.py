#!/usr/bin/env python3
"""THE BIG WAR — Pass 6 (Patch C): Clean Lukas Bauer Model & Explicit Blender 5.3.1 APIs.

Strictly obeys all Patch C rules:
- MakeHuman MPFB2 CC0 hm08 base mesh ONLY for body, head, face, and hands.
- ZERO chinstrap/tube under chin (flat strap stored UP over helmet front brim only).
- ZERO red torus around collar (flush 2mm painted red piping on collar texture).
- ZERO cube/slab/curve meshes for hair, bangs, sideburns, or eyebrows (painted into 2048px skin UV).
- Freestyle collection-filtered to outer silhouette meshes ONLY (NEVER face/head skin -> zero nose crack).
- Kuwahara DISABLED (zero plastic/wax blur); subtle 2% grain + soft vignette only.
- Matte Principled BSDF (Skin Roughness 0.80 / Spec 0.25 / SSS 0; Tunic 0.88 / 0.20; Boots/Leather 0.72 / 0.25).
- Calm eyes (upper eyelid lowered ~15-20% over iris, crisp planar-UV pupil + catchlight, no bulge).
- Closed tunic shoulder/neck seam + Solidify + Bevel + WeightedNormal + Subsurf + DataTransfer weights.
- Proper matte dark-leather Pickelhaube (dome + front/rear visors + aged brass spike & front plate + flat brim strap).
- Full head-to-boot 16:9 turnaround framing (1280x720) + 1024x1024 face closeup + trench shot.

Usage:
  blender --background --python tools/blender/patch_lukas_c.py -- --all
"""

import gzip
import json
import math
import os
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MPFB_DATA = os.path.expanduser("~/.local/opt/mpfb2/src/mpfb/data")
OUT_GLB = os.path.join(REPO_ROOT, "assets", "characters", "lukas_patchC.glb")
OUT_RENDERS = os.path.join(REPO_ROOT, "docs", "renders_pass6")
TRENCH_GLB = os.path.join(REPO_ROOT, "assets", "environments", "french_trench_lod0.glb")
GEWEHR_GLB = os.path.join(REPO_ROOT, "assets", "weapons", "gewehr_98_lod0.glb")
os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
os.makedirs(OUT_RENDERS, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_smooth(obj):
    if obj.type != "MESH":
        return
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()


def set_bsdf_specular(bsdf, val):
    for key in ("Specular IOR Level", "Specular"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = val
            return


def set_bsdf_subsurface(bsdf, val):
    for key in ("Subsurface Weight", "Subsurface"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = val
            return


def load_hm08_base():
    obj_path = os.path.join(MPFB_DATA, "3dobjs", "base.obj")
    verts, uvs, faces, face_uvs = [], [], [], []
    with open(obj_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("v "):
                p = line.split()
                verts.append(Vector((float(p[1]) * 0.1, -float(p[3]) * 0.1, float(p[2]) * 0.1)))
            elif line.startswith("vt "):
                p = line.split()
                uvs.append((float(p[1]), float(p[2])))
            elif line.startswith("f "):
                p = line.split()[1:]
                fv, fuv = [], []
                for tok in p:
                    sp = tok.split("/")
                    fv.append(int(sp[0]) - 1)
                    fuv.append(int(sp[1]) - 1 if len(sp) > 1 and sp[1] else 0)
                faces.append(fv)
                face_uvs.append(fuv)

    for rel_t, weight in (
        ("targets/macrodetails/caucasian-male-young.target.gz", 0.95),
        ("targets/macrodetails/universal-male-young-averagemuscle-averageweight.target.gz", 0.78),
    ):
        tpath = os.path.join(MPFB_DATA, rel_t)
        if not os.path.exists(tpath):
            continue
        with gzip.open(tpath, "rt", encoding="utf-8") as tf:
            for line in tf:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                p = s.split()
                if len(p) != 4:
                    continue
                vid = int(p[0])
                if 0 <= vid < len(verts):
                    verts[vid] += Vector((float(p[1]) * 0.1 * weight, -float(p[3]) * 0.1 * weight, float(p[2]) * 0.1 * weight))

    vg_data = json.load(open(os.path.join(MPFB_DATA, "mesh_metadata", "basemesh_vertex_groups.json")))
    b0, b1 = vg_data["body"][0]
    zs = [verts[i].z for i in range(b0, b1 + 1)]
    min_z, max_z = min(zs), max(zs)
    sc = 1.78 / max(0.1, (max_z - min_z))
    for i in range(len(verts)):
        v = verts[i]
        verts[i] = Vector((v.x * sc, v.y * sc, (v.z - min_z) * sc))
    return verts, uvs, faces, face_uvs, vg_data


def build_submesh_from_ranges(name, verts, uvs, faces, face_uvs, ranges, collection=None):
    allowed = set()
    for a, b in ranges:
        allowed.update(range(a, b + 1))
    old_to_new, sub_v, sub_f, sub_fuv = {}, [], [], []
    for f, fuv in zip(faces, face_uvs):
        if all(v in allowed for v in f):
            nf = []
            for v in f:
                if v not in old_to_new:
                    old_to_new[v] = len(sub_v)
                    sub_v.append(verts[v])
                nf.append(old_to_new[v])
            sub_f.append(nf)
            sub_fuv.append(fuv)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(sub_v, [], sub_f)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly, fuv in zip(mesh.polygons, sub_fuv):
        for li, uidx in zip(poly.loop_indices, fuv):
            if 0 <= uidx < len(uvs):
                uv_layer.data[li].uv = uvs[uidx]
    obj = bpy.data.objects.new(name, mesh)
    (collection or bpy.context.collection).objects.link(obj)
    set_smooth(obj)
    return obj, old_to_new


def relax_upper_eyelids_for_calm_gaze(body_obj, eye_l, eye_r):
    """Lower upper eyelid vertices ~1.8mm so eyelids naturally cover 15-20% of the iris
    (calm, grounded soldier expression — NOT wide-open shocked) and recess eyeballs 1mm."""
    eye_centers = []
    for eye_obj in (eye_l, eye_r):
        evs = [v.co for v in eye_obj.data.vertices]
        cx = sum(c.x for c in evs) / len(evs)
        cy = sum(c.y for c in evs) / len(evs)
        cz = sum(c.z for c in evs) / len(evs)
        eye_centers.append((cx, cy, cz))
        # Subtle 1.0mm recess into socket so eyeballs never bulge
        for v in eye_obj.data.vertices:
            v.co.y += 0.0010
        eye_obj.data.update()

    for v in body_obj.data.vertices:
        for (cx, cy, cz) in eye_centers:
            dx = v.co.x - cx
            dz = v.co.z - cz
            dy = v.co.y - cy
            # Target upper eyelid rim directly above each eyeball center
            if abs(dx) < 0.022 and 0.002 < dz < 0.015 and -0.025 < dy < 0.006:
                wx = max(0.0, 1.0 - (abs(dx) / 0.022) ** 2)
                wz = max(0.0, 1.0 - abs(dz - 0.0075) / 0.0075)
                v.co.z -= 0.0022 * wx * wz
    body_obj.data.update()


def build_matte_painted_material(name, diff_img, roughness=0.84, specular=0.22, metallic=0.0, ao_strength=0.40, dirt_rgb=(0.14, 0.11, 0.08), noise_scale=110.0, bump_strength=0.05):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    set_bsdf_specular(bsdf, specular)
    set_bsdf_subsurface(bsdf, 0.0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nodes.new("ShaderNodeTexImage")
    tex.image = diff_img

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.16
    links.new(tex.outputs["Color"], ao.inputs["Color"])

    mix_ao = nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = ao_strength
    links.new(tex.outputs["Color"], mix_ao.inputs["A"])
    links.new(ao.outputs["AO"], mix_ao.inputs["B"])

    geom = nodes.new("ShaderNodeNewGeometry")
    ramp = nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.44
    cr.elements[0].color = (0.35, 0.35, 0.35, 1.0)
    cr.elements[1].position = 0.56
    cr.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(geom.outputs["Pointiness"], ramp.inputs["Fac"])

    mix_dirt = nodes.new("ShaderNodeMix")
    mix_dirt.data_type = "RGBA"
    mix_dirt.blend_type = "MIX"
    mix_dirt.inputs["B"].default_value = (*dirt_rgb, 1.0)
    links.new(ramp.outputs["Color"], mix_dirt.inputs["Factor"])
    links.new(mix_ao.outputs["Result"], mix_dirt.inputs["A"])
    links.new(mix_dirt.outputs["Result"], bsdf.inputs["Base Color"])

    if bump_strength > 0.0:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.65
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.0025
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def paint_lukas_skin_and_hair_uv(tex_size=2048):
    """Paint 2048x2048 hand-painted matte skin + eyebrows + painted hairline/bangs/
    sideburns/nape + forehead helmet AO shadow directly onto hm08 UVs (NO slab hair)."""
    def load_mask(fname):
        img = bpy.data.images.load(os.path.join(MPFB_DATA, "textures", fname))
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))[:, :, 0]
        bpy.data.images.remove(img)
        if w != tex_size or h != tex_size:
            ys = np.linspace(0, h - 1, tex_size).astype(int)
            xs = np.linspace(0, w - 1, tex_size).astype(int)
            px = px[np.ix_(ys, xs)]
        return px

    mask_face = load_mask("mpfb_face.jpg")
    mask_eyelids = load_mask("mpfb_eyelids.jpg")
    mask_lips = load_mask("mpfb_lips.jpg")
    mask_ears = load_mask("mpfb_ears.jpg")

    yy, xx = np.mgrid[0:tex_size, 0:tex_size].astype(np.float32)
    xn, yn = xx / float(tex_size), yy / float(tex_size)

    rng = np.random.default_rng(1914)
    pores = rng.normal(0.0, 0.008, (tex_size, tex_size)).astype(np.float32)
    brush = (np.sin(xn * 70.0 + np.sin(yn * 36.0) * 1.4) * 0.5 + np.cos(yn * 95.0) * 0.5) * 0.018

    # Base #C9A88A (0.788, 0.659, 0.541)
    r = np.full((tex_size, tex_size), 0.788, dtype=np.float32) + brush + pores
    g = np.full((tex_size, tex_size), 0.659, dtype=np.float32) + brush * 0.85 + pores
    b = np.full((tex_size, tex_size), 0.541, dtype=np.float32) + brush * 0.72 + pores

    # Darker warm AO on neck/under-jaw
    neck_ao = np.clip((1.0 - mask_face) * 0.14, 0.0, 0.14)
    r *= (1.0 - neck_ao)
    g *= (1.0 - neck_ao * 1.12)
    b *= (1.0 - neck_ao * 1.18)

    # Warmer ears
    ew = np.clip(mask_ears * 0.20, 0.0, 0.20)
    r = r * (1.0 - ew) + 0.79 * ew
    g = g * (1.0 - ew) + 0.52 * ew
    b = b * (1.0 - ew) + 0.43 * ew

    # Natural muted male lips
    lw = np.clip(mask_lips * 0.78, 0.0, 0.82)
    r = r * (1.0 - lw) + 0.67 * lw
    g = g * (1.0 - lw) + 0.43 * lw
    b = b * (1.0 - lw) + 0.39 * lw

    # Crisp dark upper/lower lash rim
    lash_w = np.clip(mask_eyelids * 0.62, 0.0, 0.68)
    r = r * (1.0 - lash_w) + 0.16 * lash_w
    g = g * (1.0 - lash_w) + 0.12 * lash_w
    b = b * (1.0 - lash_w) + 0.10 * lash_w

    # Painted dark-brown (#4A3320 -> 0.290, 0.200, 0.125) scalp/nape/sideburn hairline
    # Outside front face mask on upper/rear head (in hm08 UV, scalp occupies x < 1580 in head zone)
    ey, ex = np.where(mask_eyelids > 0.35)
    if len(ex) > 0:
        ymid = 0.5 * (ey.min() + ey.max())
        eye_x = float(ex.mean())

        # Soft painted AO shadow band across forehead under Pickelhaube rim
        rim_ao = np.exp(-0.5 * (((xx - (eye_x - 88.0)) / 36.0) ** 2)) * np.exp(-0.5 * (((yy - ymid) / 210.0) ** 2)) * 0.26
        r *= (1.0 - rim_ao)
        g *= (1.0 - rim_ao * 1.05)
        b *= (1.0 - rim_ao * 1.05)

        # Painted wispy bangs & hairline under Pickelhaube rim (#4A3320 soft strokes)
        hair_strand_tex = 0.65 + 0.35 * np.sin(yy * 0.55 + np.sin(xx * 0.08) * 3.0)
        bang_edge = (eye_x - 95.0) + np.sin(yy * 0.14) * 10.0 + np.sin(yy * 0.31) * 5.0
        scalp_mask = np.clip((bang_edge - xx) / 14.0, 0.0, 1.0) * (mask_face > 0.05).astype(np.float32)
        # Also paint rear scalp & nape area (x < 1620, y in head band) cleanly
        rear_hair = np.clip((1565.0 - xx) / 28.0, 0.0, 1.0) * np.exp(-0.5 * (((yy - ymid) / 360.0) ** 2))
        hw = np.clip((scalp_mask + rear_hair) * hair_strand_tex * 0.88, 0.0, 0.92)
        r = r * (1.0 - hw) + 0.290 * hw
        g = g * (1.0 - hw) + 0.200 * hw
        b = b * (1.0 - hw) + 0.125 * hw

        # Soft sideburns painted in front of ears (zero 3D slabs!)
        for side_sign in (-1.0, 1.0):
            sb_y = ymid + side_sign * 215.0
            sb_x = eye_x - 10.0
            sb_w = np.exp(-0.5 * (((xx - sb_x) / 36.0) ** 2 + ((yy - sb_y) / 18.0) ** 2)) * hair_strand_tex * 0.72
            r = r * (1.0 - sb_w) + 0.290 * sb_w
            g = g * (1.0 - sb_w) + 0.200 * sb_w
            b = b * (1.0 - sb_w) + 0.125 * sb_w

        # Eye sockets, under-eye creases, and natural soft individual eyebrow strokes
        for side_idx, side_mask in enumerate((ey < ymid, ey >= ymid)):
            cy = float(ey[side_mask].mean())
            sign_y = -1.0 if side_idx == 0 else 1.0

            sock_w = np.exp(-0.5 * (((xx - (eye_x + 12.0)) / 24.0) ** 2 + ((yy - cy) / 40.0) ** 2)) * 0.16
            r *= (1.0 - sock_w * 0.50)
            g *= (1.0 - sock_w * 0.68)
            b *= (1.0 - sock_w * 0.62)

            # Soft directional eyebrow hair strokes (#4A3320, feathered alpha, never a solid bar)
            brow_x0 = eye_x - 35.0
            for si in range(34):
                t = si / 33.0
                py = cy + sign_y * (-26.0 + t * 58.0)
                arch = -5.0 * math.sin(t * math.pi)
                px = brow_x0 + arch + (t * 3.5)
                angle = sign_y * (0.38 + t * 0.42)
                slen = 9.5 * (1.0 - 0.35 * t)
                alpha_s = (0.58 - 0.22 * t)
                for step in np.linspace(-slen * 0.5, slen * 0.5, 10):
                    sx = int(round(px + math.cos(angle) * step))
                    sy = int(round(py + math.sin(angle) * step))
                    for dy_i in (-1, 0, 1):
                        for dx_i in (-1, 0, 1):
                            xi = max(0, min(tex_size - 1, sx + dx_i))
                            yi = max(0, min(tex_size - 1, sy + dy_i))
                            w_st = alpha_s * (0.85 if (dx_i == 0 and dy_i == 0) else 0.35)
                            r[yi, xi] = r[yi, xi] * (1.0 - w_st) + 0.290 * w_st
                            g[yi, xi] = g[yi, xi] * (1.0 - w_st) + 0.200 * w_st
                            b[yi, xi] = b[yi, xi] * (1.0 - w_st) + 0.125 * w_st

        # Subtle rosy cheeks & delicate freckles across nose bridge
        nose_x = eye_x + 54.0
        cheek_w = np.clip(np.exp(-0.5 * (((xx - nose_x) / 40.0) ** 2 + ((yy - ymid) / 96.0) ** 2)) * 0.18, 0.0, 0.18)
        r = r * (1.0 - cheek_w) + 0.84 * cheek_w
        g = g * (1.0 - cheek_w) + 0.55 * cheek_w
        b = b * (1.0 - cheek_w) + 0.45 * cheek_w

        for _ in range(65):
            fx = nose_x + rng.normal(0.0, 21.0)
            fy = ymid + rng.normal(0.0, 58.0)
            rad = rng.uniform(1.4, 2.7)
            x0, x1 = max(0, int(fx - 5)), min(tex_size, int(fx + 6))
            y0, y1 = max(0, int(fy - 5)), min(tex_size, int(fy + 6))
            sy_g, sx_g = np.mgrid[y0:y1, x0:x1]
            d2 = ((sx_g - fx) ** 2 + (sy_g - fy) ** 2) / (rad * rad)
            fw = np.exp(-d2 * 1.5) * 0.26
            r[y0:y1, x0:x1] *= (1.0 - fw * 0.40)
            g[y0:y1, x0:x1] *= (1.0 - fw * 0.55)
            b[y0:y1, x0:x1] *= (1.0 - fw * 0.65)

    rgba = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    rgba[:, :, 0] = np.clip(r, 0.0, 1.0)
    rgba[:, :, 1] = np.clip(g, 0.0, 1.0)
    rgba[:, :, 2] = np.clip(b, 0.0, 1.0)

    img = bpy.data.images.new("Lukas_Skin_PatchC", width=tex_size, height=tex_size, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return build_matte_painted_material("Lukas_Skin_Mat", img, roughness=0.80, specular=0.25, metallic=0.0, ao_strength=0.36, dirt_rgb=(0.36, 0.25, 0.19), noise_scale=220.0, bump_strength=0.03)


def project_planar_front_eye_uv(eye_obj):
    mesh = eye_obj.data
    xs = [v.co.x for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    cx = 0.5 * (min(xs) + max(xs))
    cz = 0.5 * (min(zs) + max(zs))
    rad = max(0.008, 0.5 * max(max(xs) - min(xs), max(zs) - min(zs)))
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_data = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            u = 0.5 + (co.x - cx) / (rad * 2.0)
            v = 0.5 + (co.z - cz) / (rad * 2.0)
            uv_data[li].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))


def paint_calm_eye_material(size=512):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    dx = (xx / float(size)) - 0.5
    dy = (yy / float(size)) - 0.5
    dist = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)

    edge_pink = np.clip((dist - 0.28) * 3.0, 0.0, 0.30)
    r = np.full((size, size), 0.91, dtype=np.float32) - edge_pink * 0.05
    g = np.full((size, size), 0.89, dtype=np.float32) - edge_pink * 0.22
    b = np.full((size, size), 0.86, dtype=np.float32) - edge_pink * 0.20

    iris_mask = (dist <= 0.275).astype(np.float32)
    rings = 0.5 + 0.5 * np.sin((dist - 0.10) * 8.0 * 2.0 * math.pi / 0.17)
    fibers = 0.5 + 0.5 * np.sin(ang * 42.0 + np.sin(dist * 30.0) * 2.0)
    iris_t = np.clip(0.55 * fibers + 0.25 * rings + 0.20 * (1.0 - (dist - 0.10) / 0.17), 0.0, 1.0)
    r = r * (1.0 - iris_mask) + (0.227 * (1.0 - iris_t) + 0.561 * iris_t) * iris_mask
    g = g * (1.0 - iris_mask) + (0.337 * (1.0 - iris_t) + 0.659 * iris_t) * iris_mask
    b = b * (1.0 - iris_mask) + (0.420 * (1.0 - iris_t) + 0.722 * iris_t) * iris_mask

    limb = np.clip(1.0 - np.abs(dist - 0.262) / 0.018, 0.0, 1.0)
    r = r * (1.0 - limb * 0.85) + 0.08 * (limb * 0.85)
    g = g * (1.0 - limb * 0.85) + 0.12 * (limb * 0.85)
    b = b * (1.0 - limb * 0.85) + 0.16 * (limb * 0.85)

    pupil = np.clip((0.112 - dist) / 0.010, 0.0, 1.0)
    r = r * (1.0 - pupil) + 0.039 * pupil
    g = g * (1.0 - pupil) + 0.039 * pupil
    b = b * (1.0 - pupil) + 0.039 * pupil

    cl1 = np.clip((0.036 - np.sqrt((dx + 0.060) ** 2 + (dy - 0.060) ** 2)) / 0.010, 0.0, 1.0)
    r = r * (1.0 - cl1) + 1.0 * cl1
    g = g * (1.0 - cl1) + 1.0 * cl1
    b = b * (1.0 - cl1) + 0.98 * cl1

    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[:, :, 0] = np.clip(r, 0.0, 1.0)
    rgba[:, :, 1] = np.clip(g, 0.0, 1.0)
    rgba[:, :, 2] = np.clip(b, 0.0, 1.0)

    img = bpy.data.images.new("Lukas_Eye_PatchC", width=size, height=size, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()

    mat = bpy.data.materials.new("Lukas_Eye_Mat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.14
    set_bsdf_specular(bsdf, 0.45)
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_matte_cloth_or_leather(name, base_rgb, wear_rgb, roughness, specular, metallic=0.0, seed=1914, top_red_piping=False):
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    stroke = np.sin(xx * 64.0 + np.sin(yy * 30.0) * 1.4) * 0.5 + 0.5
    rng = np.random.default_rng(seed)
    grain = rng.uniform(-0.028, 0.028, (size, size)).astype(np.float32)
    wear = np.clip((0.30 - yy) * 1.6 + (stroke - 0.5) * 0.30, 0.0, 0.48)

    rgba = np.ones((size, size, 4), dtype=np.float32)
    for c in range(3):
        col = base_rgb[c] * (1.0 - wear) + wear_rgb[c] * wear + (stroke - 0.5) * 0.045 + grain
        rgba[:, :, c] = np.clip(col, 0.0, 1.0)

    if top_red_piping:
        # Flush 2mm painted red piping band at top edge of collar UV (NO 3D torus!)
        band = int(size * 0.06)
        rgba[size - band:, :, 0] = 0.58
        rgba[size - band:, :, 1] = 0.12
        rgba[size - band:, :, 2] = 0.12

    img = bpy.data.images.new(f"{name}_diff", width=size, height=size, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return build_matte_painted_material(name, img, roughness=roughness, specular=specular, metallic=metallic, ao_strength=0.45, dirt_rgb=wear_rgb, noise_scale=90.0, bump_strength=0.08)


def extract_clean_garment(body_obj, name, face_filter, offset_m, thickness_m, mat, collection, flare_bottom_z=None, smooth_iters=4, add_subsurf=False):
    """Derive clean, manifold garment from hm08 anatomy with remove_doubles,
    consistent normals, Solidify, Bevel, Weighted Normal, and optional Subsurf."""
    dup = body_obj.copy()
    dup.data = body_obj.data.copy()
    dup.name = name
    collection.objects.link(dup)

    bm = bmesh.new()
    bm.from_mesh(dup.data)
    bm.faces.ensure_lookup_table()
    to_del = [f for f in bm.faces if not face_filter(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=to_del, context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    for v in bm.verts:
        extra = 0.0
        if flare_bottom_z is not None and v.co.z < flare_bottom_z:
            extra = (flare_bottom_z - v.co.z) * 0.15
        v.co += v.normal * (offset_m + extra)
    bm.to_mesh(dup.data)
    bm.free()

    bpy.context.view_layer.objects.active = dup
    sm = dup.modifiers.new("Smooth", "SMOOTH")
    sm.factor = 0.5
    sm.iterations = smooth_iters
    bpy.ops.object.modifier_apply(modifier=sm.name)

    if add_subsurf:
        sub = dup.modifiers.new("Subsurf", "SUBSURF")
        sub.levels = 1
        sub.render_levels = 1
        bpy.ops.object.modifier_apply(modifier=sub.name)

    sol = dup.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = thickness_m
    sol.offset = -1.0
    bpy.ops.object.modifier_apply(modifier=sol.name)

    bev = dup.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.002
    bev.segments = 2
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(38.0)
    bpy.ops.object.modifier_apply(modifier=bev.name)

    wn = dup.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=wn.name)

    dup.data.materials.clear()
    dup.data.materials.append(mat)
    set_smooth(dup)
    return dup


def build_pickelhaube_and_gear(body_obj, tunic_obj, mat_helm_leather, mat_collar_piped, mat_brass, mat_leather, mat_canvas, outer_col):
    """Build clean 1914 Pickelhaube (48x24 Subsurf-2 dome + front/rear visors + aged
    brass spike & front plate + flat strap stored UP over front brim — NEVER under chin),
    closed standing collar with flush painted 2mm red piping (NO torus!), brass buttons,
    belt, pouches, bread bag, and canteen."""
    gear = []
    head_vs = [v.co for v in body_obj.data.vertices if v.co.z > 1.56]
    head_top = max(c.z for c in head_vs)
    head_cx = sum(c.x for c in head_vs) / len(head_vs)
    head_cy = sum(c.y for c in head_vs) / len(head_vs)

    # 1. Pickelhaube dome (48x24, cut lower 1/3 cleanly, Subsurf 2, matte dark leather)
    # Seated back & slightly down for natural fit above brows
    helm_y = head_cy + 0.014
    helm_z = head_top - 0.070
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.112, location=(head_cx, helm_y, helm_z))
    helm = bpy.context.active_object
    helm.name = "Lukas_Pickelhaube_Dome"
    for c in list(helm.users_collection):
        c.objects.unlink(helm)
    outer_col.objects.link(helm)

    bm = bmesh.new()
    bm.from_mesh(helm.data)
    to_del = [f for f in bm.faces if f.calc_center_median().z < -0.012]
    bmesh.ops.delete(bm, geom=to_del, context="FACES")
    for v in bm.verts:
        v.co.y *= 1.15
        v.co.z *= 0.96
        # Front visor & rear neck guard peak sculpted cleanly out of rim
        if v.co.z < 0.010 and v.co.y < -0.055:
            v.co.y -= 0.028
            v.co.z -= 0.010
        elif v.co.z < 0.010 and v.co.y > 0.055:
            v.co.y += 0.020
            v.co.z -= 0.008
    bm.to_mesh(helm.data)
    bm.free()

    sol = helm.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.005
    bpy.ops.object.modifier_apply(modifier=sol.name)
    sub = helm.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    bpy.ops.object.modifier_apply(modifier=sub.name)
    helm.data.materials.append(mat_helm_leather)
    set_smooth(helm)
    gear.append(helm)

    # Flat chinstrap stored UP over front brim (ribbon extrude=0.008, bevel_depth=0.0 — NEVER under chin!)
    strap_c = bpy.data.curves.new("Helmet_StoredStrap_Curve", type="CURVE")
    strap_c.dimensions = "3D"
    strap_c.extrude = 0.005
    strap_c.bevel_depth = 0.0
    sp = strap_c.splines.new("NURBS")
    spts = [
        (head_cx - 0.114, helm_y - 0.010, helm_z + 0.006),
        (head_cx - 0.088, helm_y - 0.105, helm_z + 0.016),
        (head_cx,         helm_y - 0.136, helm_z + 0.022),
        (head_cx + 0.088, helm_y - 0.105, helm_z + 0.016),
        (head_cx + 0.114, helm_y - 0.010, helm_z + 0.006),
    ]
    sp.points.add(len(spts) - 1)
    for i, p in enumerate(spts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    sp.use_endpoint_u = True
    strap = bpy.data.objects.new("Helmet_StoredBrimStrap", strap_c)
    outer_col.objects.link(strap)
    bpy.context.view_layer.objects.active = strap
    bpy.ops.object.select_all(action="DESELECT")
    strap.select_set(True)
    bpy.ops.object.convert(target="MESH")
    strap = bpy.context.active_object
    strap.data.materials.append(mat_leather)
    set_smooth(strap)
    gear.append(strap)

    # Aged brass spike base + spike + front emblem plate (beveled circle)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.026, depth=0.009, location=(head_cx, helm_y, head_top + 0.038))
    sbase = bpy.context.active_object
    sbase.name = "Pickelhaube_SpikeBase"
    for c in list(sbase.users_collection):
        c.objects.unlink(sbase)
    outer_col.objects.link(sbase)
    sbase.data.materials.append(mat_brass)
    set_smooth(sbase)
    gear.append(sbase)

    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.018, radius2=0.003, depth=0.078, location=(head_cx, helm_y, head_top + 0.078))
    spike = bpy.context.active_object
    spike.name = "Pickelhaube_Spike"
    for c in list(spike.users_collection):
        c.objects.unlink(spike)
    outer_col.objects.link(spike)
    spike.data.materials.append(mat_brass)
    set_smooth(spike)
    gear.append(spike)

    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.026, depth=0.004, location=(head_cx, helm_y - 0.122, helm_z + 0.048), rotation=(math.radians(74.0), 0, 0))
    plate = bpy.context.active_object
    plate.name = "Pickelhaube_FrontPlate"
    for c in list(plate.users_collection):
        c.objects.unlink(plate)
    outer_col.objects.link(plate)
    plate.data.materials.append(mat_brass)
    set_smooth(plate)
    gear.append(plate)

    # 2. Closed standing military collar with FLUSH painted 2mm red piping on texture (ZERO torus!)
    neck_vs = [v.co for v in body_obj.data.vertices if 1.46 < v.co.z < 1.54 and abs(v.co.x) < 0.12]
    neck_cy = sum(c.y for c in neck_vs) / max(1, len(neck_vs))
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.076, depth=0.068, location=(0.0, neck_cy, 1.505))
    collar = bpy.context.active_object
    collar.name = "Tunic_StandingCollar"
    for c in list(collar.users_collection):
        c.objects.unlink(collar)
    outer_col.objects.link(collar)
    # Assign clean cylindrical UV so top 6% red piping band wraps flush around upper rim
    bm = bmesh.new()
    bm.from_mesh(collar.data)
    uv_lay = bm.loops.layers.uv.verify()
    zs = [v.co.z for v in bm.verts]
    z0, z1 = min(zs), max(zs)
    for f in bm.faces:
        for l in f.loops:
            ang = (math.atan2(l.vert.co.y, l.vert.co.x) + math.pi) / (2.0 * math.pi)
            vz = (l.vert.co.z - z0) / max(1e-5, z1 - z0)
            l[uv_lay].uv = (ang, vz)
    bm.to_mesh(collar.data)
    bm.free()
    collar.data.materials.append(mat_collar_piped)
    set_smooth(collar)
    gear.append(collar)

    # 6 aged brass buttons along real chest contour
    front_chest = [v.co for v in tunic_obj.data.vertices if abs(v.co.x) < 0.015 and 1.03 < v.co.z < 1.47 and v.co.y < 0.0]
    for bz in np.linspace(1.06, 1.45, 6):
        nearest = min(front_chest, key=lambda p: abs(p.z - bz))
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.0085, depth=0.005, location=(0.0, nearest.y - 0.005, bz), rotation=(math.pi / 2, 0, 0))
        btn = bpy.context.active_object
        btn.name = f"Tunic_Button_{bz:.2f}"
        for c in list(btn.users_collection):
            c.objects.unlink(btn)
        outer_col.objects.link(btn)
        btn.data.materials.append(mat_brass)
        set_smooth(btn)
        gear.append(btn)

    # 3. Leather waist belt + aged brass buckle + beveled ammo pouches + bread bag + canteen
    belt = extract_clean_garment(body_obj, "Lukas_Belt", lambda c: 0.995 < c.z < 1.050 and abs(c.x) < 0.22, 0.016, 0.006, mat_leather, outer_col, smooth_iters=5)
    gear.append(belt)

    waist_front = min([v.co for v in tunic_obj.data.vertices if abs(v.co.x) < 0.02 and 1.00 < v.co.z < 1.05 and v.co.y < 0.0], key=lambda p: p.y)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, waist_front.y - 0.014, 1.022))
    buckle = bpy.context.active_object
    buckle.scale = (0.056, 0.014, 0.048)
    bpy.ops.object.transform_apply(scale=True)
    for c in list(buckle.users_collection):
        c.objects.unlink(buckle)
    outer_col.objects.link(buckle)
    buckle.data.materials.append(mat_brass)
    gear.append(buckle)

    for sx in (-0.092, 0.092):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, waist_front.y - 0.012, 1.015))
        pouch = bpy.context.active_object
        pouch.scale = (0.076, 0.036, 0.070)
        bpy.ops.object.transform_apply(scale=True)
        for c in list(pouch.users_collection):
            c.objects.unlink(pouch)
        outer_col.objects.link(pouch)
        pouch.data.materials.append(mat_leather)
        gear.append(pouch)

    waist_back = max([v.co for v in tunic_obj.data.vertices if abs(v.co.x) < 0.05 and 0.94 < v.co.z < 1.04 and v.co.y > 0.0], key=lambda p: p.y)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.088, waist_back.y + 0.032, 0.955))
    bbag = bpy.context.active_object
    bbag.scale = (0.145, 0.062, 0.14)
    bpy.ops.object.transform_apply(scale=True)
    for c in list(bbag.users_collection):
        c.objects.unlink(bbag)
    outer_col.objects.link(bbag)
    bbag.data.materials.append(mat_canvas)
    gear.append(bbag)

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.042, depth=0.14, location=(0.108, waist_back.y + 0.028, 0.948))
    canteen = bpy.context.active_object
    canteen.scale = (1.0, 0.65, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    for c in list(canteen.users_collection):
        c.objects.unlink(canteen)
    outer_col.objects.link(canteen)
    canteen.data.materials.append(mat_leather)
    set_smooth(canteen)
    gear.append(canteen)

    return gear


def build_official_game_engine_rig(verts, vg_data):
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

    for bname, binfo in rig_json.items():
        b = eb.new(bname)
        h = resolve_pos(binfo["head"])
        t = resolve_pos(binfo["tail"])
        if (t - h).length < 0.005:
            t = h + Vector((0, 0, 0.04))
        b.head = h
        b.tail = t
        b.roll = float(binfo.get("roll", 0.0))

    for bname, binfo in rig_json.items():
        pname = binfo.get("parent", "")
        if pname and pname in eb:
            eb[bname].parent = eb[pname]

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def apply_official_weights(body_obj, body_map, arm_obj):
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
    for vg in src_body.vertex_groups:
        if vg.name not in target_obj.vertex_groups:
            target_obj.vertex_groups.new(name=vg.name)
    dt = target_obj.modifiers.new("TransferWeights", "DATA_TRANSFER")
    dt.object = src_body
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.mix_mode = "REPLACE"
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


def apply_subtle_grain_and_vignette(png_path):
    """Subtle 2% grain + soft vignette (NO Kuwahara wax blur)."""
    img = bpy.data.images.load(png_path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx / float(w) - 0.5) * 2.0
    dy = (yy / float(h) - 0.5) * 2.0
    vig = 1.0 - np.clip((dx * dx + dy * dy - 0.50) * 0.24, 0.0, 0.26)
    rng = np.random.default_rng(1914)
    grain = rng.normal(0.0, 0.011, (h, w, 1)).astype(np.float32)
    px[:, :, :3] = np.clip(px[:, :, :3] * vig[:, :, None] + grain, 0.0, 1.0)
    img.pixels.foreach_set(px.ravel())
    img.save()
    bpy.data.images.remove(img)


def render_patch_c_views(outer_col):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"

    # Freestyle filtered strictly to outer_col (NEVER face/head skin -> ZERO nose crack!)
    scene.render.use_freestyle = True
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    while len(fs.linesets) > 0:
        fs.linesets.remove(fs.linesets[0])
    ls = fs.linesets.new("Outline_Only")
    ls.select_by_visibility = True
    ls.select_by_edge_types = True
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = False
    ls.select_edge_mark = False
    ls.select_material_boundary = True
    ls.select_by_collection = True
    ls.collection = outer_col
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("Outline_Only_Style")
    ls.linestyle.color = (0.04, 0.035, 0.03)
    ls.linestyle.thickness = 1.8

    # World background: (0.10, 0.10, 0.095), strength 0.30
    world = bpy.data.worlds.new("PatchC_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.10, 0.10, 0.095, 1.0)
    bg.inputs[1].default_value = 0.30

    # Cinematic 3-point area lights (Key 400W 5600K, Fill 120W 7500K, Rim 300W 6500K)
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

    area("Key_5600K", (-2.2, -2.4, 2.4), (0, 0, 1.20), 400.0, 2.0, (1.0, 0.94, 0.86))
    area("Fill_7500K", (2.5, -1.8, 1.8), (0, 0, 1.20), 120.0, 2.2, (0.78, 0.87, 1.0))
    area("Rim_6500K", (0.8, 2.4, 2.3), (0, 0, 1.35), 300.0, 2.0, (0.86, 0.92, 1.0))

    # Studio floor (not in outer_col)
    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    fmat = make_matte_cloth_or_leather("StudioFloorMat", (0.16, 0.155, 0.145), (0.10, 0.095, 0.09), 0.92, 0.15, 0.0, 99)
    floor.data.materials.append(fmat)

    cam_data = bpy.data.cameras.new("RenderCam")
    cam_obj = bpy.data.objects.new("RenderCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # Full head-to-boot framing at 3.85m / 36mm for 1280x720 + tight 1024x1024 face closeup!
    views = [
        ("lukas_face_closeup.png", 1024, 1024, (0.14, -0.74, 1.67), (0.0, -0.01, 1.65), 80.0),
        ("lukas_front.png", 1280, 720, (0.0, -3.85, 0.98), (0.0, 0.0, 0.96), 36.0),
        ("lukas_side.png", 1280, 720, (3.85, -0.10, 0.98), (0.0, 0.0, 0.96), 36.0),
        ("lukas_rear.png", 1280, 720, (0.0, 3.85, 0.98), (0.0, 0.0, 0.96), 36.0),
    ]
    for fname, w, h, loc, target, lens in views:
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        cam_data.lens = lens
        cam_obj.location = Vector(loc)
        cam_obj.rotation_euler = (Vector(target) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        out_path = os.path.join(OUT_RENDERS, fname)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        apply_subtle_grain_and_vignette(out_path)
        print("RENDER_OK:", out_path)

    # 5th view: Lukas inside French WW1 Trench + Gewehr 98
    if os.path.exists(TRENCH_GLB):
        bpy.data.objects.remove(floor, do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=TRENCH_GLB)
        if os.path.exists(GEWEHR_GLB):
            before = set(bpy.context.scene.objects)
            bpy.ops.import_scene.gltf(filepath=GEWEHR_GLB)
            for o in set(bpy.context.scene.objects) - before:
                if o.parent is None:
                    o.location += Vector((0.34, -0.14, 1.04))
                    o.rotation_euler = (0.15, -0.25, 0.35)
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        cam_data.lens = 35.0
        cam_obj.location = Vector((0.92, -3.10, 1.55))
        cam_obj.rotation_euler = (Vector((-0.05, 0.15, 1.32)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        out_tr = os.path.join(OUT_RENDERS, "lukas_in_trench.png")
        scene.render.filepath = out_tr
        bpy.ops.render.render(write_still=True)
        apply_subtle_grain_and_vignette(out_tr)
        print("RENDER_OK:", out_tr)


def main():
    clear_scene()
    # Separate collections: Face_Skin (EXCLUDED from Freestyle) vs Freestyle_Outer (INCLUDED)
    face_col = bpy.data.collections.new("Face_Skin")
    outer_col = bpy.data.collections.new("Freestyle_Outer")
    bpy.context.scene.collection.children.link(face_col)
    bpy.context.scene.collection.children.link(outer_col)

    verts, uvs, faces, face_uvs, vg_data = load_hm08_base()

    body_obj, body_map = build_submesh_from_ranges("Lukas_Body", verts, uvs, faces, face_uvs, vg_data["body"], face_col)
    eye_l, _ = build_submesh_from_ranges("Lukas_Eye_L", verts, uvs, faces, face_uvs, vg_data["helper-l-eye"], face_col)
    eye_r, _ = build_submesh_from_ranges("Lukas_Eye_R", verts, uvs, faces, face_uvs, vg_data["helper-r-eye"], face_col)
    relax_upper_eyelids_for_calm_gaze(body_obj, eye_l, eye_r)
    project_planar_front_eye_uv(eye_l)
    project_planar_front_eye_uv(eye_r)

    mat_skin = paint_lukas_skin_and_hair_uv(tex_size=2048)
    mat_eye = paint_calm_eye_material(size=512)
    body_obj.data.materials.append(mat_skin)
    eye_l.data.materials.append(mat_eye)
    eye_r.data.materials.append(mat_eye)

    # Strictly matte materials per Patch C Part B §8
    mat_tunic = make_matte_cloth_or_leather("Lukas_Feldgrau", (0.290, 0.353, 0.267), (0.16, 0.13, 0.10), roughness=0.88, specular=0.20, metallic=0.0, seed=1914)
    mat_collar = make_matte_cloth_or_leather("Lukas_CollarPiped", (0.275, 0.335, 0.252), (0.15, 0.12, 0.09), roughness=0.88, specular=0.20, metallic=0.0, seed=1914, top_red_piping=True)
    mat_trousers = make_matte_cloth_or_leather("Lukas_Trousers", (0.255, 0.305, 0.240), (0.14, 0.11, 0.08), roughness=0.88, specular=0.20, metallic=0.0, seed=1915)
    mat_boots = make_matte_cloth_or_leather("Lukas_Jackboots", (0.10, 0.09, 0.08), (0.20, 0.15, 0.10), roughness=0.72, specular=0.25, metallic=0.0, seed=1916)
    mat_leather = make_matte_cloth_or_leather("Lukas_Leather", (0.17, 0.11, 0.07), (0.09, 0.06, 0.04), roughness=0.75, specular=0.25, metallic=0.0, seed=1917)
    mat_helm_leather = make_matte_cloth_or_leather("Lukas_PickelhaubeLeather", (0.16, 0.17, 0.15), (0.09, 0.08, 0.07), roughness=0.82, specular=0.25, metallic=0.0, seed=1918)
    mat_brass = make_matte_cloth_or_leather("Lukas_AgedBrass", (0.62, 0.49, 0.22), (0.30, 0.22, 0.10), roughness=0.45, specular=0.30, metallic=1.0, seed=1919)
    mat_canvas = make_matte_cloth_or_leather("Lukas_Canvas", (0.44, 0.40, 0.32), (0.24, 0.20, 0.15), roughness=0.88, specular=0.20, metallic=0.0, seed=1921)

    # Closed tunic (extends up to 1.525 behind collar so ZERO shoulder/neck slits!), trousers, jackboots
    tunic = extract_clean_garment(
        body_obj, "Lukas_Tunic",
        lambda c: (0.80 < c.z < 1.525 and abs(c.x) < 0.435),
        offset_m=0.008, thickness_m=0.006, mat=mat_tunic, collection=outer_col, flare_bottom_z=1.00, smooth_iters=5, add_subsurf=True,
    )
    trousers = extract_clean_garment(
        body_obj, "Lukas_Trousers",
        lambda c: (0.28 < c.z < 0.99 and abs(c.x) < 0.28),
        offset_m=0.007, thickness_m=0.005, mat=mat_trousers, collection=outer_col, smooth_iters=4,
    )
    boots = extract_clean_garment(
        body_obj, "Lukas_Jackboots",
        lambda c: (c.z <= 0.40 and abs(c.x) < 0.28),
        offset_m=0.012, thickness_m=0.008, mat=mat_boots, collection=outer_col, smooth_iters=9,
    )

    gear = build_pickelhaube_and_gear(body_obj, tunic, mat_helm_leather, mat_collar, mat_brass, mat_leather, mat_canvas, outer_col)

    # Explicit safety check: delete any forbidden object names if ever present
    for obj in list(bpy.data.objects):
        n = obj.name.lower()
        if any(k in n for k in ("chinstrap", "chin_strap", "nurbs", "torus", "piping_ring", "hair_slab", "brow_slab", "eyebrow_cube", "block_hair")):
            bpy.data.objects.remove(obj, do_unlink=True)

    # Official 53-bone game_engine rig + artist weights + 6 facial blendshapes
    arm_obj = build_official_game_engine_rig(verts, vg_data)
    apply_official_weights(body_obj, body_map, arm_obj)
    add_facial_blendshapes(body_obj)

    all_parts = [eye_l, eye_r, tunic, trousers, boots] + gear
    for part in all_parts:
        transfer_weights(body_obj, part, arm_obj)

    # Export lukas_patchC.glb
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        export_apply=True,
        export_skins=True,
        export_morph=True,
    )
    print(f"LUKAS_PATCH_C_OK: bones={len(arm_obj.data.bones)} blendshapes=6 glb={OUT_GLB}")

    # Render all 5 Cycles 64-sample + OIDN views
    render_patch_c_views(outer_col)


if __name__ == "__main__":
    main()
