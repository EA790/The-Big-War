# THE BIG WAR — Resume State

**Repository:** `EA790/The-Big-War` (public)  
**Target Stack:** Godot 4.8 + Blender 5.3.1 headless → glTF 2.0  
**Last Updated:** 2026-12-30 (Pass 6 Patch C — Clean Lukas Complete, Awaiting Approval)

---

## Pass 6 (Patch C) Summary — Clean Lukas Model

- **Exported Asset:** `assets/characters/lukas_patchC.glb` (`21 MB`, 53 official `game_engine` bones + artist weights, 6 facial blendshapes, MakeHuman MPFB2 `hm08` base anatomy).
- **Script:** `tools/blender/patch_lukas_c.py` (`blender --background --python tools/blender/patch_lukas_c.py -- --all`).
- **Artifacts Removed / Fixed:**
  - Removed chinstrap tube under chin (replaced with flat brim strap stored UP over Pickelhaube front visor).
  - Removed 3D red collar torus (replaced with flush 2 mm painted red piping on standing collar texture).
  - Filtered Freestyle strictly to `Freestyle_Outer` collection (`Silhouette + Border + Material Boundary`, `Crease=False`, `Edge Mark=False`, NEVER face/head skin → zero black nose crack).
  - Removed slab/curve hair meshes (hairline/bangs/sideburns/eyebrows + forehead AO shadow painted cleanly into 2048×2048 skin UV).
  - Disabled Kuwahara (zero wax/plastic blur); matte Principled BSDF (`Skin 0.80 / Spec 0.25 / SSS 0`, `Tunic 0.88 / 0.20`, `Boots 0.72 / 0.25`).
  - Calm eyes (upper eyelid lowered ~15–20% over iris, 1 mm eyeball recess, crisp planar-UV pupil + catchlight).
  - Closed tunic shoulder/neck seam (`Solidify + Bevel + WeightedNormal + Subsurf + DataTransfer` weights).
  - Full head-to-boot 16:9 turnaround framing (`3.85 m / 36 mm`) + 3-point lighting (400W 5600K Key, 120W 7500K Fill, 300W 6500K Rim).
- **Renders (`docs/renders_pass6/`):** `lukas_face_closeup.png` (1024×1024), `lukas_front.png`, `lukas_side.png`, `lukas_rear.png`, `lukas_in_trench.png` (1280×720).
- **Godot 4.8 Verification:** `lukas_patchC.glb` wired into `scripts/game_ep01.gd` & `data/characters/lukas_bauer.toml`; `godot --headless --path . --import` + `tests/verify_pass2.gd` passed (**22 / 22 assertions, 0 errors**).
- **Status:** Paused for approval before applying Patch C pipeline to Émile, Oliver, Marco, Jack, and Sasha.

---

## Pass 5 Summary — Lukas Bauer Telltale Painterly Polish

- **Exported Asset:** `assets/characters/lukas_final.glb` (`21 MB`, 53 official `game_engine` bones + artist weights, 6 facial blendshapes, packed 2048×2048 Telltale skin + 512×512 planar-UV eyes + 1024×1024 painterly cloth/leather textures). Backup preserved at `assets/characters/lukas_real.glb`.
- **Blender 5.3.1 Power Tools Applied (`tools/blender/build_lukas_final.py`):**
  - 3-lineset Freestyle ink outlines (`Silhouette_Border` 2.1px `#0A0907`, `Crease_Lines` 1.2px, `Material_Boundary` 1.0px).
  - Blender 5.3.1 Compositor (`CompositorNodeKuwahara` Anisotropic `size=4.5` mixed 38% + `ColorBalance` + `Glare` + subtle 2.5% film grain & vignette).
  - Shader nodes in every material (`Geometry.Pointiness`, `AmbientOcclusion`, `Bevel`, `NoiseTexture` detail 8, matte cel-friendly roughness).
  - Curved hair strands (bangs under Pickelhaube, slim sideburns, full nape hair), smooth NURBS chinstrap, Pickelhaube reseated `+2 cm` back / `-5 mm` down, fabric wrinkle `Displace` + `Solidify` + `Bevel`, Shrinkwrapped belt/gear, boot/trouser overlap closing the boot-top skin sliver.
  - Cinematic 3-point lighting (5600K Key, 7500K Fill, 6500K Rim, `#1A1A18` ambient 0.3).
