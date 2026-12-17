# Unslop Prayog — Findings

## Audit Summary

### Slop Signs by Category

| Category | Count | Severity | Key Issues |
|----------|-------|----------|------------|
| **Surfaces & Color** | 5 | Medium | Ambient blob/grid animations, gradient washes, hero figure placeholder |
| **Type** | 0 | Clean | Good token-based clamp() scales, proper font stack |
| **Icons** | 4 | Medium | Decorative thinking-orb, marquee bullets, footer heart, hero breathing orb |
| **Spacing** | 2 | Low | `calc(var(--tool-space-2) + 1px)`, arbitrary padding |
| **Copy** | 3 | Medium | Redundant marquee, placeholder testimonials, redundant trust signals |
| **Components** | 3 | Medium | Placeholder picsum images (hero, 6 tool cards, 4 testimonials, 4 gallery) |
| **Visuals** | 6 | High | All images from picsum, ambient blobs/grid as decoration |
| **Motion** | 7 | High | 7 infinite loops (blob, grid, mark, pulse, marquee, carousel, orb) |

---

## Slop Signs Detail

### Surfaces & Color (Pass 2)
| Sign | Location | Fix |
|------|----------|-----|
| Ambient blob animations (25s/60s infinite) | `landing.css` lines 255-282 | Remove — decorative filler |
| Ambient grid animation (60s infinite) | `landing.css` lines 284-297 | Remove — decorative filler |
| Hero figure (picsum + grayscale + wash) | `index.html` lines 103-106, `landing.css` 405-426 | Replace with real visual or remove |
| Hero gradient washes (radial gradients) | `index.html` lines 61-65, `landing.css` 247-260 | Remove — decorative |
| Gradient washes behind content | `landing.css` lines 421-426 | Remove — decorative |

### Icons (Pass 3)
| Sign | Location | Fix |
|------|----------|-----|
| `thinking-orb` breathing in hero (state="breathing") | `index.html` line 74 | Remove — decorative |
| `thinking-orb` in hero-brand row | `index.html` line 74 (sr-only) | Remove |
| Marquee bullet points (⬤) | `index.html` lines 113-139 | Replace with CSS `::before` |
| Footer heart (♥) | `landing.css` line 1072 | Replace with inline SVG or remove |

### Spacing (Pass 1)
| Sign | Location | Fix |
|------|----------|-----|
| `calc(var(--tool-space-2) + 1px)` | `tool.css` line 657 | Use `--tool-space-3` (12px) |
| Arbitrary padding in testimonial controls | `landing.css` line 931-935 | Use token values |

### Copy (Pass 4)
| Sign | Location | Fix |
|------|----------|-----|
| Infinite marquee repeats trust signals | `index.html` lines 110-141 | Remove — redundant with hero trust strip |
| Testimonial placeholders (picsum + generic quotes) | `index.html` lines 396-517 | Replace with real or remove |
| "Trusted by" framing in marquee | `index.html` line 110 | Remove — hero trust strip covers it |

### Components (Pass 7)
| Sign | Location | Fix |
|------|----------|-----|
| Hero figure picsum image | `index.html` line 104 | Replace or remove |
| 6 tool card media images (picsum) | `index.html` lines 166, 205, 244, 295, 328 | Replace with real screenshots or remove |
| 4 testimonial avatars (picsum) | `index.html` lines 404, 419, 434, 449 | Replace or remove |
| 4 philosophy gallery images (picsum) | `index.html` lines 371, 375, 379, 383 | Replace or remove |

### Visuals (Pass 8)
| Sign | Location | Fix |
|------|----------|-----|
| Hero figure placeholder | `index.html` + `landing.css` | Replace with real product moment |
| Tool card media (6 images) | `index.html` tool-card--feature | Remove media or add real screenshots |
| Testimonial avatars (4 images) | `index.html` testimonial-avatar | Remove or add real photos |
| Philosophy gallery (4 images) | `index.html` gallery-item | Replace with real diagrams |
| Ambient blobs (decorative) | `landing.css` .ambient-blob | Remove |
| Ambient grid (decorative) | `landing.css` .ambient-grid | Remove |

### Motion (Pass 9)
| Sign | Location | Fix |
|------|----------|-----|
| Blob drift (25s infinite) | `landing.css` @keyframes blob-drift | Remove animation |
| Grid drift (60s infinite) | `landing.css` @keyframes grid-drift | Remove animation |
| Mark float (4s infinite) | `landing.css` @keyframes mark-float | Remove animation |
| Pulse dot (2s infinite) | `landing.css` @keyframes pulse-dot | Remove animation |
| Marquee scroll (30s infinite) | `landing.css` @keyframes marquee-scroll | Remove or pause on hover only |
| Testimonial carousel (duplicated cards) | `index.html` lines 458-517 | Remove duplicate cards |
| Hero orb breathing | `index.html` thinking-orb state="breathing" | Remove or set state="idle" |

---

## Design System Strengths (Preserve)

- **Token system**: 4px base spacing, clamp() fluid type, OKLCH-ready palette
- **Font stack**: Satoshi (sans) + Newsreader (editorial serif) + Geist Mono (code)
- **Muted pastel accents**: teal/amber/blue/red/green for semantic tags
- **Glass morphism**: Consistent `--glass-bg`, `--glass-border`, `--glass-blur`
- **Button system**: Primary/secondary/accent/danger/ghost with proper states
- **Focus visible**: Universal `:focus-visible` with teal ring
- **Reduced motion**: Media query disables all animations
- **Dark/light themes**: Complete token flip via `[data-theme]`

---

## Direction

**Product.** A suite of 12 local-first browser tools (stream media, transfer files, compress images, diff text, calculate loans, etc.) that run entirely in the browser — zero servers, zero uploads, works offline.

**Character.** `precise, technical, calm, editorial` — utilitarian minimalism with warm monochrome warmth.

**World.** `terminal, developer tools, command line, spec sheets, technical documentation` — the world of people who read source code.

**Moments.**
1. **The Tool Grid** — the bento grid IS the moment. Each card shows a real tool with real purpose.
2. **The Philosophy Section** — the pinned scroll + gallery shows the *why* with substance.

**Signature.** **Monospace "PRAYOG//" mark** + **muted pastel tag system** (teal/amber/blue/red/green) for tool categories — already in the design system.