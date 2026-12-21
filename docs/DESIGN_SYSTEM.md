# Vaccino — Automotive Art Direction / Design System

## North star
A site that looks like a **premium automotive design studio made it**, not a school project dashboard. The first impression is emotional and visual; technical depth is available behind deliberate navigation.

## Art direction
- Approx. 80% luxury automotive marketing, 20% high-end engineering studio.
- Primary colors: near black `#090B0D`, charcoal `#171B1E`, warm ivory `#F5F2ED`.
- Accent: champagne gold `#CBB98B`, used sparingly for highlights, logos, fine rules and CTA details.
- High contrast; avoid white text on pale areas and layered-overlapping headlines.
- Typography: commanding oversized display headlines with purposeful negative space; thoughtful editorial/serif contrast for a single emphasis word. Content typography must remain readable on mobile.
- Sections: full-bleed hero, refined editorial story, focused interactive tools; variation in scale/contrast without clutter.
- Motion: camera and scene transitions should feel smooth and purposeful, never distracting. Respect `prefers-reduced-motion`.
- 3D model: dominant visual protagonist on landing; hover markers and interactions need accessible controls and explanatory labels.
- No indiscriminate gradients, glowing neon borders, stacked generic cards, unnecessary spinners or random decorative icons.

## Home hero
- Present the current V12 design as a large studio render (CAD render of the 16 Dec 2026 assembly). The render is a transparent cut-out with its own soft floor shadow; the graphite backdrop and a faint light behind the car come from CSS, so no light studio background is ever visible. Above 1100 px the car sits on the right and the copy stays on the dark side. At 1100 px and under, the render is a full-bleed band under the top bar and above the copy.
- The render settles in once (fade and slight scale), when the intro curtain lifts; no motion with reduced motion.
- Keep a clear secondary link to the interactive 3D model, labelled honestly as the previous version. Do not load WebGL on the home page.
- Keep the vehicle and editorial typography as the two main elements. Reserve champagne for small accents and focus cues.

## Functional UX
- Mouse drag, touch drag and keyboard orbit or zoom hide the hero copy and reveal the restore control. Restore returns to the composed view and focuses the viewer. Escape restores the introduction when the viewer has focus.
- Logo hover **scales**, doesn't turn white.
- Nextion: 3D vehicle HMI item opens an expanded UI prototype; same entry reachable from software page; labels show it's mock data.
- Maintain keyboard focus, visible interactions and meaningful fallbacks.

## Driver Studio

- Keep the pilot dominant. Put the heading and three equipment choices beside the stage on desktop. On narrow screens, put the heading above the stage and the equipment choices below it.
- Start with the entire pilot in a slightly angled portrait. Use a graphite background, a contact shadow and a warm key, cooler rim and soft fill. Keep the cloth matte, the visor dark and reflective, and the champagne V and supplied Shell mark small. Bake the marks into the cloth texture so they follow its surface.
- Focus Kask, Tulum and Eldiven on the head, chest and left glove. New selections interrupt the current camera move. Support orbit and zoom by mouse, touch or keyboard, and provide visible zoom and reset controls. Use instant focus and reset with reduced motion.
- Keep the equipment copy short. Identify the equipment as a visual concept and keep selection, certification and competition compliance unverified.
- Load the scene and its model only on the Driver route. Render while the camera moves or the stage changes, and stop when the user leaves.

## Engineering exhibits
- Give the 3D scene priority in Mechanical and Electrical. Put the active system introduction and keyboard-accessible part list beside the scene on desktop and below it on narrow screens. Put technical notes, power distribution, and battery calculations in disclosures.
- Use the active engineering system's part list for highlighting, projected markers, mesh picking and the inspector library. Reset returns to the active system view. A vertical touch gesture scrolls the page across the engineering viewer. Make the transmission animation easy to reach in Mechanical › Aktarma, and show its coupling control only there.
- Give 3B Model its own front three-quarter chassis view. Fit it to the viewport using the chassis and wheel bounds. Route entry and Reset share that pose.
- Put automatic graphics quality, contact shadows and advanced angles in the viewer settings disclosure. Keep reset and the relevant animation within reach. Use native keyboard behavior and return focus to Settings when Escape closes the disclosure.
- Give Simülasyon and Görüntü İşleme independent routes. Each page has an introduction, a media showcase and concise engineering notes. Preserve sensor and interface records in Technical Resources.
- Use the same media frame for competition photos. Hide the team gallery while it has no media; never show an empty slot on visitor pages. Add team-provided media in the project record with descriptive alt text and captions where available.

## Drivetrain configurator
- Keep a single vehicle canvas in Mechanical › Aktarma. Give Hub Motor and Merkezi Aktarma a compact keyboard-operable selector. Show the selected concept and its evaluation status above its component links and keep the detailed comparison in a disclosure.
- Preserve the user's camera when switching concepts. Fade and restore the existing central motor, belt, differential and shafts as a group. Reveal the hub inside the translucent right rear wheel in the vehicle reference frame (forward −X, up +Y, right −Z). Use that wheel as the common anchor for the motor, translucency and hotspot, and interpolate the battery between visual reserves. With reduced motion, apply the target state immediately.
- The selection drives the part list, hotspot and mesh eligibility, comparison and visible assemblies together. Suspend 3D picking during transitions. Keep textual part notes and comparison available without WebGL. Route changes outside Aktarma restore the central layout, and the presentation uses the central geometry.
- Keep the visual reserves in `vehicle-layout.js` and the existing shaft motion intact. Any future CAD fit, weight distribution or service access requires independent verification.

## Required quality checks
1. Test 1440px and 1920px desktop, ~768px tablet and 390px mobile viewport.
2. Verify scroll boundaries, no text overlap and no horizontal overflow.
3. Test navigation, intro, hover, 3D drag, Driver equipment focus and camera reset, Nextion dialog, Escape/focus, responsive controls.
4. Inspect browser console/network errors. A favicon 404 does not alone invalidate functionality; any missing JS/data/3D asset does.
5. Review screenshots before calling a visual design complete.
6. Keep existing vehicle, routes, assets and engineering data working.

## Output bar
Visually cohesive + real interactions + no misleading technical facts + tested. A passing unit test alone is insufficient for visual approval.