- **Renders (`docs/renders_pass5/`):** `lukas_face_closeup.png` (1024×1024), `lukas_front.png`, `lukas_side.png`, `lukas_rear.png`, `lukas_in_trench.png` (1280×720).
- **Reusable Pipeline Doc:** `docs/PIPELINE_CHARACTERS.md`.
- **Godot 4.8 Verification:** `lukas_final.glb` wired into `scripts/game_ep01.gd` & `data/characters/lukas_bauer.toml`; `godot --headless --path . --import` + `tests/verify_pass2.gd` passed (**22 / 22 assertions, 0 errors**).
- **Status:** Paused for user approval of Lukas Pass 5 renders before applying the pipeline to Émile, Oliver, Marco, Jack, and Sasha.

---

## Installed & Verified Toolchain (x86_64 Ubuntu 24.04)

- **Godot:** `4.8.stable.official.6b1d9928d` (`~/.local/opt/godot/Godot_v4.8-stable_linux.x86_64`, symlinked at `~/.local/bin/godot`)
- **Blender:** `Blender 5.3.1` (hash `6dba84d904e6`, `~/.local/opt/blender/blender`, symlinked at `~/.local/bin/blender`, `import bpy` verified)
- **Display Mode:** Headless-only verification (`godot --headless`) in this remote VM (no GPU/windowed screenshot captured; `DISPLAY=:99` virtual Xvfb only, no Vulkan GPU driver).

*(Note: `/opt` and `/usr/local/bin` are root-owned in this container, so both tools were installed user-locally under `~/.local/opt/` and symlinked into `~/.local/bin/` with `PATH` updated in `~/.bashrc`.)*

---

## Pass 2 Verification Results

- `godot --headless --path . --import`: **PASS** (all 9 `.glb` assets imported cleanly, 0 errors).
- `godot --headless --path . --quit-after 1` (Main Menu): **PASS** (0 errors).
- `godot --headless --path . scenes/game_ep01.tscn --quit-after 1` (Vertical Slice): **PASS** (0 errors).
- `godot --headless --path . --script res://tests/verify_pass2.gd`: **PASS — 22 / 22 assertions, `failures=0`**.

---

## Generated 3D Assets (Blender 5.3.1 Headless → glTF 2.0)

| Asset | File(s) | Rig / Blendshapes | Tri Count |
| :--- | :--- | :--- | :--- |
| Lukas Bauer | `assets/characters/lukas_bauer_lod0.glb`, `_lod1.glb` | 64 bones (spine, jaw/eyes, forearm twist, 5-finger hands, coat overlap, weapon sockets; 4-bone smooth skinning), 6 blendshapes | LOD0: 24,688 / LOD1: 10,200 |
| Émile Laurent | `assets/characters/emile_laurent_lod0.glb`, `_lod1.glb` | 64 bones (4-bone smooth skinning), 6 blendshapes | LOD0: 24,376 / LOD1: 10,200 |
| Oliver Hargreaves | `assets/characters/oliver_hargreaves_lod0.glb`, `_lod1.glb` | 64 bones (4-bone smooth skinning), 6 blendshapes | LOD0: 22,456 / LOD1: 10,200 |
| French WW1 Trench | `assets/environments/french_trench_lod0.glb` | 245 modular objects (walls, duckboards, sandbags, wire, dead tree, mud) | LOD0: 39,056 |
| Gewehr 98 | `assets/weapons/gewehr_98_lod0.glb` | Stylized bolt-action rifle + painterly wood/steel maps | LOD0: 1,488 |
| Lee-Enfield SMLE | `assets/weapons/lee_enfield_lod0.glb` | Stylized SMLE + 10-round box mag + painterly maps | LOD0: 1,536 |

