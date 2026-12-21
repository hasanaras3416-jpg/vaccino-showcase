# Vaccino 2027 — Showcase Project Context

**Last synchronized:** 2026-12-21  
**Status:** design direction agreed; interactive site in active development.

## Goal
A polished public-facing digital presentation for Vaccino, an electric student competition car project focused on energy efficiency and autonomous driving. The user wants an automotive-grade **visual concept**, not production CAD or certified mechanical engineering computed by the web agent.

## Approved design direction
- Roughly **80% Porsche/Mercedes-style premium automotive presentation, 20% detailed engineering exploration**.
- Vehicle should be the visual hero. Sparse navigation, dark graphite, off-white, restrained champagne-gold; expressive large type, genuine whitespace.
- Avoid dashboard layouts, card overload, excessive gold borders or visual effects.

## Existing functional implementation
- Public showcase repo; hash routes and static HTML/CSS/JS ES modules.
- The vehicle scene loads the team's **real Vaccino v3.1 CAD assembly** as a simplified GLB (`platform/assets/vehicle/vaccino_v31.glb`, ~3.7 MB, loaded lazily by `platform/src/cad-vehicle.js`). Until it loads, or if it fails, the earlier procedural model is shown. Computed checks (FEM, kinematics, interference) exist in the engineering repository; physical tests are still pending, so never present them as test results.
- Intro uses lion/Vaccino brand asset.
- `#/overview`: V12 render hero (since v13; see below), lion-triggered curtain reveal and editorial storytelling.
- `#/experience/showroom`: chassis showroom. The draft exterior source remains available for future integration, while default public routes and Reset show the chassis.
- `#/vehicle`: dedicated front three-quarter view of the chassis and wheels, with responsive framing and a matching reset.
- `#/mechanical` and `#/electrical`: scoped 3D exhibits of each system. Electrical groups battery calculations and power distribution under separate disclosures.
- `#/mechanical/transmission`: compare the Hub Motor and Merkezi Aktarma concepts in the shared Three.js scene. Part labels and comparison data are kept in `platform/data/project.json`.
- `#/autonomy/simulation` and `#/autonomy/vision`: independent software exhibits. Previous perception, sensor and interface routes open Görüntü İşleme, with the corresponding technical resources expanded for the sensor and interface links.
- `#/team/goals`, `#/inventory`: competition context and inventory. The team photo gallery is hidden until approved media is listed.
- Add media entries to `presentation.software[].media` or `presentation.competitionMedia` in `platform/data/project.json`. Each entry uses `type` (`image` or `video`), `src` relative to `platform/`, descriptive `alt` and an optional `caption`. Video entries can also reference a Turkish WebVTT file with `captions`.
- `#/driver`: Sürücü (formerly Driver Studio), a separate 3D equipment concept with a full-body view and close-ups of the helmet, suit and left glove. The pilot and equipment are visual concepts.
- Nextion display: browser-only expandable dashboard prototype; mock data, not actual serial/Nextion firmware.
- Intro logo hover grows rather than turning white.
- Overview hero labels fade when dragging to inspect the vehicle, with a restore action.

