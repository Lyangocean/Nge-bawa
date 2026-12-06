# Art Style & *Bully*-Scale Open-World Study — *Myanmar Childhood World*

## 1. Why the Previous Look Missed the Mark (Honest Audit)
1. **Heavy Screen Grain Destroyed Clarity:** Applying high-contrast noise at `30–45%` masked edges, dulled colors, and obscured facial details and architectural trim. Real nostalgic games keep rendering **razor-sharp and readable**, using only ultra-subtle warmth/tint (`~3–5%` max).
2. **Flat Primitives Looked Toy-Like ("Crummy"):** Relying solely on smooth geometric spheres and un-textured boxes makes buildings and trees read like basic shapes instead of lived-in places. Real worlds need **real painted image textures** (brick courses, teak planks, corrugated roof seams, grass texture, Burmese hand-painted signs) and **architectural craftsmanship** (arches, balconies, staircases, louver slats, wires, benches).
3. **Too Small & Static:** A `20m` courtyard isn't a *Bully*-style open world. To feel like a playable memory, the player needs a **multi-district campus + neighborhood street** they can freely roam.

---

## 2. Deep Dive: Which Nostalgic 3D Art Style Do Players Love Most?

Comparing the four proven art styles from cozy/nostalgic 3D games:

| Art Style | Examples | Why Players Love It | Risk for This Project | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **1. Stylized Hand-Painted Storybook** | *My Time at Sandrock*, *Ooblets*, *Dordogne*, *Animal Crossing* | Crisp illustrated/painted textures (gouache/wood/brick), warm shadows, timeless human warmth. **Highest emotional comfort (10/10).** | Needs clean painted textures instead of flat solid colors. | **RECOMMENDED BASE** |
| **2. Minimal Low Poly** | *A Short Hike*, *Tiny Glade*, *Alba* | Fast to build, clean readable silhouettes, peaceful atmosphere. | Can look empty/simple up close on a *Bully*-scale street without painted detail. | Blend with #1 for silhouette speed |
| **3. Anime / Ghibli Cel-Shaded** | *Ni no Kuni*, *Genshin*, *Story of Seasons* | Luminous emerald foliage, cobalt-blue shadows, vibrant sunlight. | Hard-edged anime outlines can look too "fantasy JRPG" for grounded Myanmar school life. | **Use Ghibli sunlight + foliage palette** |
| **4. PS2 Retro (*Bully* Era)** | *Bully*, *Shenmue*, *Persona 4* | Peak 2000s nostalgia, grounded multi-building scale, lived-in clutter. | Raw muddy PS2 textures look dated if not brightened and cleaned up. | **Use *Bully*'s scale, proportions & spatial design** |

