# Unslop Prayog — Implementation Plan

**Goal:** Apply unslop 9-pass methodology to Prayog landing page, removing AI tells (infinite loops, placeholder images, decorative filler) while preserving the strong utilitarian design system.

**Slop Level:** Light — surgical fixes only, keep existing design system.

---

## Phase 0: Setup & Baseline
- [ ] 0.1 Create planning files (task_plan.md, findings.md, progress.md)
- [ ] 0.2 Snapshot current build (`npm run build`)
- [ ] 0.3 Verify dev server runs

---

## Phase 1: Spacing (Pass 1)
*Everything on 4px grid, consistent rhythms*

- [ ] 1.1 Audit all spacing values in `assets/theme.css`, `assets/landing.css`, `assets/tool.css` against 4px scale
- [ ] 1.2 Fix arbitrary values: `calc(var(--tool-space-2) + 1px)` → proper token
- [ ] 1.3 Verify all padding/margin/gap values use `--space-*` / `--tool-space-*` tokens
- [ ] 1.4 Ensure icon box width + label gap consistent (8px or 10px)

---

## Phase 2: Color (Pass 2)
*One neutral ramp, 3 text roles, 1 accent with 4.5:1 contrast, no hue gradients/glows*

- [ ] 2.1 Remove hero ambient blobs (radial gradients + blur) — decorative filler
- [ ] 2.2 Remove ambient grid (linear gradient + 60s infinite animation) — decorative filler
- [ ] 2.3 Remove hero figure (picsum placeholder + grayscale filter + wash) — placeholder visual
- [ ] 2.4 Remove gradient washes behind content (hero-wash, hero-bg radial gradients)
- [ ] 2.5 Verify borders are hairline at 6-10% opacity
- [ ] 2.6 Ensure accent contrast ≥ 4.5:1 on all backgrounds (both themes)

---

## Phase 3: Icons (Pass 3)
*One line icon set, one size/stroke, text role color*

- [ ] 3.1 Remove hero `thinking-orb` breathing animation (decorative)
- [ ] 3.2 Remove `thinking-orb` from hero-brand row (decorative, not functional)
- [ ] 3.3 Keep `thinking-orb` only where functional (status indicators in tool pages)
- [ ] 3.4 Replace marquee bullet points (`⬤`) with CSS dots
- [ ] 3.5 Replace footer heart (♥) with inline SVG or remove
- [ ] 3.6 Verify all inline SVGs use consistent stroke width (1.5 or 2)

---

## Phase 4: Copy (Pass 4)
*No hype, no exclamation marks, plain words, no greeting headlines*

- [ ] 4.1 Remove infinite marquee — redundant with hero trust strip
- [ ] 4.2 Fix testimonial placeholders (picsum avatars, generic quotes)
- [ ] 4.3 Remove "Trusted by" framing — trust signals already in hero
- [ ] 4.4 Verify no exclamation marks in interface text
- [ ] 4.5 Short labels: "Explore tools" not "Explore all tools" ✅
- [ ] 4.6 Changes reference comparison: "+12% vs last month" format (N/A)

---

## Phase 5: Type (Pass 5)
*Type for character, 2 weights max (400/500), hierarchy from size not weight*

- [ ] 5.1 Verify clamp() scales use token values
- [ ] 5.2 Ensure `--font-sans` (Satoshi) for UI, `--font-serif` (Newsreader) for headlines, `--font-mono` (Geist Mono) for code/mono
- [ ] 5.3 Weights: 400/500/600 max, no 700-900
- [ ] 5.4 Hierarchy from size and color, not weight
- [ ] 5.5 No negative letter-spacing on small text

---

## Phase 6: Layout (Pass 6)
*Keep sections/order, fix proportions, hero composition*

- [ ] 6.1 Hero: asymmetric split (text center, but that's OK for landing)
- [ ] 6.2 Hero: one primary + one secondary action ✅
- [ ] 6.3 Navbar: quiet (logo, links, theme toggle) ✅
- [ ] 6.4 First screen: no dead empty band ✅
- [ ] 6.5 Mobile: stack in reading order ✅

---

## Phase 7: Details (Pass 7)
*Nested radii, quiet counts/meta, chart hierarchy, stat cards = numbers*

- [ ] 7.1 Nested radius: inner = outer - padding (never < 4)
- [ ] 7.2 Status badges → quiet mono text or keycap (already good)
- [ ] 7.3 Keyboard shortcuts → keycap style (already good)
- [ ] 7.4 Focus rings visible for keyboard users ✅
- [ ] 7.5 Verify hover states: color/surface step only (no transform/scale on cards)

---

## Phase 8: Visuals (Pass 8)
*Remove decorative filler, hero gets real visual with one moment*

- [ ] 8.1 **Hero figure**: Replace picsum placeholder with real product visual or remove
- [ ] 8.2 **Tool cards**: Replace 6 picsum images with real screenshots or remove media area
- [ ] 8.3 **Testimonials**: Replace 4 picsum avatars with real photos or remove
- [ ] 8.4 **Philosophy gallery**: Replace 4 picsum images with real diagrams or remove
- [ ] 8.5 Ensure ONE bright element per screen (tool grid is the moment)

---

## Phase 9: Motion (Pass 9)
*Remove looping/bouncy, keep explanatory only*

- [ ] 9.1 Remove blob-drift (25s infinite) — ambient blob animation
- [ ] 9.2 Remove grid-drift (60s infinite) — ambient grid animation
- [ ] 9.3 Remove mark-float (4s infinite) — hero mark floating
- [ ] 9.4 Remove pulse-dot (2s infinite) — trust dot pulsing
- [ ] 9.5 Remove marquee infinite scroll (30s linear infinite)
- [ ] 9.6 Remove testimonial carousel infinite loop (duplicated cards)
- [ ] 9.7 Keep: hero reveal (once), scroll reveal (once), card hover (explanatory)
- [ ] 9.8 Transition properties: color, background, border, opacity, transform only
- [ ] 9.9 One easing curve: `cubic-bezier(0.16, 1, 0.3, 1)` ✅
- [ ] 9.10 Durations from tokens: hover 120-180ms, enter 300-500ms

---

## Files to Modify

| File | Passes |
|------|--------|
| `assets/landing.css` | 1, 2, 3, 4, 7, 8, 9 |
| `index.html` | 2, 3, 4, 8 |
| `assets/theme.css` | 1, 2 |
| `assets/tool.css` | 1, 2 |
| `assets/landing.js` | 9 (if GSAP animations need removal) |

---

## Dependencies

- No new dependencies needed
- GSAP used only for scroll-triggered reveals (keep)
- `thinking-orb` web component (keep for status, remove decorative)