## V12 update (2026-12-17)
- Current design is **V12** (16 Dec 2026 STEP assembly, 595 parts). Home section 03 shows five V12 renders (`platform/assets/design/v12_*.webp`, cut out from the engineering repo's 1600×1200 renders; see v14 below) and a spec list taken from the V12 drawing pack and `DEVIR/17_V12_TEST_RAPORU.md`. FEM, mass and turning radius are computed values, not physical tests.
- The interactive 3D model is still `vaccino_v31.glb` and is labelled as the earlier concept (V3.1). No V12 GLB exists yet.
- `parameters.chassis` holds V12 overall dimensions. The old belt/pulley values moved to `parameters.historicalBeltConcept`; only the procedural fallback drawing in `vehicle.js` reads them.
- Links to `../inputs/*` and `../docs/simulation-architecture.md` were removed because those files are not in this repository.

## Driver Studio asset

- `platform/assets/driver/pilot.glb` is the team's own 174 cm driver model (Vaccino driver model, Mileage pose with hands on the wheel), seated in the real Vaccino seat with the 5-point harness, harness bar and steering wheel taken from the CAD assembly.
- Built in Blender (bpy via `cad run`) by `araclar/studyo/studyo_blender.py` in the engineering repository: studio materials (matte black suit, anthracite panels, gloss white helmet with champagne stripe, smoked visor), angle-based smooth shading, and the camera nodes `FocusHelmet`, `FocusSuit`, `FocusGlove`. Frame: metres, +Y up, +Z forward, lowest point at y=0.
- The previous CC0 pit-crew pilot was replaced on 2026-12-03.

## CAD vehicle (approved 2026-12-03)
The team captain approved publishing the real CAD as a **simplified visual GLB** (no STEP/STL). Regenerate it from the engineering repository:
`cad run araclar/site_glb.py` → gltf-transform (dedup, weld, simplify, quantize, normals removed) → copy to `platform/assets/vehicle/`, then
`python3 araclar/site_veri_guncelle.py <this repo>/platform/data/project.json` to refresh part texts, markers and dimensions.
- GLB node names equal site part ids (`frame`, `suspension`, `brake`, `steering`, `motor`, `diff`, `battery`, `drive`, `seat`, `hmi`, `pc`, `camera`, `power`) plus wheel groups `wheel_fl/fr/rl/rr` in wheel-centre coordinates.
- Frame: metres, forward −X, up +Y, right −Z, ground y=0; axles x=−1.0/+1.0, half track 0.505, tyre radius 0.279.
- Normals are computed in the browser with a 32° crease angle; brake lines carry front (blue) / rear (copper) circuit colours.

## Motion, flows and season cards (2026-12-03)
- `vehicle-kinematics.js` + `assets/vehicle/kinematik.json` (from `araclar/site_kinematik.py`): suspension travel and steering on Canlandır, using the CAD solver's per-corner transforms (bilinear in travel × rack). Shown on 3B Model and Mekanik › Süspansiyon.
- `flow-lines.js` + `assets/vehicle/hatlar.json` (from `araclar/site_hatlar.py`): brake flow follows the real CAD brake lines (rear trunk under the cabin floor, Rev D); electrical harness (pre-design) and flow toggle on Elektrik.
- `electrical-schematic.js`: animated 2D power/data schematic below the Elektrik viewer.
- `season-cards.js` + `assets/season.css`: competition card pack on Takım › Yarışma hedefleri (tear the pack, countdown stack, flip for details).
- Driver Studio product suggestions follow Bölüm I Madde 21–22 and Ek 2 'recommended' standards; links are retailer/manufacturer pages and must be re-checked before purchase.

## Technical factual boundaries
- **Decided:** 48 V 1000 W motor with integrated reduction and differential, two jointed half shafts. No belt, no clutch. The hub-motor option was removed from the site and part library on 2026-12-03 (the drivetrain selector hides itself with a single variant).
- Historical concept A: one hub motor within the **right rear wheel**, with the left rear wheel free. The visualization uses a translucent right wheel and an illustrative battery reserve near the former differential. The hub, mount compatibility, battery clearance, weight distribution, wiring and service access await engineering verification.
- Historical concept B: central BLDC, belt/pulley, differential and axle shafts to both rear wheels. The configurator reuses this geometry, the existing battery reserve and the coupled/coasting demonstration. Both configurations and transitions illustrate architecture only. Any efficiency and dynamics differences require validation.
- Older two-hub sketch is historical, not approved alternative A.
- Actual material choice, finished vehicle safety, dimensions of every part, driver clothing compliance, battery packaging and performance require verification.
- Driver scene and Nextion screens are visual demonstrations, never specification sheets.

## Team's division of labor
Real detailed structural CAD and production drawing: human CAD designer in Fusion 360. AI team: rapid website prototypes, interaction design, explanation, research and accessible visual concepts.

## Visitor navigation, V12 hero and team story (v13, 2026-12-21)
- **Menu:** Ana sayfa, Araç (`#/garage`), Mühendislik (`#/engineering`), Takım ve Yarışmalar (`#/team/goals`), İletişim (scrolls to the home contact section). Envanter (`#/inventory`), Mühendislik kararları (`#/decisions`) and Test planı (`#/tests`) are internal tools: still reachable by direct URL, not linked from the menu or the garage page.
- **Araç page:** image cards for V12 tasarımı (scrolls to home section 03), 3B konsept modeli (önceki sürüm V3.1) and Sürücü; Showroom as a secondary link. **Mühendislik page** (new route `engineering` in `presentation.routes`): Mekanik, Elektrik, Yazılım cards; Pist ve simülasyon and Atölye ve lift as secondary links. Card images: `assets/garage/` (crops of V12 renders, line art for the 3B and Sürücü cards) and `assets/software/sensor-yerlesimi.svg`.
- **Home hero:** a static V12 render (`assets/design/v12_hero.*`, narrow crop `v12_hero_dar.*` under 700 px) instead of the WebGL scene. Side by side above 1100 px, stacked (image above copy) at 1100 px and under. The hero links to the 3B model as "3B konsept modeli (önceki sürüm)".
- **3D viewer loads on demand:** `vehicle.js` (WebGL and the 3.7 MB GLB) is imported only on routes that show it (`vehicle`, `mechanical`, `electrical`, `experience`) or when Sunum (Aracı Tanı) is opened. The overview no longer initializes WebGL. The intro lion now fades the curtain while the render settles in.
- **Biz kimiz:** home section 04 with a short team description and a dated design timeline. The Takım ve Yarışmalar page shows a copy of the same block. Timeline facts come from the engineering repository (`DEVIR/KRONOLOJI.md`, `export/vaccino_v12/OKU_BENI.md`, `DEVIR/17_V12_TEST_RAPORU.md`); add a milestone only when it is dated there.
- **Team photos:** drop files into `platform/assets/team/` and list them in `presentation.competitionMedia` (see the README in that folder). While the list is empty the gallery section is hidden; no placeholder text is shown.

## Dark-background renders (v14, 2026-12-21)
- The V12 renders used on the site are **transparent WebP cut-outs**: the light grey studio backdrop and its shadows were removed and replaced by a soft contact/floor shadow baked into the image. The dark backdrop and the faint light behind the car come from CSS (`.scene-slot` gradient in the hero, `.v-design-grid figure` and `.route-card-media:not(.is-art)` gradient for gallery and cards). Do not add JPG copies of the light-background renders back.
- Files: `assets/design/v12_hero.webp` (1920×1440) and `v12_hero_dar.webp` (1080×900) for the hero; gallery `v12_on34`, `v12_arka34`, `v12_arka`, `v12_on`, `v12_detay_arka` (.webp, 16:9); `assets/garage/mekanik.webp`, `elektrik.webp`. `v12_on34.jpg` stays as the opaque link-preview (og/twitter) image, composited on the dark backdrop.
- The side render `v12_yan` is no longer used: it shows coloured CAD parts and backdrop seen through the wheels. The Araç page's V12 card uses the rear three-quarter cut-out.
- Sources: `export/vaccino_v12/goruntu/*.png` in the engineering repository. The cut-outs were made with a colour/gradient flood fill from the image border and edge matting, not by hand; regenerate them the same way when the renders change.