### Approved Art Direction (Locked): **Style 4 — "Sun-Baked Tactile 3D Feature Film (*Pixar Luca* × *Stand By Me Doraemon* × *Bully* Scale)"**
- **Reference Benchmark:** [style_04_pixar_diorama.jpg](file:///Users/luekbrett/Documents/nge%20bawa/Art/StyleProposals/style_04_pixar_diorama.jpg)
- **Zero muddy grain & zero 2D comic outlines** — sculpted feature-film 3D appeal with `ACES Filmic` / `AgX` warm golden-hour sunlight, soft 35mm cinema depth-of-field, tactile micro-surface bounce, and zero plastic primitives.
- **Full Tactile PBR Texture Sets (`1024px` Albedo + Tangent Normal + Roughness):**
  - **Weathered Colonial Plaster & Exposed Brick:** Warm cream stucco with damp lower plinth wear and exposed terracotta brick patches (`brick_colonial`, `plaster_cream`).
  - **Sculpted Beveled Cobblestone & Laterite Earth:** Hand-laid stone walkways with sandy recessed joints and pebble-rich sun-baked red-brown earth (`cobble_walkway`, `courtyard_earth`, `laterite_track`).
  - **Hand-Rubbed Burmese Teak & Patinated Zinc:** Deep grain-normal teak planks (`teak_planks`) and ribbed weathered corrugated roofs (`corrugated_zinc`) with ridge caps, fascia boards, and rain gutters.
  - **Woven Cotton Cloth & *Shan* Embroidery:** Fine woven thread normals on the emerald-green checkered *pahso* (`pahso_plaid`) and geometric red-and-forest *Shan* satchel (`shan_weave`), plus glossy swirled glass *Gaw Li* marbles and native CoreText Burmese signboards (`sign_school`, `sign_teashop`, `sign_comicshop`, `sign_monezay`).
- **Organic 3D Foliage & Sculpted Characters:**
  - Replace sphere-blob canopies with gnarled buttress trunks, spreading branches, aerial vines, and **layered alpha-cutout leaf-sprig cluster cards** (`foliage_leaf_sprig`) casting dappled golden shadows.
  - Replace capsule mannequins with **feature-film stylized Myanmar students**: expressive round brown eyes with cornea gloss, sculpted tousled multi-lock hair, soft skin subsurface warmth, flush cheek *thanaka*, crisp collared `အဖြူအစိမ်း` white shirts, waist-folded checkered *pahso*, *Shan* bags, and Y-strap *nyat-phanat* flip-flops.
- **Lived-In Storytelling Props & Architecture:**
  - True curved colonial brick-trimmed arches, **open louvered classroom doors & windows** revealing wooden desks & chalkboards inside, bamboo-and-brick perimeter fencing with iron swing gates, vintage steel bicycles, `ရေအိုးစင်` pottery amphorae, glass candy jars & hanging snack packets at *Mone Zay Tan*, and **warm festoon string-lights** at `ရွှေသဇင်` teashop.

---

## 3. *Bully* (Bullworth Academy) Spatial Blueprint — Applied to Myanmar BEHS

Rockstar made Bullworth Academy feel huge without wasting empty land by combining **four tight, distinct districts** separated by walls, arches, and trees, traversed on **foot or bicycle** under a **school bell rhythm**:

1. **District 1 — Two-Story Heritage BEHS Quadrangle (`ပင်မကျောင်းဝင်း`):**
   - Classic colonial-Burmese architecture (*BEHS No. 1 / No. 2 Dagon* inspired): ground-floor **arched brick-and-cream colonnades**, exterior staircases climbing to **second-floor teak balconies**, central **Burmese *pyatthat* gable tower (`မုခ်ဦး`)** with school clock, shuttered louver windows with flower boxes, Principal/Staff room (for stealth missions!), library wing, and `ရေအိုးစင်` clay water-pot shelter.
2. **District 2 — Full-Size Green Football Stadium & Running Track (`ဘောလုံးကွင်း`):**
   - Lush green grass pitch ringed by a **red laterite running track (`မြေနီပြေးလမ်း`)**, covered **spectator bleachers (`ပွဲကြည့်စင်`)**, netted goalposts, corner flags, floodlights, sports shed, muddy goalmouth, and rain puddle.
3. **District 3 — Shaded Banyan Play Grove (`ညောင်ပင်ကွင်း`):**
   - Giant Banyan tree with tire swing sheltering **`ဂေါ်လီ` (*Gaw Li*)**, **`ဂျင်` (*Gyin*)**, **Red-Clay `ရွှံ့ခွက်ပေါက်` (*Shun Khwet Pauk*)**, **`ထုပ်စည်းတိုး` (*Htote See Toe*)**, and **Dodgeball (`ကြားလူပစ်`)**.
4. **District 4 — Outside the Gates: Myanmar Neighborhood Street (`ကျောင်းရှေ့ရပ်ကွက်`):**
   - Brick entrance arch opening onto a street lined with **`လက်ဖက်ရည်ဆိုင်` (*Pyin Htaung* Teashop)**, **`စာအုပ်အငှားဆိုင်` (Comic Rental Shop)**, **`မုန့်ဈေးတန်း` Snack Stalls**, wooden houses, overhead utility poles/wires, and a **stone canal bridge (`တံတား`)**.
