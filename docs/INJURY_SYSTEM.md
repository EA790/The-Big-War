# THE BIG WAR — Realistic Injury System Specification

**Design Rule:** There is **no HP bar** and **no magic healing**. Survival, movement, aiming, visuals, audio, and narrative choices are driven by an anatomical body-zone injury model.

---

## 1. Anatomical Body Zones & States

Every protagonist tracks **12 body zones**, each in one of **4 discrete states**:

| Zone ID | Display Name | States |
| :--- | :--- | :--- |
| `head` | Head | `healthy`, `wounded`, `broken` (fracture/concussion), `lost` (fatal) |
| `eyes` | Eyes | `healthy`, `wounded` (blurred), `lost` (one eye lost → permanent depth/FOV loss) |
| `neck` | Neck | `healthy`, `wounded` (severe bleed), `lost` (fatal) |
| `torso` | Torso | `healthy`, `wounded`, `broken` (ribs), `lost` (fatal) |
| `arm_l` / `arm_r` | Left / Right Arm | `healthy`, `wounded`, `broken` (sling), `lost` |
| `hand_l` / `hand_r` | Left / Right Hand | `healthy`, `wounded`, `broken`, `lost` |
| `leg_l` / `leg_r` | Left / Right Leg | `healthy`, `wounded`, `broken` (limp/crawl), `lost` (immobile) |
| `foot_l` / `foot_r` | Left / Right Foot | `healthy`, `wounded` (trench foot), `broken`, `lost` |

---

## 2. Systemic Conditions & Gameplay Consequences

| Condition | Trigger | Gameplay & Visual Impact | Treatment / Resolution |
| :--- | :--- | :--- | :--- |
| **Bleeding** (`bleed_rate: 0.0–1.0`) | Shrapnel, bullet, bayonet, laceration | Progressive crimson vignette, tunnel vision, weapon sway, heartbeat audio; eventual collapse if untreated. | Take cover → apply **Bandage** from inventory (stops bleeding only; wound remains bandaged). |
| **Broken Hand / Arm** | Blast impact, fall, blunt trauma | Cannot stabilize two-handed rifles; reload speed `-45%`; pistol-only or hipfire; visible sling/splint. | Splint in cover or wait for scene-end field dressing / Jack's triage. |
| **Broken Leg** | Artillery collapse, sniper hit, fall | Cannot sprint or vault; movement locked to limp/crawl (`0.35x` speed). | Splint / squad assist; persists until between-episode recovery. |
| **Lost Eye** | Shrapnel / facial trauma | Permanent half-screen peripheral darkening + depth-cue loss; Marco's sniper scope sway `+60%`. | Permanent across episodes & Season 2; NPCs comment on eye patch. |
| **Lost Leg** | Severe artillery/mine trauma | Cannot walk independently; must be carried by squad or hold cover; unlocks dedicated dialogue & endings. | Permanent; alters Ep 10 ending & Season 2 role. |
| **Concussion** | Nearby grenade / artillery shell | Motion blur, high-pitched tinnitus audio, muted dialogue, temporary input sluggishness (`6–14s`). | Take cover and wait out acute phase; stacking hits causes collapse. |
| **Burns** | Flamethrower, munition fire, mustard/heat | Pain hesitation during weapon draw/aim; requires bandage + cover. | Field dressing; visible scarring persists. |
| **Trench Foot / Illness** | Prolonged wet trench episodes (Ep 2–6) | Gradual stamina drain & slower climb/vault across episodes. | Dry boots / rest choices in Ep 4 ("Letters Home") or field hospital. |
| **Shell Shock / Trauma** (`trauma_level: 0–3`) | Cumulative horror, witnessing deaths, Verdun/Somme | Aim tremor, heavy breathing, brief audio/visual flashbacks, unlocks haunted dialogue options. | Tracked as psychological flag affecting Émile's Ep 7 crisis and Ep 10 endings. |

---

## 3. Data Model (TOML / Godot Resource)

Stored per-protagonist inside the season save file (`user://saves/season1_slotN.json`) and initialized from `data/characters/<id>.toml`:

```toml
[injury_state]
protagonist_id = "lukas_bauer"
blood_volume = 1.0          # 1.0 = full, <= 0.25 = collapse/WASTED
active_bleed_rate = 0.0     # blood_volume lost per second while unbandaged
concussion_timer = 0.0      # seconds remaining of acute blast disorientation
trench_foot_stage = 0       # 0 = none, 1 = mild, 2 = severe
trauma_level = 0            # 0..3 (shell shock)
bandages_remaining = 2
splints_remaining = 1

[injury_state.zones]
head = "healthy"
eyes = "healthy"
neck = "healthy"
torso = "healthy"
arm_l = "healthy"
arm_r = "healthy"
hand_l = "wounded"          # e.g., bandaged left hand
hand_r = "healthy"
leg_l = "healthy"
leg_r = "healthy"
foot_l = "healthy"
foot_r = "healthy"

[injury_state.zone_bandaged]
hand_l = true
```

### Godot 4.8 Integration Signals (`InjurySystem` Autoload / Component)
- `injury_applied(protagonist_id: String, zone: String, new_state: String, bleed_delta: float)`
- `bleeding_stopped(protagonist_id: String, zone: String)`
- `trauma_changed(protagonist_id: String, new_level: int)`
- `protagonist_collapsed(protagonist_id: String, cause_of_death: String, is_permadeath: bool)`

---

## 4. Story Graph & Narrative Integration

Injuries automatically publish read-only flags into the **Story Graph** (`StoryState.flags`) so dialogue trees, NPC barks, and endings react dynamically:
- `inj_<id>_hand_damaged` → Squadmates notice bandaged hand; weapon-handling dialogue branch alters.
- `inj_<id>_limping` → Escape QTEs offer "Hold cover for squad" instead of "Sprint across crater".
- `inj_<id>_lost_eye` → Visual eye-patch mesh swap + unique Ep 10 epilogue lines.
- `inj_<id>_shell_shock_high` → Unlocks Émile's Ep 7 breakdown scene and altered narrator voiceover.
- `triage_saved_<id>` → Set when Jack treats a wounded protagonist in Ep 7/9.

---

## 5. Death, WASTED Screen & Episode 10 Permadeath

Death triggers when:
1. `blood_volume <= 0.25` from untreated bleeding, **or**
2. A lethal zone (`head`, `neck`, `torso`) transitions to `lost`, **or**
3. Three or more non-lethal zones stack into `broken`/`lost` under active trauma.

### Death Flow by Episode
- **Episodes 1–9:** Triggers slow red vignette fade → **WASTED** screen (`Continue`, `Replay Chapter`, `Replay Episode`, `Exit to Menu`).
  - **Continue** advances to the **next protagonist or next episode part** (recording the failure flag rather than raw checkpoint reloading by default).
  - **Replay** lets the player replay the current chapter or whole episode at any time.
- **Episode 10 ("Aftermath"):** **PERMADEATH.** The `Continue` button is removed; the screen reads *"PERMADEATH — THE STORY ENDS HERE"*, permanently marking the protagonist deceased in the Story Graph and feeding directly into the ending pool and Season 2 legacy/descendant carryover.