All assets pack procedural painterly diffuse, normal, and roughness textures and receive Godot 4.8 `cel_surface.gdshader` + `ink_outline.gdshader` inverted-hull `ShaderMaterial` at runtime in `scenes/game_ep01.tscn`.

---

## Exact LOC per File / Module (2,995 Total)

- **Project & Shaders (96 LOC):** `project.godot` (48), `assets/shaders/cel_surface.gdshader` (33), `assets/shaders/ink_outline.gdshader` (15).
- **Core Gameplay Scripts (1,073 LOC):** `scripts/game_ep01.gd` (215), `scripts/injury_system.gd` (180), `scripts/dialogue_system.gd` (172), `scripts/story_graph.gd` (158), `scripts/story_state.gd` (134), `scripts/wastedscreen.gd` (89), `scripts/animation_principles.gd` (78), `scripts/camera_director.gd` (52), `scripts/save_system.gd` (47).
- **UI Scene Controllers (323 LOC):** `scripts/ui/character_dossier.gd` (71), `scripts/ui/main_menu.gd` (65), `scripts/ui/episode_select.gd` (62), `scripts/ui/story_graph_ui.gd` (54), `scripts/ui/settings_ui.gd` (42), `scripts/ui/credits_ui.gd` (29).
- **Godot Scenes (78 LOC):** `scenes/main_menu.tscn` (12), `scenes/episode_select.tscn` (12), `scenes/story_graph.tscn` (12), `scenes/character_dossier.tscn` (12), `scenes/settings.tscn` (12), `scenes/credits.tscn` (12), `scenes/game_ep01.tscn` (6).
- **Data TOML (826 LOC):** `data/squads.toml` (296), `data/episodes/ep01.toml` (147), `data/story_graph.toml` (141), `data/generals.toml` (86), `data/weapons.toml` (78), `data/characters/*.toml` (78 across 6 files).
- **Blender Pipeline & Tests (547 LOC):** `tools/blender/generate_pass2_assets.py` (451), `tests/verify_pass2.gd` (96).

---

## What Works (Verified) vs Placeholders

- **Verified working:**
  - Full TOML loader & Story Graph (`nodes` + `edges` + flags + trust + permadeath flag).
  - 6 fictionalized generals (`data/generals.toml`) & 24 named squad members across all 6 nations (`data/squads.toml`).
  - Realistic 12-zone `InjurySystem` (bleeding drain, field bandage stopping bleed + Story Graph flag sync, untreated bleeding → `WastedScreen`, Ep 10 permadeath mode).
  - `SaveSystem` JSON checkpoint save/load round-trip.
  - All 7 Godot scenes instantiate cleanly; `scenes/game_ep01.tscn` loads Lukas + French trench + Gewehr 98 with cel-outline shaders, fixed Telltale 3/4 & closeup cameras, timed 4-choice dialogue, bleeding left-hand injury, `[H]` bandage prompt, and WASTED flow.
  - Pass 1 Visual Bible: 21 concept art sheets & 1920×1080 UI/HUD/WASTED mockups in `docs/concept_art/`.
- **Placeholders / Next Milestones (Pass 3):**
  - `AnimationPrinciples` (`scripts/animation_principles.gd`) has all 15 principle states + procedural spine counter-rotation/lean wired, awaiting authored skeletal animation clips in `AnimationTree` + Jolt active ragdoll physics shapes.
  - Audio & Voice: `docs/VOICE_AND_AUDIO_PROMPTS.md` authored; voiceover `.ogg` clips and ambient rain/shellfire SFX not yet generated/wired into `AudioStreamPlayer`.
  - Episode 1 Scenes A–G playable scripting (currently Scene H vertical slice is playable; Scenes A–G are outlined in `data/episodes/ep01.toml`).
  - Remaining 3 protagonists (Marco, Jack, Sasha) & Bavaria/London/Montmartre environments in Blender.
  - Godot 4.8 Android export templates + `arm64-v8a` APK build.
