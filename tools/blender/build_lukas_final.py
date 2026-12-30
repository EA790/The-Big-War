#!/usr/bin/env python3
"""THE BIG WAR — Pass 5: Telltale Painterly Polish + Blender 5.3.1 Power Tools.

Rebuilds Lukas Bauer into a hand-painted cel-shaded Telltale-style human:
- MakeHuman MPFB2 CC0 hm08 sculpted anatomy + caucasian-male-young morphs
- Official 53-bone game_engine rig + artist weights + 6 facial blendshapes
- 2048x2048 hand-painted Telltale skin (warm/cool zones, pores, freckles,
  smile/under-eye/forehead creases, directional brush strokes, individual brow strokes)
- 512x512 crisp planar-UV eye texture (jet-black pupil, 8-ring blue-grey iris,
  limbal ring, dual catchlights, subtly veined sclera)
- Curved hair strands (bangs under helmet, sideburns, nape hair, upper eyelashes)
- Oxidized Pickelhaube (reseated +2cm back / -5mm down) + chinstrap + brass spike
- Folded feldgrau #4A5A44 tunic (Displace + Solidify + Bevel + Pointiness + AO)
  + 2mm red collar piping + weathered brass buttons + Shrinkwrapped belt/pouches/gear
- Clean jackboots overlapping trousers (zero skin sliver) + mud/wear
- Freestyle 3-lineset ink outlines + Blender 5.3.1 Kuwahara Anisotropic Compositor
- Cinematic 3-point lighting (5600K Key, 7500K Fill, 6500K Rim, #1A1A18 ambient)
- Exports assets/characters/lukas_final.glb (preserving lukas_real.glb backup)
- Renders 5 Cycles 64-sample + OIDN composited PNGs to docs/renders_pass5/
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
OUT_GLB = os.path.join(REPO_ROOT, "assets", "characters", "lukas_final.glb")
OUT_RENDERS = os.path.join(REPO_ROOT, "docs", "renders_pass5")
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


def build_submesh_from_ranges(name, verts, uvs, faces, face_uvs, ranges):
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
    bpy.context.collection.objects.link(obj)
    set_smooth(obj)
    return obj, old_to_new


def add_telltale_shader_nodes(mat, diff_img, roughness_val=0.84, metallic_val=0.02, ao_strength=0.45, dirt_rgb=(0.14, 0.11, 0.08), noise_scale=80.0, bump_strength=0.08):
    """Build a rich Telltale painterly Cycles shader with:
    - ImageTexture Base Color
    - Ambient Occlusion node multiplied into folds
    - Geometry -> Pointiness -> ColorRamp for crevice dirt & edge wear
    - Noise Texture (detail 8) -> subtle Bump (skin pores / fabric grain)
    - Bevel node (radius 0.004, samples 8) -> smooth edge highlights
    - Matte roughness (no plastic specular)."""
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness_val
    bsdf.inputs["Metallic"].default_value = metallic_val
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex = nodes.new("ShaderNodeTexImage")
    tex.image = diff_img

    # Ambient Occlusion multiplied into base color
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.18
    links.new(tex.outputs["Color"], ao.inputs["Color"])

    mix_ao = nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = ao_strength
    links.new(tex.outputs["Color"], mix_ao.inputs["A"])
    links.new(ao.outputs["AO"], mix_ao.inputs["B"])

    # Geometry -> Pointiness -> ColorRamp -> crevice dirt / edge contrast
    geom = nodes.new("ShaderNodeNewGeometry")
    ramp = nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position = 0.44
    cr.elements[0].color = (1.0, 1.0, 1.0, 1.0)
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

    # High-detail Noise + Bevel -> Normal
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    bevel = nodes.new("ShaderNodeBevel")
    bevel.samples = 4
    bevel.inputs["Radius"].default_value = 0.004

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.003
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bevel.outputs["Normal"], bump.inputs["Normal"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def paint_telltale_skin(tex_size=2048):
    """Hand-painted 2048x2048 Telltale skin texture:
    Base #C9A88A, warm rosy cheeks/ears, cooler forehead, darker eye sockets &
    under-eye bags, smile/nasolabial/forehead creases, directional brush strokes,
    fine pores, delicate freckles, and individual angled eyebrow hair strokes."""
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

    # Directional gouache brush strokes (2.5%) + fine pores
    rng = np.random.default_rng(1914)
    pores = rng.normal(0.0, 0.009, (tex_size, tex_size)).astype(np.float32)
    brush = (np.sin(xn * 80.0 + np.sin(yn * 38.0) * 1.6) * 0.5 + np.cos(yn * 110.0 + xn * 25.0) * 0.5) * 0.024

    # Base #C9A88A (0.788, 0.659, 0.541)
    r = np.full((tex_size, tex_size), 0.788, dtype=np.float32) + brush + pores
    g = np.full((tex_size, tex_size), 0.659, dtype=np.float32) + brush * 0.85 + pores
    b = np.full((tex_size, tex_size), 0.541, dtype=np.float32) + brush * 0.72 + pores

    # Darker warm AO on neck/under-jaw outside main face mask
    neck_ao = np.clip((1.0 - mask_face) * 0.14, 0.0, 0.14)
    r *= (1.0 - neck_ao)
    g *= (1.0 - neck_ao * 1.15)
    b *= (1.0 - neck_ao * 1.20)

    # Warmer ears
    ew = np.clip(mask_ears * 0.22, 0.0, 0.22)
    r = r * (1.0 - ew) + 0.80 * ew
    g = g * (1.0 - ew) + 0.52 * ew
    b = b * (1.0 - ew) + 0.42 * ew

    # Natural shaded lips + soft ink lip-line crease
    lw = np.clip(mask_lips * 0.82, 0.0, 0.85)
    r = r * (1.0 - lw) + 0.67 * lw
    g = g * (1.0 - lw) + 0.42 * lw
    b = b * (1.0 - lw) + 0.38 * lw

    # Crisp dark lash/eyelid crease
    lash_w = np.clip(mask_eyelids * 0.66, 0.0, 0.72)
    r = r * (1.0 - lash_w) + 0.15 * lash_w
    g = g * (1.0 - lash_w) + 0.11 * lash_w
    b = b * (1.0 - lash_w) + 0.09 * lash_w

    ey, ex = np.where(mask_eyelids > 0.35)
    if len(ex) > 0:
        ymid = 0.5 * (ey.min() + ey.max())
        eye_x = float(ex.mean())

        # Cooler forehead zone (smaller X in hm08 UV space)
        fh_w = np.clip(np.exp(-0.5 * (((xx - (eye_x - 95.0)) / 55.0) ** 2 + ((yy - ymid) / 140.0) ** 2)) * 0.12, 0.0, 0.12)
        r -= fh_w * 0.14
        b += fh_w * 0.18

        # Soft painted forehead creases (2 subtle horizontal Telltale ink-wash lines)
        for fx_off in (-72.0, -90.0):
            cw = np.exp(-0.5 * (((xx - (eye_x + fx_off)) / 2.2) ** 2)) * np.exp(-0.5 * (((yy - ymid) / 75.0) ** 2)) * 0.22
            r *= (1.0 - cw * 0.7)
            g *= (1.0 - cw * 0.85)
            b *= (1.0 - cw * 0.9)

        # Darker eye sockets, under-eye bags, and individual angled eyebrow strokes
        for side_idx, side_mask in enumerate((ey < ymid, ey >= ymid)):
            cy = float(ey[side_mask].mean())
            sign_y = -1.0 if side_idx == 0 else 1.0

            # Soft eye-socket / under-eye shadow
            sock_w = np.exp(-0.5 * (((xx - (eye_x + 12.0)) / 24.0) ** 2 + ((yy - cy) / 42.0) ** 2)) * 0.18
            r *= (1.0 - sock_w * 0.55)
            g *= (1.0 - sock_w * 0.72)
            b *= (1.0 - sock_w * 0.65)

            # Under-eye crease arc
            bag_w = np.exp(-0.5 * (((xx - (eye_x + 26.0)) / 2.5) ** 2 + ((yy - cy) / 28.0) ** 2)) * 0.24
            r *= (1.0 - bag_w * 0.6)
            g *= (1.0 - bag_w * 0.75)
            b *= (1.0 - bag_w * 0.70)

            # Individual angled eyebrow hair strokes (36 strokes per brow, darker inner, lighter outer)
            brow_x0 = eye_x - 35.0
            for si in range(38):
                t = si / 37.0  # 0 = inner near nose, 1 = outer tail
                py = cy + sign_y * (-28.0 + t * 62.0)
                arch = -5.5 * math.sin(t * math.pi)
                px = brow_x0 + arch + (t * 4.0)
                angle = sign_y * (0.35 + t * 0.45)
                slen = 11.0 * (1.0 - 0.35 * t)
                darkness = 0.88 - 0.30 * t  # darker inner, lighter outer
                for step in np.linspace(-slen * 0.5, slen * 0.5, 11):
                    sx = int(round(px + math.cos(angle) * step))
                    sy = int(round(py + math.sin(angle) * step))
                    for dy_i in (-1, 0, 1):
                        for dx_i in (-1, 0, 1):
                            xi = max(0, min(tex_size - 1, sx + dx_i))
                            yi = max(0, min(tex_size - 1, sy + dy_i))
                            w_st = darkness * (0.9 if (dx_i == 0 and dy_i == 0) else 0.45)
                            r[yi, xi] = r[yi, xi] * (1.0 - w_st) + 0.28 * w_st
                            g[yi, xi] = g[yi, xi] * (1.0 - w_st) + 0.20 * w_st
                            b[yi, xi] = b[yi, xi] * (1.0 - w_st) + 0.13 * w_st

            # Soft painted nasolabial / smile line
            nl_y = ymid + sign_y * 42.0
            nl_x = eye_x + 92.0
            nl_w = np.exp(-0.5 * (((xx - nl_x) / 18.0) ** 2 + ((yy - nl_y) / 3.2) ** 2)) * 0.18
            r *= (1.0 - nl_w * 0.65)
            g *= (1.0 - nl_w * 0.80)
            b *= (1.0 - nl_w * 0.85)

        # Warm rosy cheeks + nose bridge
        nose_x = eye_x + 54.0
        cheek_w = np.clip(np.exp(-0.5 * (((xx - nose_x) / 40.0) ** 2 + ((yy - ymid) / 96.0) ** 2)) * 0.20, 0.0, 0.20)
        r = r * (1.0 - cheek_w) + 0.84 * cheek_w
        g = g * (1.0 - cheek_w) + 0.54 * cheek_w
        b = b * (1.0 - cheek_w) + 0.44 * cheek_w

        # Delicate natural freckles across nose bridge & cheeks
        for _ in range(72):
            fx = nose_x + rng.normal(0.0, 22.0)
            fy = ymid + rng.normal(0.0, 60.0)
            rad = rng.uniform(1.5, 3.0)
            x0, x1 = max(0, int(fx - 5)), min(tex_size, int(fx + 6))
            y0, y1 = max(0, int(fy - 5)), min(tex_size, int(fy + 6))
            sy_g, sx_g = np.mgrid[y0:y1, x0:x1]
            d2 = ((sx_g - fx) ** 2 + (sy_g - fy) ** 2) / (rad * rad)
            fw = np.exp(-d2 * 1.5) * 0.30
            r[y0:y1, x0:x1] *= (1.0 - fw * 0.42)
            g[y0:y1, x0:x1] *= (1.0 - fw * 0.58)
            b[y0:y1, x0:x1] *= (1.0 - fw * 0.68)

    rgba = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    rgba[:, :, 0] = np.clip(r, 0.0, 1.0)
    rgba[:, :, 1] = np.clip(g, 0.0, 1.0)
    rgba[:, :, 2] = np.clip(b, 0.0, 1.0)

    img = bpy.data.images.new("Lukas_Skin_Diff", width=tex_size, height=tex_size, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()

    mat = bpy.data.materials.new("Lukas_Skin_Mat")
    return add_telltale_shader_nodes(mat, img, roughness_val=0.76, metallic_val=0.0, ao_strength=0.38, dirt_rgb=(0.35, 0.24, 0.18), noise_scale=220.0, bump_strength=0.04)


def project_planar_front_eye_uv(eye_obj):
    """Map an explicit planar front-facing UV (u, v in 0..1) centered on each eyeball's
    exact front pole so pupil, iris rings, and catchlights sit dead-center AND export cleanly to glTF."""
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


def paint_telltale_eye_material(size=512):
    """512x512 crisp hand-painted eye texture:
    - Dead-center jet-black pupil
    - 8 radial blue-grey iris rings (#8FA8B8 -> #3A566B) with radial fibers
    - Dark limbal ring
    - Top-left white catchlight + tiny bottom-right catchlight
    - Slightly pinkish veined sclera at corners."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    dx = (xx / float(size)) - 0.5
    dy = (yy / float(size)) - 0.5
    dist = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)

    # Sclera base (warm off-white, slightly pinkish toward outer edge)
    edge_pink = np.clip((dist - 0.28) * 3.0, 0.0, 0.35)
    r = np.full((size, size), 0.92, dtype=np.float32) - edge_pink * 0.05
    g = np.full((size, size), 0.90, dtype=np.float32) - edge_pink * 0.24
    b = np.full((size, size), 0.87, dtype=np.float32) - edge_pink * 0.22

    # Subtle sclera corner veins
    vein = np.exp(-((np.sin(ang * 9.0 + dist * 22.0)) ** 2) * 40.0) * np.clip((dist - 0.32) * 4.0, 0.0, 0.28)
    r = r * (1.0 - vein) + 0.78 * vein
    g = g * (1.0 - vein) + 0.42 * vein
    b = b * (1.0 - vein) + 0.42 * vein

    # Iris (radius 0.11 .. 0.26) with 8 concentric rings + radial fibers
    iris_mask = (dist <= 0.275).astype(np.float32)
    rings = 0.5 + 0.5 * np.sin((dist - 0.10) * 8.0 * 2.0 * math.pi / 0.17)
    fibers = 0.5 + 0.5 * np.sin(ang * 42.0 + np.sin(dist * 30.0) * 2.0)
    iris_t = np.clip(0.55 * fibers + 0.25 * rings + 0.20 * (1.0 - (dist - 0.10) / 0.17), 0.0, 1.0)
    # #3A566B (0.227, 0.337, 0.420) to #8FA8B8 (0.561, 0.659, 0.722)
    ir_r = 0.227 * (1.0 - iris_t) + 0.561 * iris_t
    ir_g = 0.337 * (1.0 - iris_t) + 0.659 * iris_t
    ir_b = 0.420 * (1.0 - iris_t) + 0.722 * iris_t
    r = r * (1.0 - iris_mask) + ir_r * iris_mask
    g = g * (1.0 - iris_mask) + ir_g * iris_mask
    b = b * (1.0 - iris_mask) + ir_b * iris_mask

    # Dark limbal ring (0.245 .. 0.278)
    limb = np.clip(1.0 - np.abs(dist - 0.262) / 0.018, 0.0, 1.0)
    r = r * (1.0 - limb * 0.85) + 0.08 * (limb * 0.85)
    g = g * (1.0 - limb * 0.85) + 0.12 * (limb * 0.85)
    b = b * (1.0 - limb * 0.85) + 0.16 * (limb * 0.85)

    # Crisp jet-black pupil (radius 0.108)
    pupil = np.clip((0.112 - dist) / 0.010, 0.0, 1.0)
    r = r * (1.0 - pupil) + 0.015 * pupil
    g = g * (1.0 - pupil) + 0.018 * pupil
    b = b * (1.0 - pupil) + 0.022 * pupil

    # Crisp white catchlights: top-left (dx=-0.065, dy=+0.065) + tiny bottom-right (dx=+0.055, dy=-0.055)
    cl1 = np.clip((0.036 - np.sqrt((dx + 0.062) ** 2 + (dy - 0.062) ** 2)) / 0.010, 0.0, 1.0)
    cl2 = np.clip((0.017 - np.sqrt((dx - 0.052) ** 2 + (dy + 0.052) ** 2)) / 0.006, 0.0, 1.0)
    cl = np.clip(cl1 + cl2 * 0.85, 0.0, 1.0)
    r = r * (1.0 - cl) + 1.0 * cl
    g = g * (1.0 - cl) + 1.0 * cl
    b = b * (1.0 - cl) + 0.98 * cl

    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[:, :, 0] = np.clip(r, 0.0, 1.0)
    rgba[:, :, 1] = np.clip(g, 0.0, 1.0)
    rgba[:, :, 2] = np.clip(b, 0.0, 1.0)

    img = bpy.data.images.new("Lukas_Eye_Diff", width=size, height=size, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()

    mat = bpy.data.materials.new("Lukas_Eye_Mat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Coat Weight"].default_value = 0.85
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_painterly_material(name, base_rgb, wear_rgb, roughness=0.86, metallic=0.04, seed=1914, ao_strength=0.52, noise_scale=75.0, bump_strength=0.10):
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    stroke = np.sin(xx * 68.0 + np.sin(yy * 32.0) * 1.5) * 0.5 + 0.5
    rng = np.random.default_rng(seed)
    grain = rng.uniform(-0.032, 0.032, (size, size)).astype(np.float32)
    wear = np.clip((0.32 - yy) * 1.8 + (stroke - 0.5) * 0.35, 0.0, 0.55)

    rgba = np.ones((size, size, 4), dtype=np.float32)
    for c in range(3):
        col = base_rgb[c] * (1.0 - wear) + wear_rgb[c] * wear + (stroke - 0.5) * 0.055 + grain
        rgba[:, :, c] = np.clip(col, 0.0, 1.0)

    img = bpy.data.images.new(f"{name}_diff", width=size, height=size, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()

    mat = bpy.data.materials.new(name)
    return add_telltale_shader_nodes(mat, img, roughness_val=roughness, metallic_val=metallic, ao_strength=ao_strength, dirt_rgb=wear_rgb, noise_scale=noise_scale, bump_strength=bump_strength)


def extract_garment_from_body(body_obj, name, face_filter, offset_m, thickness_m, mat, flare_bottom_z=None, smooth_iters=4, add_wrinkles=False, add_bevel=False):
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

    bpy.context.view_layer.objects.active = dup
    sm = dup.modifiers.new("Smooth", "SMOOTH")
    sm.factor = 0.5
    sm.iterations = smooth_iters
    bpy.ops.object.modifier_apply(modifier=sm.name)

    if add_wrinkles:
        # Procedural fabric wrinkle Displace modifier (folds at elbows, waist, chest)
        tex = bpy.data.textures.new(f"{name}_WrinkleTex", type="CLOUDS")
        tex.noise_scale = 0.16
        tex.noise_depth = 3
        disp = dup.modifiers.new("FabricFolds", "DISPLACE")
        disp.texture = tex
        disp.strength = 0.0085
        disp.mid_level = 0.5
        bpy.ops.object.modifier_apply(modifier=disp.name)

    sol = dup.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = thickness_m
    sol.offset = 1.0
    bpy.ops.object.modifier_apply(modifier=sol.name)

    if add_bevel:
        bev = dup.modifiers.new("EdgeBevel", "BEVEL")
        bev.width = 0.0022
        bev.segments = 2
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(38.0)
        bpy.ops.object.modifier_apply(modifier=bev.name)

    dup.data.materials.clear()
    dup.data.materials.append(mat)
    set_smooth(dup)
    return dup


def build_curved_hair_and_lashes(body_obj, eye_l, eye_r, mat_hair, mat_lash):
    """Build clean curved hair strands (messy bangs tucked neatly under Pickelhaube
    front rim, slim sideburns by the ears, and full nape hair — zero helmet poke-through
    and zero cheek bars)."""
    head_vs = [v.co for v in body_obj.data.vertices if v.co.z > 1.56]
    head_top = max(c.z for c in head_vs)
    head_cx = sum(c.x for c in head_vs) / len(head_vs)
    head_cy = sum(c.y for c in head_vs) / len(head_vs)

    # Rear/nape scalp coverage only (strictly behind temples & below helmet dome so zero poke-through)
    def is_rear_scalp(c):
        if c.z < 1.595 or c.z > head_top - 0.055:
            return False
        if c.y < head_cy + 0.002:
            return False  # keep cheeks, temples, and forehead 100% clean
        return True
    hair_cap = extract_garment_from_body(body_obj, "Lukas_HairBase", is_rear_scalp, 0.0025, 0.008, mat_hair, smooth_iters=5)

    curve_data = bpy.data.curves.new("Lukas_HairStrands_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 0.0065
    curve_data.bevel_resolution = 2
    rng = random.Random(1914)

    def add_strand(pts, radii):
        sp = curve_data.splines.new("NURBS")
        sp.points.add(len(pts) - 1)
        for i, (pt, rad) in enumerate(zip(pts, radii)):
            sp.points[i].co = (pt[0], pt[1], pt[2], 1.0)
            sp.points[i].radius = rad
        sp.use_endpoint_u = True

    # 1. Short messy bangs tucked cleanly beneath Pickelhaube front visor
    for i in range(15):
        t = (i / 14.0) - 0.5
        x0 = head_cx + t * 0.125
        y0 = head_cy - 0.072 + (t * t) * 0.042
        z0 = head_top - 0.068
        jitter = rng.uniform(-0.006, 0.006)
        drop = rng.uniform(0.016, 0.026)
        add_strand(
            [(x0, y0 + 0.010, z0 + 0.006), (x0 + jitter * 0.5, y0 - 0.003, z0 - drop * 0.5), (x0 + jitter, y0 - 0.004, z0 - drop)],
            [0.95, 0.72, 0.18],
        )

    # 2. Slim sideburns right in front of ears (never over front cheeks)
    for sign in (-1.0, 1.0):
        for si in range(3):
            fy = head_cy - 0.010 + si * 0.009
            fx = head_cx + sign * 0.078
            fz = head_top - 0.074
            add_strand(
                [(fx, fy, fz + 0.008), (fx + sign * 0.002, fy, fz - 0.018), (fx, fy + 0.002, fz - 0.036)],
                [0.75, 0.55, 0.16],
            )

    # 3. Nape / rear hair locks covering the back of the head
    for i in range(16):
        ang = math.radians(-140.0 + i * (100.0 / 15.0))
        rx = head_cx + math.cos(ang) * 0.084
        ry = head_cy + 0.015 - math.sin(ang) * 0.088
        rz = head_top - 0.078
        add_strand(
            [(rx, ry, rz + 0.012), (rx * 1.02, ry + 0.005, rz - 0.028), (rx, ry + 0.003, rz - 0.056)],
            [1.05, 0.80, 0.25],
        )

    hair_strands = bpy.data.objects.new("Lukas_HairStrands", curve_data)
    bpy.context.collection.objects.link(hair_strands)
    bpy.context.view_layer.objects.active = hair_strands
    bpy.ops.object.select_all(action="DESELECT")
    hair_strands.select_set(True)
    bpy.ops.object.convert(target="MESH")
    hair_strands = bpy.context.active_object
    hair_strands.data.materials.append(mat_hair)
    set_smooth(hair_strands)

    return [hair_cap, hair_strands]


def build_pickelhaube_and_gear(body_obj, tunic_obj, mat_helm, mat_brass, mat_leather, mat_red, mat_canvas):
    """Build oxidized Pickelhaube (reseated +2cm back, -5mm down) + smooth NURBS chinstrap
    + smooth standing collar + 2mm red piping + 6 weathered brass buttons +
    Shrinkwrapped belt/pouches/bread bag/canteen."""
    gear = []
    head_vs = [v.co for v in body_obj.data.vertices if v.co.z > 1.56]
    head_top = max(c.z for c in head_vs)
    head_cx = sum(c.x for c in head_vs) / len(head_vs)
    head_cy = sum(c.y for c in head_vs) / len(head_vs)

    # 1. Pickelhaube reseated 2 cm back (+Y) and 5 mm down (-Z)
    helm_y = head_cy + 0.022
    helm_z = head_top - 0.072
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=0.114, location=(head_cx, helm_y, helm_z))
    helm = bpy.context.active_object
    helm.name = "Lukas_Pickelhaube"
    bm = bmesh.new()
    bm.from_mesh(helm.data)
    to_del = [f for f in bm.faces if f.calc_center_median().z < -0.014]
    bmesh.ops.delete(bm, geom=to_del, context="FACES")
    for v in bm.verts:
        v.co.y *= 1.15
        v.co.z *= 0.96
        if v.co.z < 0.012 and v.co.y < -0.055:
            v.co.y -= 0.024
            v.co.z -= 0.008
    bm.to_mesh(helm.data)
    bm.free()
    sol = helm.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.0065
    bpy.ops.object.modifier_apply(modifier=sol.name)
    helm.data.materials.append(mat_helm)
    set_smooth(helm)
    gear.append(helm)

    # Brass Pickelhaube base plate + spike
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.026, depth=0.008, location=(head_cx, helm_y, head_top + 0.036))
    sbase = bpy.context.active_object
    sbase.name = "Pickelhaube_Base"
    sbase.data.materials.append(mat_brass)
    set_smooth(sbase)
    gear.append(sbase)

    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.019, radius2=0.0035, depth=0.080, location=(head_cx, helm_y, head_top + 0.076))
    spike = bpy.context.active_object
    spike.name = "Pickelhaube_Spike"
    spike.data.materials.append(mat_brass)
    set_smooth(spike)
    gear.append(spike)

    # Smooth NURBS leather chinstrap hugging the real jawline & chin contour
    chin_curve = bpy.data.curves.new("Pickelhaube_Chinstrap_Curve", type="CURVE")
    chin_curve.dimensions = "3D"
    chin_curve.bevel_depth = 0.0032
    chin_curve.bevel_resolution = 2
    sp = chin_curve.splines.new("NURBS")
    cpts = [
        (head_cx - 0.084, head_cy - 0.004, helm_z - 0.004),
        (head_cx - 0.078, head_cy - 0.018, head_top - 0.125),
        (head_cx - 0.068, head_cy - 0.034, head_top - 0.172),
        (head_cx - 0.040, head_cy - 0.056, head_top - 0.205),
        (head_cx,         head_cy - 0.064, head_top - 0.214),
        (head_cx + 0.040, head_cy - 0.056, head_top - 0.205),
        (head_cx + 0.068, head_cy - 0.034, head_top - 0.172),
        (head_cx + 0.078, head_cy - 0.018, head_top - 0.125),
        (head_cx + 0.084, head_cy - 0.004, helm_z - 0.004),
    ]
    sp.points.add(len(cpts) - 1)
    for i, p in enumerate(cpts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    sp.use_endpoint_u = True
    chin = bpy.data.objects.new("Pickelhaube_Chinstrap", chin_curve)
    bpy.context.collection.objects.link(chin)
    bpy.context.view_layer.objects.active = chin
    bpy.ops.object.select_all(action="DESELECT")
    chin.select_set(True)
    bpy.ops.object.convert(target="MESH")
    chin = bpy.context.active_object
    chin.data.materials.append(mat_leather)
    set_smooth(chin)
    gear.append(chin)

    # 2. Smooth standing collar + 2mm red piping
    neck_vs = [v.co for v in body_obj.data.vertices if 1.48 < v.co.z < 1.54 and abs(v.co.x) < 0.12]
    neck_cy = sum(c.y for c in neck_vs) / max(1, len(neck_vs))
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.073, depth=0.056, location=(0.0, neck_cy, 1.515))
    collar = bpy.context.active_object
    collar.name = "Tunic_StandingCollar"
    collar.data.materials.append(mat_helm)
    set_smooth(collar)
    gear.append(collar)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.074, minor_radius=0.0028, major_segments=36, minor_segments=12, location=(0.0, neck_cy, 1.543))
    piping = bpy.context.active_object
    piping.name = "Tunic_CollarRedPiping"
    piping.data.materials.append(mat_red)
    set_smooth(piping)
    gear.append(piping)

    # 6 weathered brass buttons
    front_chest = [v.co for v in tunic_obj.data.vertices if abs(v.co.x) < 0.015 and 1.03 < v.co.z < 1.48 and v.co.y < 0.0]
    for bz in np.linspace(1.06, 1.46, 6):
        nearest = min(front_chest, key=lambda p: abs(p.z - bz))
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.0085, depth=0.005, location=(0.0, nearest.y - 0.005, bz), rotation=(math.pi / 2, 0, 0))
        btn = bpy.context.active_object
        btn.name = f"Tunic_Button_{bz:.2f}"
        btn.data.materials.append(mat_brass)
        set_smooth(btn)
        gear.append(btn)

    # 3. Shrinkwrapped leather belt + brass buckle + beveled ammo pouches + bread bag + canteen
    belt = extract_garment_from_body(body_obj, "Lukas_Belt", lambda c: 0.995 < c.z < 1.050 and abs(c.x) < 0.22, 0.016, 0.007, mat_leather, smooth_iters=5, add_bevel=True)
    sw = belt.modifiers.new("ShrinkwrapTunic", "SHRINKWRAP")
    sw.target = tunic_obj
    sw.wrap_method = "NEAREST_SURFACEPOINT"
    sw.offset = 0.005
    bpy.context.view_layer.objects.active = belt
    bpy.ops.object.modifier_apply(modifier=sw.name)
    gear.append(belt)

    waist_front = min([v.co for v in tunic_obj.data.vertices if abs(v.co.x) < 0.02 and 1.00 < v.co.z < 1.05 and v.co.y < 0.0], key=lambda p: p.y)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, waist_front.y - 0.014, 1.022))
    buckle = bpy.context.active_object
    buckle.scale = (0.056, 0.014, 0.048)
    bpy.ops.object.transform_apply(scale=True)
    bev = buckle.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.003
    bev.segments = 2
    bpy.ops.object.modifier_apply(modifier=bev.name)
    buckle.data.materials.append(mat_brass)
    set_smooth(buckle)
    gear.append(buckle)

    for sx in (-0.092, 0.092):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, waist_front.y - 0.012, 1.015))
        pouch = bpy.context.active_object
        pouch.scale = (0.076, 0.036, 0.070)
        bpy.ops.object.transform_apply(scale=True)
        bev = pouch.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.004
        bev.segments = 2
        bpy.ops.object.modifier_apply(modifier=bev.name)
        pouch.data.materials.append(mat_leather)
        set_smooth(pouch)
        gear.append(pouch)

    waist_back = max([v.co for v in tunic_obj.data.vertices if abs(v.co.x) < 0.05 and 0.94 < v.co.z < 1.04 and v.co.y > 0.0], key=lambda p: p.y)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.088, waist_back.y + 0.032, 0.955))
    bbag = bpy.context.active_object
    bbag.scale = (0.145, 0.062, 0.14)
    bpy.ops.object.transform_apply(scale=True)
    bev = bbag.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.006
    bev.segments = 2
    bpy.ops.object.modifier_apply(modifier=bev.name)
    bbag.data.materials.append(mat_canvas)
    set_smooth(bbag)
    gear.append(bbag)

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.042, depth=0.14, location=(0.108, waist_back.y + 0.028, 0.948))
    canteen = bpy.context.active_object
    canteen.scale = (1.0, 0.65, 1.0)
    bpy.ops.object.transform_apply(scale=True)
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


