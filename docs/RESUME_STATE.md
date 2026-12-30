# THE BIG WAR — Resume State

**Repository:** `EA790/The-Big-War` (private)  
**Target Stack:** Godot 4.8 (headless + Android `arm64-v8a` / Desktop) + Blender 4.2+ headless → glTF 2.0  
**Last Updated:** 2026-12-30  

---

## Completed in Pass 1 (Visual Bible & Foundations)

1. **Private GitHub Repository Created:** `EA790/The-Big-War` initialized on `main` (standalone; zero dependency on any other repo).
2. **Concept Art Visual Bible (`docs/concept_art/` — 21 files):**
   - `style/` (3): Soldier closeup, Western Front trench wide shot, in-game 4-choice dialogue UI mockup.
   - `characters/` (6): Full turnaround + face study + signature props + injury variants for **all 6 Season 1 protagonists** (Lukas Bauer, Oliver Hargreaves, Émile Laurent, Marco Bellini, Jack Whitfield, Sasha Volkov).
   - `brand/` (4): Logo variations (`THE BIG WAR` / `THE BIG WAR 2`), minimalist helmet+flame app icon, 6-protagonist main key art, alternate mud-helmet + poppy key art / trailer frame.
   - `ui/` (8, 1920×1080): Main Menu, Episode Select, DBH-style Story Graph, Character Dossier, Settings, Desktop Minimal HUD, Mobile Touch HUD, WASTED screen (with Ep 10 Permadeath note).
3. **Production Documentation (`docs/`):**
   - `docs/VISUAL_STYLE.md` — Palette, 3-band cel shading + inverted-hull ink outlines, camera/letterbox rules, minimal HUD rules, Godot 4.8 Compositor Effects.
   - `docs/INJURY_SYSTEM.md` — 12 body zones × 4 states, bleeding/bandaging/limp/lost-eye/concussion/trench-foot/shell-shock mechanics, TOML schema, Story Graph flags, WASTED & Ep 10 permadeath flow.
   - `docs/ASSET_CATALOG.md` — Full Season 1 & 2 character, weapon, vehicle, and environment catalog with Mali-G57 MC2 LOD0/LOD1/LOD2 triangle budgets.
   - `docs/concept_art/INDEX.md` — Complete Visual Bible inventory and queued sheet list.

---

## Honest Blockers & Notes

- **Image-generation quota hit (~5h cooldown):** Built-in `generate_image` hit its model quota (`gemini-nano-banana-3`) after generating the first 13 high-res concept sheets (3 style + 4 brand + all 6 protagonists).
  - **Queued (22 sheets):** 6 national weapon sheets (`weapons/`), 4 vehicle/horse/tank/plane sheets (`vehicles/`), and 12 Season 1 environment concept sheets (`environments/`).
  - **Workaround / Next Step:** Either generate the remaining 22 sheets once the quota resets (~5h), or render them via Blender 4.2+ headless cel-shaded renders directly during Pass 2 asset generation.
- **Engine & Tooling Not Yet Installed (deferred by choice to Pass 2):**
  - VM verified: Ubuntu x86_64, 4 vCPUs, 15 GiB RAM + 8 GiB swap, 85 GB free; Java, `keytool`, and `/opt/android-sdk` are preinstalled.
  - **Godot 4.8-stable** (released Dec 10, 2026) + Android export templates and **Blender 4.2+ headless** will be installed at the start of Pass 2.

---

## Next Pass (Pass 2 — Engine, Blender Pipeline & Vertical Slice)

1. Install **Godot 4.8-stable** (headless + Android export templates) and **Blender 4.2+ headless**; verify versions and Android export readiness.
2. Scaffold Godot 4.8 project (`project.godot`, `data/story_graph.toml`, `data/characters/*.toml`, `data/episodes/ep01.toml`, `seasons/season1/ep01_the_call/`).
3. Write full Episode 1 ("The Call") outline (Scenes A–H, 8 critical choices, 4 endings, Frank Woods-style narrator intro, WASTED handling).
4. Implement core Godot 4.8 systems: Story Graph + Save/Load + Main Menu + Dialogue/Choice UI + WASTED/Replay + Body-Zone Injury System + Movie Camera/Letterbox/Compositor Effects + 15 Animation Principles framework.
5. Generate first 3 protagonists (Lukas, Oliver, Émile) + 3 environments (incl. Western Front French trench vertical slice) in Blender headless → glTF 2.0 → Godot with cel-shaded + outline materials.
6. Build & verify playable vertical slice (trench + Lukas + dialogue + bleeding/bandage + WASTED + minimal HUD) via Godot headless test and Android `arm64-v8a` APK export.
