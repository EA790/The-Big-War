# THE BIG WAR — Resume State

**Repository:** `EA790/The-Big-War` (public)  
**Target Stack:** Godot 4.8 + Blender 5.3.1 headless → glTF 2.0  
**Last Updated:** 2026-12-30 (Pass 2 Complete)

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
