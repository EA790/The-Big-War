# THE BIG WAR — Production Asset Catalog & Mali-G57 MC2 Budgets

**Pipeline:** Blender 4.2+ headless Python generators → glTF 2.0 (`.glb`, Draco/meshopt optional, tangent space + skinning) → Godot 4.8.  
**Hardware Target:** Android Mali-G57 MC2 (720p–1080p, 30–60 FPS) + Desktop (1080p–1440p, 60 FPS).

---

## 1. Performance & LOD Budgets (Mali-G57 MC2)

| Asset Category | LOD0 (Closeup) | LOD1 (Mid) | LOD2 (Far) | Texture Atlas | Max Active Bones |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Protagonist Character | 14,000–18,000 tris | 7,000–9,000 tris | 2,500–3,500 tris | 1× 2048px (head/body) | 64 bones + 12 blendshapes |
| Supporting NPC | 8,000–11,000 tris | 4,000–5,500 tris | 1,500–2,000 tris | 1× 1024px | 48 bones |
| Hero Weapon (1st/Close) | 2,500–4,000 tris | 1,000–1,600 tris | 400–600 tris | 1× 1024px (shared wear) | 4–8 bones (bolt/mag) |
| Horse (Cavalry) | 10,000–13,000 tris | 5,000–6,500 tris | 2,000–2,500 tris | 1× 2048px | 42 bones |
| Tank / Armored Vehicle | 12,000–18,000 tris | 6,000–8,000 tris | 2,000–3,000 tris | 1× 2048px | 6–12 bones (turret/tracks) |
| Aircraft (Flyby/Cutscene) | 6,000–9,000 tris | 2,500–4,000 tris | 900–1,500 tris | 1× 1024px | 3 bones (prop/ailerons) |
| Scene Total Draw Budget | ≤ 180k visible tris | ≤ 120 draw calls | 1 directional + ≤ 4 local lights | Compressed ASTC 6×6 (Android) | — |

---

## 2. Protagonists (Season 1 — WW1)

All 6 protagonists share a retargetable humanoid rig (64 bones) + 5 core facial blendshapes (`smile`, `angry`, `sad`, `shock`, `pain`) + toggleable injury mesh overlays (bandaged hand/head/shoulder, arm sling, blood/mud decal layer, torn sleeve).

| ID | Name & Nation | Height / Build | Uniform Progression | Signature Props | Concept Art Ref |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `lukas_bauer` | Lukas Bauer (Germany, 18) | 1.78m, lean | 1910 feldgrau + Pickelhaube → 1916 Stahlhelm → torn 1918 | Anna's photo, wooden crucifix | `characters/02_char_lukas_bauer.jpg` |
| `oliver_hargreaves` | Oliver Hargreaves (Britain, 22) | 1.83m, athletic | Khaki officer dress + Sam Browne → muddy trench coat → loose collar | Webley holster, engraved cigarette case, signet ring | `characters/02_char_oliver_hargreaves.jpg` |
| `emile_laurent` | Émile Laurent (France, 19) | 1.75m, slim | 1914 blue/red → horizon-blue greatcoat + Adrian helmet | Sketchbook, charcoal pencil, Lucienne painting | `characters/02_char_emile_laurent.jpg` |
| `marco_bellini` | Marco Bellini (Italy, 20) | 1.80m, wiry | Grey-green Alpini + feathered cap → snow camo sniper wrap | Cloth-wrapped scoped Carcano, hunting knife, Giulia's ribbon | `characters/02_char_marco_bellini.jpg` |
| `jack_whitfield` | Jack Whitfield (USA, 17→20) | 1.77m, average | 1914 civilian suspenders → 1917 US olive-drab + Red Cross armband | Medic satchel, bandages/syringes, triage notebook, Eleanor's letter | `characters/02_char_jack_whitfield.jpg` |
| `sasha_volkov` | Sasha Volkov (Russia, 24) | 1.86m, broad | Imperial cavalry tunic + papakha → winter greatcoat → worn 1917 | Shashka sabre, wedding ring on cord, Orthodox cross | `characters/02_char_sasha_volkov.jpg` |

**Supporting Cast (15+):** Marie, Anna, Victoria, Lucienne, Giulia, Marco's Father, Eleanor, Katerina, Capitaine Bernard, Hans Weber, Camille (French nurse), Sgt. Collins, Dr. Rossi, Lt. Morgan, The Spy.

---

## 3. Weapons Catalog (Period-Accurate Silhouettes, No Logos)

