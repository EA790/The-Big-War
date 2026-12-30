#!/usr/bin/env python3
"""Render 3D preview photos of THE BIG WAR glTF models (characters lineup,
Lukas face closeup, and French WW1 trench map) via Blender 5.3.1 Cycles CPU."""

import math
import os
import bpy
from mathutils import Vector

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(REPO, "docs", "renders")
os.makedirs(OUT_DIR, exist_ok=True)


def setup_render(width=1280, height=720, samples=24, bg_rgb=(0.14, 0.13, 0.12)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # Enable Freestyle ink outlines for our cel-shaded visual bible look
    scene.render.use_freestyle = True
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    if not vl.freestyle_settings.linesets:
        vl.freestyle_settings.linesets.new("InkOutline")
    ls = vl.freestyle_settings.linesets[0]
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("InkStyle")
    ls.linestyle.thickness = 1.4
    ls.linestyle.color = (0.05, 0.045, 0.04)

    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (*bg_rgb, 1.0)
        bg.inputs[1].default_value = 0.75
    return scene


def add_camera(loc, target, lens=50.0):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj
    return cam_obj


def add_sun(loc, energy=3.2, color=(1.0, 0.95, 0.88), rot=(0.8, 0.1, 0.6)):
    ld = bpy.data.lights.new("Sun", type="SUN")
    ld.energy = energy
    ld.color = color
    lo = bpy.data.objects.new("Sun", ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = rot
    return lo


def add_area(loc, target, energy=120.0, size=2.0, color=(0.85, 0.90, 1.0)):
    ld = bpy.data.lights.new("Area", type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new("Area", ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
    return lo


def import_glb(rel_path, offset=(0.0, 0.0, 0.0), rot_z=0.0):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(REPO, rel_path))
    after = set(bpy.context.scene.objects) - before
    roots = [o for o in after if o.parent is None]
    for r in roots:
        r.location += Vector(offset)
        r.rotation_euler.z += rot_z
    return roots


def add_ground_plane(size=12.0, color=(0.18, 0.17, 0.15)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    plane = bpy.context.active_object
    mat = bpy.data.materials.new("GroundMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.92
    plane.data.materials.append(mat)


def render_all():
    # 1. Characters Lineup (Lukas, Emile, Oliver)
    scene = setup_render(1280, 720, samples=20, bg_rgb=(0.16, 0.15, 0.14))
    add_ground_plane(16.0, (0.20, 0.19, 0.17))
    import_glb("assets/characters/lukas_bauer_lod0.glb", (-0.85, 0.0, 0.0), 0.12)
    import_glb("assets/characters/emile_laurent_lod0.glb", (0.0, 0.0, 0.0), 0.0)
    import_glb("assets/characters/oliver_hargreaves_lod0.glb", (0.85, 0.0, 0.0), -0.12)
    add_sun((4, -4, 6), energy=2.8, rot=(0.75, 0.1, 0.5))
    add_area((-2.5, -2.5, 2.2), (0, 0, 1.1), energy=80.0, size=2.5, color=(0.82, 0.88, 0.98))
    add_area((2.5, 2.2, 2.0), (0, 0, 1.2), energy=60.0, size=2.0, color=(1.0, 0.90, 0.78))
    add_camera((0.0, -3.5, 1.15), (0.0, 0.0, 0.98), lens=50.0)
    out1 = os.path.join(OUT_DIR, "render_characters_lineup.png")
    scene.render.filepath = out1
    bpy.ops.render.render(write_still=True)
    print("RENDER_OK:", out1)

    # 2. Lukas Face & Upper-Torso Closeup
    scene = setup_render(1024, 1024, samples=24, bg_rgb=(0.15, 0.14, 0.13))
    import_glb("assets/characters/lukas_bauer_lod0.glb", (0.0, 0.0, 0.0), 0.18)
    add_sun((2, -3, 4), energy=2.6, rot=(0.85, 0.1, 0.4))
    add_area((-1.2, -1.6, 1.85), (0, 0, 1.66), energy=45.0, size=1.2, color=(0.86, 0.92, 1.0))
    add_area((1.3, 1.2, 1.9), (0, 0, 1.68), energy=55.0, size=1.2, color=(1.0, 0.92, 0.80))
    add_camera((0.22, -0.95, 1.66), (0.0, -0.02, 1.64), lens=78.0)
    out2 = os.path.join(OUT_DIR, "render_lukas_face_closeup.png")
    scene.render.filepath = out2
    bpy.ops.render.render(write_still=True)
    print("RENDER_OK:", out2)

    # 3. French WW1 Trench Map Wide Shot + Lukas + Gewehr 98
    scene = setup_render(1280, 720, samples=20, bg_rgb=(0.24, 0.23, 0.21))
    import_glb("assets/environments/french_trench_lod0.glb", (0.0, 0.0, 0.0), 0.0)
    import_glb("assets/characters/lukas_bauer_lod0.glb", (0.0, 0.4, 0.05), 0.25)
    import_glb("assets/weapons/gewehr_98_lod0.glb", (0.32, 0.22, 1.05), 0.35)
    add_sun((5, -6, 8), energy=3.0, color=(0.92, 0.88, 0.80), rot=(0.70, 0.15, 0.55))
    add_area((0.0, -3.5, 2.8), (0.0, 0.5, 1.0), energy=110.0, size=3.5, color=(0.84, 0.88, 0.92))
    add_camera((0.95, -4.6, 2.15), (-0.15, 0.6, 1.15), lens=35.0)
    out3 = os.path.join(OUT_DIR, "render_trench_map_wide.png")
    scene.render.filepath = out3
    bpy.ops.render.render(write_still=True)
    print("RENDER_OK:", out3)


if __name__ == "__main__":
    render_all()
