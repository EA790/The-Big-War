# THE BIG WAR — Reusable Telltale Character Production Pipeline

**Toolchain:** Blender 5.3.1 headless + MakeHuman MPFB2 CC0 `hm08` base mesh (`~/.local/opt/mpfb2/src/mpfb/data/`) → glTF 2.0 (`.glb`) → Godot 4.8 (`cel_surface.gdshader` + `ink_outline.gdshader`).  
**Reference Implementation:** [`tools/blender/build_lukas_final.py`](../tools/blender/build_lukas_final.py).

---

## Step-by-Step Reusable Pipeline (All 6 Season 1 Protagonists)

1. **Anatomical Base Mesh & Morphs (Zero Primitives for Body/Head/Hands)**
   - Load `base.obj` (`hm08`, preserving exact vertex indices).
   - Apply MakeHuman macro morph targets per character age/nationality/build (`caucasian-male-young`, `universal-male-young-*`, height scale: Lukas 1.78m, Oliver 1.83m, Émile 1.75m, Marco 1.80m, Jack 1.77m, Sasha 1.86m).
   - Extract `body`, `helper-l-eye`, and `helper-r-eye` with smooth shading.

2. **Hand-Painted 2048×2048 Telltale Skin & Face UV Texture**
   - Load MPFB2's official 2048×2048 UV masks (`mpfb_face.jpg`, `mpfb_eyelids.jpg`, `mpfb_lips.jpg`, `mpfb_ears.jpg`).
   - Paint warm/cool facial zones, subtle directional gouache brush strokes (2–3%), fine low-opacity skin pores, natural shaded lips, dark upper lash lines, subtle under-eye/smile/forehead creases, darker neck/jaw AO, freckles/stubble/scar per character, and **35–40 individual angled eyebrow strokes** per brow.

3. **Crisp Planar-UV Eye Texture (512×512)**
   - Project an explicit planar front-facing UV map centered on each eyeball's exact front pole (`project_planar_front_eye_uv`) so glTF 2.0 preserves exact pupil alignment.
   - Paint dead-center jet-black pupil, 8 concentric radial-fiber iris rings (per-character eye color), dark limbal ring, dual white catchlights (top-left + small bottom-right), and slightly pinkish veined sclera.

4. **Curved Hair Strands & Eyelashes (`bpy.data.curves` → Mesh)**
   - Build scalp base cap + beveled 3D hair curves for bangs peeking under headgear, sideburns, full nape hair (zero bald back), and 5 curved upper eyelashes per eye.
   - Apply painterly streaked hair material + Freestyle material-boundary ink lines.

5. **Tailored Uniforms & Gear Derived from Real Anatomy**
   - Extract tunic/greatcoat, trousers, and boots directly from the sculpted body polygons (`extract_garment_from_body`) with:
     - `Smooth` + `Displace` (procedural `CLOUDS` fabric wrinkles)
     - `Solidify` (6–12mm) + `Bevel` (2 segments) on cuffs, collar, hem, and boot tops
     - 6–12 cm trouser/boot overlap so zero skin sliver appears at boot cuffs
   - Seat headgear cleanly over cranium + bangs (Pickelhaube / Officer Cap / Adrian Helmet / Alpini Feathered Cap / Brodie Helmet / Papakha).
   - `Shrinkwrap` + `Bevel` belt, ammo pouches, bread bag, canteen, and signature props.

6. **Telltale Cycles Shader Graph (Every Material)**
   - `ImageTexture` → `AmbientOcclusion` (multiplied into folds) → `Geometry.Pointiness → ColorRamp` (crevice dirt/edge wear) → `Principled BSDF` (matte roughness `0.76–0.90` on cloth/skin, `0.45–0.55` on leather/boots).
   - `NoiseTexture` (detail 8) + `Bevel` (radius `0.004`, samples 8) → `Bump` → `Normal`.

7. **Official 53-Bone Rig, Artist Weights & 6 Facial Blendshapes**
   - Build MakeHuman's `rig.game_engine.json` (53 bones) from morphed joint cubes.
   - Apply `weights.game_engine.json` to `body`, transfer weights to garments/eyes/hair/gear via `DATA_TRANSFER` (`POLYINTERP_NEAREST`).
   - Add 6 shape keys (`smile`, `angry`, `sad`, `shock`, `pain`, `tired`).

8. **Export, Preview Render & Godot 4.8 Verification**
   - Export `assets/characters/<id>_final.glb` (`export_morph=True`, `export_skins=True`).
   - Render preview sheets in Cycles CPU (64 samples + OIDN) with **3-lineset Freestyle ink** (`Silhouette_Border` 2.1px `#0A0907`, `Crease_Lines` 1.2px, `Material_Boundary` 1.0px), **Blender 5.3.1 Kuwahara Anisotropic Compositor** (`size=4.5`, blended 38%), **3-point cinematic lighting** (5600K Key / 7500K Fill / 6500K Rim), and subtle 2.5% film grain + vignette.
   - Import in Godot 4.8 (`godot --headless --path . --import`), apply `cel_surface.gdshader` + `ink_outline.gdshader`, and run `tests/verify_pass2.gd`.