Each weapon includes 4 material wear states (`clean`, `worn`, `muddy`, `bloodied`), reload + fire animations, and brass shell-casing VFX.

- **Germany (S1):** Gewehr 98, MP 18 (late S1), Luger P08, Stielhandgranate, MG 08. *(S2 additions: Kar98k, MP40, StG44, MG42, Walther P38.)*
- **Britain (S1):** Lee-Enfield SMLE (+ scoped sniper), Webley Mk VI, Mills bomb, Vickers MG, trench club. *(S2: Lee-Enfield No.4, Sten.)*
- **France (S1):** Berthier rifle, Lebel rifle, Chauchat LMG, Ruby pistol, F1 grenade, trench knife.
- **Italy (S1):** Carcano M91 (+ cloth-wrapped scoped), Beretta M1915, Bodeo revolver, SIPE grenade.
- **USA (S1, 1917–18):** M1903 Springfield, Colt M1911, M1917 revolver, Mk I grenade, BAR M1918, trench shotgun. *(S2: Thompson, M1 Garand, M1 Carbine.)*
- **Russia (S1):** Mosin-Nagant M91, Nagant M1895, Shashka cavalry sabre, Maxim PM1910. *(S2: PPSh-41, RGD-33.)*

---

## 4. Vehicles, Horses, Tanks, Planes & Artillery

### Season 1 (WW1)
- **Horses:** Sasha's dark bay cavalry horse (rigged: walk, trot, gallop, rear, hit reaction; saddle + bridle).
- **Trucks / Cars:** French Renault AG (Taxi of the Marne), German Daimler truck, British Model T ambulance.
- **Tanks (enterable / cinematic):** British Mark V (male/female), French Renault FT, German A7V.
- **Aircraft (flyby / dogfight cutscenes):** Sopwith Camel, Fokker Dr.I, SPAD S.XIII, Albatros D.V.
- **Artillery & Naval:** 75mm field gun, heavy howitzer, railway gun; distant channel/Mediterranean transport ships.

### Season 2 (WW2)
- **Tanks:** Panzer IV, Tiger I, Panther, Soviet T-34/76 (Sasha), US M4 Sherman (Jack), British Churchill/Cromwell.
- **Aircraft:** Spitfire, Bf 109, P-51 Mustang, Ju 87 Stuka, B-17.
- **Transport / Landing:** Willys Jeep, Opel Blitz, Kübelwagen, CCKW truck, Normandy landing craft.

---

## 5. Environments & Modular Sets

### Season 1 (12 Core Locations)
1. **Bavaria Village (Lukas Home, 1914)** — Cobblestone lanes, half-timber/stone houses, village church, autumn fields. *(Pass 2 Blender priority #1)*
2. **London Officers' Mess (Oliver Home, 1914)** — Wood-paneled dining hall, regimental banners, hearth fireplace, oil portraits. *(Pass 2 Blender priority #2)*
3. **Paris Montmartre Café & Steps (Émile Home, 1914)** — Golden-hour stone stairs, café tables, easel, boulevard kiosks. *(Pass 2 Blender priority #3)*
4. **Western Front Trenches (Somme / Verdun)** — Modular mud walls, duckboards, sandbags, dugouts, barbed wire, craters, dead trees, rain. *(Vertical Slice priority)*
5. **Italian Alps (Marco Home, 1914–15)** — Dolomites snow slopes, pine trees, wooden hunter's hut, crisp cold light.
6. **Ohio Small Town (Jack Home, 1914)** — Wooden clapboard houses, Main Street, pharmacy, town square.
7. **Russian Village & Wedding (Sasha Home, 1914)** — Wooden izba, golden wheat fields, distant onion-dome church.
8. **French Village Ruins** — Shattered masonry, broken church steeple, rubble piles, smoke plumes.
9. **Field Hospital** — Canvas surgical tents, iron cots, hanging lanterns, medical trays.
10. **Paris 1918** — Gas lampposts, trams, period recruitment/armistice posters.
11. **Italian Mountain Front** — High snowy ridges, stone firing outposts, cable lines.
12. **Russian Winter Front (1917)** — Frozen steppe, birch forest, snow trenches, campfires.

### Season 2 (6 Core Theaters)
- Paris 1940 (occupied — fictionalized iron-cross regime insignia), Stalingrad Ruins (winter), Normandy 1944 (beach/bunkers/hedgerows), Berlin 1945 (ruins), Pacific Island (Hiroshi — jungle/beach/bunker), Vienna / Austria (Franz).
