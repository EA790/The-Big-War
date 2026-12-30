# THE BIG WAR — Visual Style Guide ("Movie-Feel")

**Target Engine:** Godot 4.8 (`Forward+` Desktop / `Mobile` renderer for Android Mali-G57 MC2)  
**Asset Pipeline:** Blender 4.2+ headless → glTF 2.0 (`.glb`) → Godot 4.8

---

## 1. Visual Pillars

1. **Hand-Painted Cel-Shaded + Ink Outlines:** Original stylized graphic-novel look inspired by *The Walking Dead Season 1* (Lee Everett). **Not** photorealistic, **not** anime/chibi/cartoon.
2. **Believable Human Anatomy:** Grounded adult proportions (1.75m–1.86m), realistic facial structure, age cues, dirt/blood/fatigue storytelling, stylized through painterly gouache brushwork and crisp black ink linework.
3. **"Feels Like a Movie, Not a Game":** Zero arcade HUD clutter. Fixed cinematic camera compositions with deliberate cuts; free-look only during quiet exploration beats.
4. **Emotional Grounding:** Period-accurate silhouettes and uniforms (no trademarked logos; Season 2 regime banners use fictionalized iron-cross-style insignia, never real hate/propaganda symbols).

---

## 2. Color Palettes & Theater Grading

### Season 1 (WW1, 1914–1918) — Muted Sepia / Desaturated Earth
| Role | Hex | Usage |
| :--- | :--- | :--- |
| Charcoal Ink | `#141311` | Outlines, UI base, letterbox |
| Trench Mud | `#3B3229` | Ground, shadows, weathered wood |
| Feldgrau / Khaki | `#5C6253` / `#7C6E52` | German & British uniforms |
| Horizon Blue | `#5C758C` | French uniforms (Émile) |
| Parchment Ivory | `#E8E2D5` | Primary UI text, stencil logos |
| Aged Gold | `#C7AD7F` | Accent labels, unlocked branches |
| Dull Crimson | `#9E2A2B` | Active selection, bleeding cues, WASTED |
| Snow Slate | `#7E93A3` | Italian Alps & Russian Winter fronts |

### Per-Protagonist Key Lighting Motifs
- **Lukas Bauer (Germany):** Cold overcast grey-slate (`#6B777D`)
- **Oliver Hargreaves (Britain):** Warm indoor lamp amber (`#C88A4B`)
- **Émile Laurent (France):** Golden Parisian dusk (`#D9A45B`)
- **Marco Bellini (Italy):** High-altitude snow-blue (`#7EA4C4`)
- **Jack Whitfield (USA):** Warm Midwest ochre (`#C79B63`)
- **Sasha Volkov (Russia):** Deep red-brown hearth/steppe (`#8E3E33`)

### Season 2 (WW2, 1939–1945) — Colder, Higher Contrast
- Shift color grading from warm sepia midtones to colder steel-blue shadows (`#1C242B`), sharper highlight contrast, and deeper blacks.

---

## 3. Shading & Ink Outline Specification (Godot 4.8)

### Character & Prop Cel Shader
- **Lighting Ramp:** 3-band stepped diffuse (`lit`, `mid-shadow`, `deep-shadow`) with soft 4% feathering to avoid aliasing on 720p mobile screens.
- **Rim Light:** View-angle Fresnel rim tinted by theater key light (clamped to `0.35` intensity so silhouettes read cleanly in dark trenches).
- **Painterly Hatching:** Screen-space or triplanar ink-hatch texture blended into `deep-shadow` band at `0.18` opacity.
- **Outlines:**
  - *Primary method (mobile-safe):* Inverted-hull `next_pass` shader with `cull_front`, vertex extrusion along smoothed normals (`0.0025m–0.0045m` scaled by camera distance, clamped at far distance to prevent ink blobs).
  - *Desktop optional enhancement:* Depth/normal edge detection via Godot 4.8 Compositor Effect for interior crease lines.

### Material & Texture Rules
- **Base Color (Albedo):** Hand-painted brushstrokes with baked ambient occlusion and subtle ink-line details along cloth seams, facial folds, and wood grain.
- **Roughness:** Kept high (`0.72–0.92`) on cloth, skin, mud, and wood; controlled specular (`0.35–0.55`) only on wet mud, steel helmets, leather boots, and weapon receivers.
- **No Glossy Plastic:** Avoid default PBR metallic shine.

---

## 4. Camera & Cinematography Rules

- **Dialogue & Narrative Beats:** Fixed cinematic camera angles (shot/reverse-shot, over-the-shoulder, Dutch angle for shell shock/crisis) with smooth cuts or slow dolly creeps (`0.05–0.12 m/s`).
- **Exploration Beats:** Constrained third-person / over-the-shoulder camera with gentle follow damping; no twitchy FPS freelook except sniper scope mode (Marco).
- **Focal Lengths:** `35mm` wide establishing (trenches/villages), `50mm` standard dialogue, `85mm` emotional closeups.
- **Letterbox Bars:** 2.35:1 cinematic black bars (`~8.5%` top & bottom) **ON by default during cutscenes**, toggleable in Settings.

---

## 5. Minimal HUD & Mobile Touch Rules

- **Strictly Forbidden:** Health bars, floating objective diamonds, minimaps, kill feeds, arcade hitmarkers, persistent ammo counters.
- **Allowed Elements:**
  1. **Subtitles:** Bottom-center, crisp sans-serif (`#F7F4EC`) with subtle dark backing, toggleable.
  2. **Diegetic Interaction Prompts:** Small world-anchored prompt (`[E] Take Cover`) only within `2.2m` of interactable object.
  3. **Contextual Ammo / Scope:** Only during Marco's sniper scope (breath/wind/drop) or explicit reload tension beats.
  4. **Injury Feedback:** Visual/audio first (bleeding red vignette, tunnel vision, ear ringing, limp animation); subtle text whisper only when an immediate action (`Hold [H] to Bandage`) is required.
- **Mobile Touch Controls:** Appear **only** when the current state needs them (left joystick during exploration, large tap buttons for Cover/Bandage, direct tap on 4 dialogue choices, swipe/drag for QTEs, hold-to-aim on sniper). Fade to `0%` opacity after 2.5s idle.

---

## 6. Post-Processing (Godot 4.8 Compositor Effects)

Implemented as a lightweight single-pass `CompositorEffect` (with mobile fallback `CanvasLayer` shader on `gl_compatibility` / low tier):
- **Film Grain:** Subtle animated monochrome grain (`intensity = 0.035`), toggleable in Settings.
- **Vignette:** Soft edge darkening (`0.22` normal; shifts to crimson pulse `0.55` during active bleeding).
- **Chromatic Aberration:** Off normally (`0.0`), spikes to `0.006` during concussion/explosion/shell-shock trauma.
- **Color Grading LUT:** Per-theater 3D LUT (WW1 muted sepia / alpine cold / WW2 steel contrast).

---

## 7. Brand & UI Typography

- **Title / Display:** Bold condensed weathered stencil block (`THE BIG WAR`, `THE BIG WAR 2`, `WASTED`), khaki-ivory `#ECE4D2` with single dull crimson accent `#9E2A2B`.
- **Body / Subtitles:** Clean humanist sans-serif (`DejaVu Sans` / `Inter` / `Noto Sans`) for high legibility at 720p mobile.
- **Visual Bible References:** See [`concept_art/INDEX.md`](concept_art/INDEX.md) for style sheets, character turnarounds, logos, app icon, key art, and UI/HUD/WASTED mockups.
