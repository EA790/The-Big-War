# THE BIG WAR

> *"It became bigger."*

An episodic, choice-driven narrative war drama built standalone on **Godot 4.8** (renderer, UI, audio, Jolt physics) and **Blender 4.2+ headless** (procedural glTF 2.0 character, weapon, vehicle, and environment pipeline), targeting **Android (`arm64-v8a`, Mali-G57 MC2 class, 720p–1080p, 30–60 FPS)** and **Desktop**.

## Core Pillars

- **Multi-Protagonist Episodic Narrative:** Season 1 (WW1, 1914–1918, 6 protagonists across Germany, Britain, France, Italy, USA, Russia) and Season 2 (WW2, 1939–1945, 9 protagonists: 6 legacy/descendants + Japan, Austria, Turkey). 10 variable-length episodes per season (1.5–3h each; ~40–55h total).
- **Hand-Painted Cel-Shaded "Movie-Feel":** Realistic human proportions rendered with painterly textures, 3-band cel shading, crisp ink outlines, cinematic fixed cameras, optional letterbox bars, and zero arcade HUD clutter.
- **Global Story Graph & Consequence:** Telltale-style linear episode pacing with 3–5 critical choices per episode, simultaneous Detroit-style protagonist switching during crossover battles, 30–48 season endings, WASTED advance-on-death in early episodes, and true **permadeath** in Episode 10 with Season 2 carryover.
- **Realistic Body-Zone Injury System (No HP Bar):** 12 anatomical zones (`healthy / wounded / broken / lost`), active bleeding & field bandaging, shell shock, trench foot, and dialogue/animation reactions.
- **15 Animation Principles Framework:** Full Godot 4.8 implementation via `AnimationTree`, `SkeletonModifier3D`, `TwoBoneIK`, and Jolt active ragdoll.

## Documentation & Visual Bible

- [`docs/VISUAL_STYLE.md`](docs/VISUAL_STYLE.md) — Art direction, color palettes, cel-shading & ink-outline shader spec, camera & HUD rules, Godot 4.8 Compositor Effects.
- [`docs/INJURY_SYSTEM.md`](docs/INJURY_SYSTEM.md) — Body-zone injury state machine, TOML/JSON schema, HUD/audio feedback, Story Graph flags, WASTED & permadeath rules.
- [`docs/ASSET_CATALOG.md`](docs/ASSET_CATALOG.md) — Complete Season 1 & 2 character, weapon, vehicle, and environment catalog with Blender 4.2+ modeling prompts and Mali-G57 MC2 LOD/triangle budgets.
- [`docs/concept_art/INDEX.md`](docs/concept_art/INDEX.md) — Visual Bible catalog of generated concept art, character turnarounds, brand/key art, UI/HUD/WASTED mockups, and queued Pass 2 sheets.
- [`docs/RESUME_STATE.md`](docs/RESUME_STATE.md) — Current build status, verified deliverables, blockers, and next-pass plan.

## License & Status

Private repository during active development (`EA790/The-Big-War`). Standalone Godot 4.8 + Blender 4.2+ project.