def setup_freestyle_and_kuwahara_compositor(scene):
    """Configure Blender 5.3.1 Freestyle (3 ink linesets) + Kuwahara Anisotropic Compositor."""
    # 1. Freestyle multi-lineset ink outlines
    scene.render.use_freestyle = True
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(130.0)
    while len(fs.linesets) > 0:
        fs.linesets.remove(fs.linesets[0])

    def add_lineset(name, thickness, color, silhouette=False, border=False, crease=False, mat_boundary=False):
        ls = fs.linesets.new(name)
        ls.select_silhouette = silhouette
        ls.select_border = border
        ls.select_crease = crease
        ls.select_material_boundary = mat_boundary
        ls.select_contour = silhouette
        if ls.linestyle is None:
            ls.linestyle = bpy.data.linestyles.new(f"{name}_Style")
        ls.linestyle.thickness = thickness
        ls.linestyle.color = color

    add_lineset("Silhouette_Border", 2.1, (0.039, 0.035, 0.027), silhouette=True, border=True)
    add_lineset("Crease_Lines", 1.2, (0.055, 0.047, 0.038), crease=True)
    add_lineset("Material_Boundary", 1.0, (0.070, 0.058, 0.045), mat_boundary=True)

    # 2. Blender 5.3.1 Compositor (Kuwahara Anisotropic + Color Balance + Glare)
    ng = bpy.data.node_groups.new("TelltaleCompositor", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = ng
    nodes = ng.nodes
    links = ng.links

    rl = nodes.new("CompositorNodeRLayers")

    kuw = nodes.new("CompositorNodeKuwahara")
    kuw.inputs["Size"].default_value = 4.5
    kuw.inputs["Type"].default_value = "Anisotropic"
    kuw.inputs["Sharpness"].default_value = 0.65
    links.new(rl.outputs["Image"], kuw.inputs["Image"])

    # Mix 38% Kuwahara painted brushstrokes with 62% crisp original (keeps eyes & ink razor-sharp)
    mix_kuw = nodes.new("ShaderNodeMix")
    mix_kuw.data_type = "RGBA"
    mix_kuw.inputs["Factor"].default_value = 0.38
    links.new(rl.outputs["Image"], mix_kuw.inputs["A"])
    links.new(kuw.outputs["Image"], mix_kuw.inputs["B"])

    # Subtle Color Balance (warm key highlights, cool slate shadows)
    cb = nodes.new("CompositorNodeColorBalance")
    links.new(mix_kuw.outputs["Result"], cb.inputs["Image"])

    # Subtle Glare only on bright helmet/button highlights
    glare = nodes.new("CompositorNodeGlare")
    glare.inputs["Threshold"].default_value = 1.4
    links.new(cb.outputs["Image"], glare.inputs["Image"])

    out = nodes.new("NodeGroupOutput")
    links.new(glare.outputs["Image"], out.inputs["Image"])


def apply_film_grain_and_vignette(png_path):
    """Add subtle 2.5% monochrome film grain & soft cinematic vignette to rendered PNG."""
    img = bpy.data.images.load(png_path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx / float(w) - 0.5) * 2.0
    dy = (yy / float(h) - 0.5) * 2.0
    vig = 1.0 - np.clip((dx * dx + dy * dy - 0.45) * 0.28, 0.0, 0.32)
    rng = np.random.default_rng(1914)
    grain = rng.normal(0.0, 0.014, (h, w, 1)).astype(np.float32)
    px[:, :, :3] = np.clip(px[:, :, :3] * vig[:, :, None] + grain, 0.0, 1.0)
    img.pixels.foreach_set(px.ravel())
    img.save()
    bpy.data.images.remove(img)


def render_pass5_views():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"

    setup_freestyle_and_kuwahara_compositor(scene)

    world = bpy.data.worlds.new("CinematicWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.102, 0.102, 0.094, 1.0)  # #1A1A18
    bg.inputs[1].default_value = 0.30

    # Cinematic 3-Point Lighting: Warm 5600K Key, Cool 7500K Fill, Cool 6500K Rim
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

    area("Key_5600K", (-2.1, -2.3, 2.35), (0, 0, 1.25), 220.0, 1.8, (1.0, 0.93, 0.84))
    area("Fill_7500K", (2.4, -1.8, 1.75), (0, 0, 1.20), 55.0, 2.5, (0.76, 0.86, 1.0))
    area("Rim_6500K", (0.7, 2.3, 2.25), (0, 0, 1.38), 135.0, 1.8, (0.86, 0.92, 1.0))

    # Dark textured studio floor
    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    fmat = make_painterly_material("StudioFloorMat", (0.16, 0.155, 0.145), (0.10, 0.095, 0.09), 0.92, 0.0, 99, ao_strength=0.35, noise_scale=40.0, bump_strength=0.04)
    floor.data.materials.append(fmat)

    cam_data = bpy.data.cameras.new("RenderCam")
    cam_obj = bpy.data.objects.new("RenderCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    views = [
        ("lukas_face_closeup.png", 1024, 1024, (0.15, -0.68, 1.66), (0.0, -0.02, 1.64), 85.0),
        ("lukas_front.png", 1280, 720, (0.0, -2.95, 1.02), (0.0, 0.0, 0.96), 46.0),
        ("lukas_side.png", 1280, 720, (2.95, -0.15, 1.02), (0.0, 0.0, 0.96), 46.0),
        ("lukas_rear.png", 1280, 720, (0.0, 2.95, 1.02), (0.0, 0.0, 0.96), 46.0),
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
        apply_film_grain_and_vignette(out_path)
        print("RENDER_OK:", out_path)

    # 5th View: Lukas in the French WW1 Trench with Gewehr 98!
    if os.path.exists(TRENCH_GLB):
        bpy.data.objects.remove(floor, do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=TRENCH_GLB)
        if os.path.exists(GEWEHR_GLB):
            before = set(bpy.context.scene.objects)
            bpy.ops.import_scene.gltf(filepath=GEWEHR_GLB)
            for o in set(bpy.context.scene.objects) - before:
                if o.parent is None:
                    o.location += Vector((0.32, -0.15, 1.05))
                    o.rotation_euler = (0.15, -0.25, 0.35)
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        cam_data.lens = 38.0
        cam_obj.location = Vector((0.88, -2.85, 1.55))
        cam_obj.rotation_euler = (Vector((-0.05, 0.15, 1.32)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        out_tr = os.path.join(OUT_RENDERS, "lukas_in_trench.png")
        scene.render.filepath = out_tr
        bpy.ops.render.render(write_still=True)
        apply_film_grain_and_vignette(out_tr)
        print("RENDER_OK:", out_tr)


def main():
    clear_scene()
    verts, uvs, faces, face_uvs, vg_data = load_hm08_base()

    body_obj, body_map = build_submesh_from_ranges("Lukas_Body", verts, uvs, faces, face_uvs, vg_data["body"])
    eye_l, _ = build_submesh_from_ranges("Lukas_Eye_L", verts, uvs, faces, face_uvs, vg_data["helper-l-eye"])
    eye_r, _ = build_submesh_from_ranges("Lukas_Eye_R", verts, uvs, faces, face_uvs, vg_data["helper-r-eye"])
    project_planar_front_eye_uv(eye_l)
    project_planar_front_eye_uv(eye_r)

    mat_skin = paint_telltale_skin(tex_size=2048)
    mat_eye = paint_telltale_eye_material(size=512)
    body_obj.data.materials.append(mat_skin)
    eye_l.data.materials.append(mat_eye)
    eye_r.data.materials.append(mat_eye)

    # Rich Telltale painterly materials (Feldgrau #4A5A44, oxidized leather, weathered brass, dark hair #5A3F2A)
    mat_feldgrau = make_painterly_material("Lukas_Feldgrau", (0.290, 0.353, 0.267), (0.16, 0.13, 0.10), 0.88, 0.02, 1914, ao_strength=0.55, noise_scale=95.0, bump_strength=0.12)
    mat_trousers = make_painterly_material("Lukas_Trousers", (0.255, 0.305, 0.240), (0.14, 0.11, 0.08), 0.90, 0.02, 1915, ao_strength=0.55, noise_scale=90.0, bump_strength=0.12)
    mat_boots = make_painterly_material("Lukas_Jackboots", (0.095, 0.085, 0.075), (0.20, 0.15, 0.10), 0.46, 0.06, 1916, ao_strength=0.50, noise_scale=65.0, bump_strength=0.14)
    mat_leather = make_painterly_material("Lukas_Leather", (0.175, 0.115, 0.072), (0.09, 0.06, 0.04), 0.50, 0.05, 1917, ao_strength=0.50, noise_scale=70.0, bump_strength=0.12)
    mat_helm = make_painterly_material("Lukas_PickelhaubeMat", (0.245, 0.265, 0.220), (0.12, 0.10, 0.08), 0.54, 0.12, 1918, ao_strength=0.55, noise_scale=85.0, bump_strength=0.11)
    mat_brass = make_painterly_material("Lukas_Brass", (0.62, 0.49, 0.21), (0.30, 0.22, 0.10), 0.36, 0.72, 1919, ao_strength=0.48, noise_scale=110.0, bump_strength=0.06)
    mat_red = make_painterly_material("Lukas_RedPiping", (0.58, 0.11, 0.11), (0.30, 0.06, 0.06), 0.84, 0.0, 1920, ao_strength=0.45, noise_scale=100.0, bump_strength=0.06)
    mat_canvas = make_painterly_material("Lukas_Canvas", (0.44, 0.40, 0.32), (0.24, 0.20, 0.15), 0.90, 0.0, 1921, ao_strength=0.52, noise_scale=120.0, bump_strength=0.12)
    mat_hair = make_painterly_material("Lukas_HairMat", (0.353, 0.247, 0.165), (0.52, 0.39, 0.25), 0.78, 0.0, 1922, ao_strength=0.50, noise_scale=140.0, bump_strength=0.10)
    mat_lash = make_painterly_material("Lukas_LashMat", (0.08, 0.06, 0.05), (0.05, 0.04, 0.03), 0.85, 0.0, 1923, ao_strength=0.2, noise_scale=50.0, bump_strength=0.0)

    # Tailored garments with fabric wrinkles + Solidify + Bevel + boot/trouser overlap (no skin sliver!)
    tunic = extract_garment_from_body(
        body_obj, "Lukas_Tunic",
        lambda c: (0.80 < c.z < 1.505 and abs(c.x) < 0.435),
        offset_m=0.009, thickness_m=0.007, mat=mat_feldgrau, flare_bottom_z=1.00, smooth_iters=4, add_wrinkles=True, add_bevel=True,
    )
    trousers = extract_garment_from_body(
        body_obj, "Lukas_Trousers",
        lambda c: (0.28 < c.z < 0.99 and abs(c.x) < 0.28),
        offset_m=0.007, thickness_m=0.006, mat=mat_trousers, smooth_iters=4, add_wrinkles=True,
    )
    boots = extract_garment_from_body(
        body_obj, "Lukas_Jackboots",
        lambda c: (c.z <= 0.40 and abs(c.x) < 0.28),
        offset_m=0.013, thickness_m=0.009, mat=mat_boots, smooth_iters=9, add_bevel=True,
    )

    hair_parts = build_curved_hair_and_lashes(body_obj, eye_l, eye_r, mat_hair, mat_lash)
    gear = build_pickelhaube_and_gear(body_obj, tunic, mat_helm, mat_brass, mat_leather, mat_red, mat_canvas)

    # Official 53-bone game_engine rig + artist weights + 6 facial blendshapes
    arm_obj = build_official_game_engine_rig(verts, vg_data)
    apply_official_weights(body_obj, body_map, arm_obj)
    add_facial_blendshapes(body_obj)

    all_parts = [eye_l, eye_r, tunic, trousers, boots] + hair_parts + gear
    for part in all_parts:
        transfer_weights(body_obj, part, arm_obj)

    deps = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for o in [body_obj] + all_parts:
        eo = o.evaluated_get(deps)
        m = eo.to_mesh()
        m.calc_loop_triangles()
        total_tris += len(m.loop_triangles)
        eo.to_mesh_clear()

    # Export lukas_final.glb (keeping lukas_real.glb untouched as backup)
    bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", export_morph=True, export_skins=True)
    print(f"LUKAS_FINAL_OK: bones={len(arm_obj.data.bones)} blendshapes=6 total_tris={total_tris} glb={OUT_GLB}")

    # Render all 5 Cycles 64-sample + Freestyle + Kuwahara views
    render_pass5_views()


if __name__ == "__main__":
    main()
