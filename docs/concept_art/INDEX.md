# THE BIG WAR — Visual Bible & Concept Art Index

All concept art follows the unified art direction in [`../VISUAL_STYLE.md`](../VISUAL_STYLE.md): hand-painted cel-shaded 3D aesthetic with crisp black ink outlines, realistic human anatomy, muted WW1 color grading, and minimal "movie-feel" UI.

---

## Completed Visual Bible Assets (21 Files)

### 1. Style Sheets (`style/`)
- [`01_style_soldier_closeup.jpg`](style/01_style_soldier_closeup.jpg) — Cel-shaded + ink-outline soldier portrait (Lukas in muddy trench, Telltale S1 painterly benchmark).
- [`01_style_trench_wideshot.jpg`](style/01_style_trench_wideshot.jpg) — Western Front trench establishing shot in autumn rain (duckboards, sandbags, barbed wire, sepia-slate palette).
- [`01_style_dialogue_ui_mockup.jpg`](style/01_style_dialogue_ui_mockup.jpg) — In-game Telltale-style 4-choice dialogue UI + timer bar + subtitles + letterbox bars.

### 2. Protagonist Character Reference Sheets (`characters/`)
All 6 Season 1 protagonists with front/side/back turnarounds, face studies, signature props, and combat injury variants:
- [`02_char_lukas_bauer.jpg`](characters/02_char_lukas_bauer.jpg) — Lukas Bauer (Germany, 18, Infantry Private).
- [`02_char_oliver_hargreaves.jpg`](characters/02_char_oliver_hargreaves.jpg) — Oliver Hargreaves (Britain, 22, Army Lieutenant).
- [`02_char_emile_laurent.jpg`](characters/02_char_emile_laurent.jpg) — Émile Laurent (France, 19, Conscript / Artist).
- [`02_char_marco_bellini.jpg`](characters/02_char_marco_bellini.jpg) — Marco Bellini (Italy, 20, Alpini Sniper).
- [`02_char_jack_whitfield.jpg`](characters/02_char_jack_whitfield.jpg) — Jack Whitfield (USA, 20, Army Medic).
- [`02_char_sasha_volkov.jpg`](characters/02_char_sasha_volkov.jpg) — Sasha Volkov (Russia, 24, Imperial Cavalryman).

### 3. Brand, Logos, App Icon & Key Art (`brand/`)
- [`09_brand_logo_variations.jpg`](brand/09_brand_logo_variations.jpg) — `THE BIG WAR` & `THE BIG WAR 2` ("It became bigger.") weathered stencil lockups.
- [`09_brand_app_icon.jpg`](brand/09_brand_app_icon.jpg) — Minimalist helmet + ember flame emblem on dark charcoal (48×48 to 512×512).
- [`09_brand_key_art_main.jpg`](brand/09_brand_key_art_main.jpg) — 6-protagonist staggered diagonal ensemble key art with per-character theater lighting.
- [`09_brand_key_art_alt_helmet_poppy.jpg`](brand/09_brand_key_art_alt_helmet_poppy.jpg) — Alternate key art / trailer frame: mud-caked helmet with red poppy.

### 4. Menus, HUD & WASTED Mockups (`ui/` — 1920×1080)
- [`06_ui_main_menu.png`](ui/06_ui_main_menu.png) — Main Menu with 8 navigation items, key-art backdrop, and narrator quote.
- [`06_ui_episode_select.png`](ui/06_ui_episode_select.png) — 10-episode Season 1 grid, completion %, choices summary, Replay Chapter/Episode, Ep 10 PERMADEATH badge.
- [`06_ui_story_graph.png`](ui/06_ui_story_graph.png) — DBH-style Global Story Graph node tree with current path, locked branches (`???`), and cross-protagonist links.
- [`06_ui_character_dossier.png`](ui/06_ui_character_dossier.png) — Character Dossier with service record, relationship bars, and 12-zone injury state readout.
- [`06_ui_settings.png`](ui/06_ui_settings.png) — Settings screen (Cel quality, resolution, letterbox, film grain, narrator/music/SFX/voice sliders, touch/gamepad).
- [`07_hud_desktop_minimal.png`](ui/07_hud_desktop_minimal.png) — Desktop Minimal HUD (no HP bar, no minimap, no ammo counter; diegetic prompt + bleeding cue + subtitles + letterbox).
- [`07_hud_mobile_touch.png`](ui/07_hud_mobile_touch.png) — Mobile Touch HUD (contextual fading joystick + Cover/Bandage touch controls + subtitles).
- [`08_ui_wasted_screen.png`](ui/08_ui_wasted_screen.png) — WASTED death screen (Continue advances to next protagonist; Episode 10 Permadeath variant documented).

---

## Queued Sheets (Pending Image-Gen Quota Reset or Blender Renders)

The built-in `generate_image` tool reached its ~5-hour quota after generating the 13 core sheets above. The remaining 22 reference sheets are queued cleanly in their target directories:
- **`weapons/` (6 sheets):** `03_weapons_germany.jpg`, `03_weapons_britain.jpg`, `03_weapons_france.jpg`, `03_weapons_italy.jpg`, `03_weapons_usa.jpg`, `03_weapons_russia.jpg`.
- **`vehicles/` (4 sheets):** `04_vehicles_cavalry_horse.jpg`, `04_vehicles_tanks.jpg`, `04_vehicles_planes.jpg`, `04_vehicles_trucks_artillery.jpg`.
- **`environments/` (12 sheets):** `05_env_bavaria_village.jpg`, `05_env_london_officers_mess.jpg`, `05_env_paris_montmartre_cafe.jpg`, `05_env_italian_alps.jpg`, `05_env_ohio_small_town.jpg`, `05_env_russian_village_wedding.jpg`, `05_env_western_front_trenches.jpg`, `05_env_french_village_ruins.jpg`, `05_env_field_hospital.jpg`, `05_env_paris_1918.jpg`, `05_env_italian_mountain_front.jpg`, `05_env_russian_winter_front.jpg`.

In Pass 2, these can either be generated via `generate_image` once the quota resets or rendered directly via **Blender 4.2+ headless** (Freestyle/Grease Pencil cel-shaded preview renders) as the 3D assets are produced.
