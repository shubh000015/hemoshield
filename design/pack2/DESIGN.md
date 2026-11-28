---
name: Forensic Precision UI
colors:
  surface: '#131313'
  surface-dim: '#131313'
  surface-bright: '#393939'
  surface-container-lowest: '#0e0e0e'
  surface-container-low: '#1c1b1b'
  surface-container: '#201f1f'
  surface-container-high: '#2a2a2a'
  surface-container-highest: '#353534'
  on-surface: '#e5e2e1'
  on-surface-variant: '#c4c9ac'
  inverse-surface: '#e5e2e1'
  inverse-on-surface: '#313030'
  outline: '#8e9379'
  outline-variant: '#444933'
  surface-tint: '#abd600'
  primary: '#ffffff'
  on-primary: '#283500'
  primary-container: '#c3f400'
  on-primary-container: '#556d00'
  inverse-primary: '#506600'
  secondary: '#9ddf2e'
  on-secondary: '#213600'
  secondary-container: '#83c300'
  on-secondary-container: '#304b00'
  tertiary: '#ffffff'
  on-tertiary: '#2f3038'
  tertiary-container: '#e3e1ec'
  on-tertiary-container: '#63646c'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#c3f400'
  primary-fixed-dim: '#abd600'
  on-primary-fixed: '#161e00'
  on-primary-fixed-variant: '#3c4d00'
  secondary-fixed: '#b2f746'
  secondary-fixed-dim: '#98da27'
  on-secondary-fixed: '#121f00'
  on-secondary-fixed-variant: '#334f00'
  tertiary-fixed: '#e3e1ec'
  tertiary-fixed-dim: '#c6c5cf'
  on-tertiary-fixed: '#1a1b22'
  on-tertiary-fixed-variant: '#46464e'
  background: '#131313'
  on-background: '#e5e2e1'
  surface-variant: '#353534'
typography:
  headline-xl:
    fontFamily: Inter
    fontSize: 40px
    fontWeight: '600'
    lineHeight: 48px
    letterSpacing: -0.02em
  headline-xl-mobile:
    fontFamily: Inter
    fontSize: 30px
    fontWeight: '600'
    lineHeight: 38px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Inter
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-lg-mobile:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '500'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '500'
    lineHeight: 28px
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  label-code-lg:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '500'
    lineHeight: 20px
    letterSpacing: 0.02em
  label-code-md:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
    letterSpacing: 0.04em
  label-code-sm:
    fontFamily: JetBrains Mono
    fontSize: 10px
    fontWeight: '500'
    lineHeight: 14px
    letterSpacing: 0.06em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 1rem
  gutter-mobile: 0.75rem
  margin: 2rem
  margin-mobile: 1rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2.5rem
---

## Brand & Style
This design system defines an ultra-clean, minimalist interface calibrated for high-stakes forensic analysis, biometric processing, and evidentiary intake. The visual posture is clinical, severe, and hyper-focused. It strips away all non-essential decorative styling to minimize cognitive friction and prevent operator fatigue during mission-critical tasks.

The aesthetic fuses precision minimalism with technical utilitarianism:
- Deep obsidian and charcoal foundation planes that allow mission data to emerge with razor-sharp contrast.
- Single-point electric lime energy reserved strictly for active operations, confirmations, biometrics-match alerts, and terminal execution points.
- Absolute geometric discipline: structured spatial intervals, low-profile ghost boundaries, and no decorative skeuomorphism or organic gradients.
- High-contrast, monochromatic hierarchies that give absolute priority to verification metrics, hashes, and timeline markers.

## Colors
The palette is built around pure, deep darkness, surgical grays, and a laser-focused electric lime green accent.

- **Foundations:**
  - Base Plane: `#0a0a0a` (pure deep black canvas).
  - Raised Surface / Card Container: `#121212` (tactical charcoal).
  - Elevated Popovers / Modals / Active Substrates: `#181818` (high-clarity graphite).
- **Accents:**
  - Primary Active (`#ccff00`): Terminal actions, verified biometric matches, and system-live indicators. Never dilute into ambient muddy backdrops; keep it high-voltage, crisp, and stark against pure dark bases.
  - Secondary Status (`#a3e635`): Active scanning states, validated check points, and operational progress markers.
  - Muted Neutral / Structural Boundaries (`#71717a` & `#27272a`): Used for hairline grid separators, low-contrast ghost borders, and secondary metric labels.
- **Data & Text Contrasts:**
  - Primary Readout: `#ffffff` (crisp optical white for names, matching IDs, and primary titles).
  - Secondary Readout: `#a1a1aa` (muted metadata, status legends).
  - Disabled / Terminal Inactive: `#3f3f46`.

## Typography
Typographic governance strictly pairs two type engines without deviation:
1. **Inter:** Deployed across all display headers, structural section titles, instructional body copy, and primary action labels. Set with tight tracking on headlines (`-0.01em` to `-0.02em`) to maintain optical density and authority.
2. **JetBrains Mono:** Reserved exclusively for cryptographic hashes, checksums, GPS coordinates, biometric match percentages, ISO timestamps, and raw telemetry data. 

Rules:
- Never apply serifs under any context.
- Keep numbers strictly tabular via font-feature settings (`tnum`) in JetBrains Mono to avoid horizontal jitter during real-time biometric scanning passes.
- Monospace labels must use uppercase or strict code-case (e.g., `SHA-256`, `MATCH_CONFIRMED: 99.84%`).

## Layout & Spacing
The layout follows a fluid-hybrid density structure optimized for multi-pane technical consoles:
- **Desktop (1440px+):** 12-column dynamic grid with fixed 2rem outer canvas margin and 1rem gutters. Sidebars collapse to icon/code rails; telemetry feeds adhere strictly to structured, modular card units.
- **Tablet / Mobile Breakpoints (1024px, 768px, 480px):** Columns reflow to 8 and 4 columns respectively. Dense spatial stacking preserves high-density data visibility without horizontal scrolling, switching numerical feeds to vertical key-value tuples.
- Spacing rhythm anchors to a 4px/8px standard base. Inner component padding uses dense increments (`space-xs` through `space-md`) to optimize data density per screen area, while structural module isolation employs `space-lg` to `space-xl` for clarity.

## Elevation & Depth
Depth is strictly communicated through planar contrast and precision hairline borders rather than heavy drop shadows:
- **Tonal Layering:** The primary canvas sits at `#0a0a0a`. Primary modules and inspect panels step forward via `#121212`. Floating modals, popovers, and context flyouts reside at `#181818`.
- **Low-Contrast Hairline Outlines:** All panel perimeters, card boundaries, and splitters use a 1px solid border colored `#27272a`. Active/selected modules advance by shifting this 1px border to `#ccff00` or `#a3e635`.
- **Zero Heavy Shadows:** Traditional blurred drop shadows are prohibited to avoid a muddy visual field. In place of shadows, elevated dialogs utilize a 1px border (`#3f3f46`) combined with a backdrop scrim set to `#000000` at 70% opacity.
- **Active Glow (Targeted):** Only critical active match indicators may project a razor-thin, localized neon rim blur (`0 0 12px rgba(204, 255, 0, 0.25)`).

## Shapes
To preserve an engineered, surgical aesthetic, roundedness is restrained:
- Base elements (buttons, text fields, chips, inspection tiles) utilize `roundedness: 1` (0.25rem / 4px).
- Cards, modal containers, and viewport panels utilize `rounded-lg` (0.5rem / 8px).
- Continuous pill shapes and exaggerated circles are forbidden, except for circular biometric sensor viewports (e.g., iris/retina scan rings, facial bounding overlays) and atomic status pips.
- Corner geometry must communicate stability, modularity, and technical exactitude.

## Components

### Primary & Action Buttons
- **Primary CTA:** Background `#ccff00`, text `#0a0a0a` in Inter SemiBold, 0.25rem border-radius. On hover: background `#a3e635`. Active/Press: scale to 0.99. No box-shadows.
- **Secondary / Ghost:** Transparent background, 1px border in `#27272a`, text `#ffffff`. Hover: border `#71717a`, background `#181818`.
- **Destructive / Abort:** Transparent background, 1px border `#ef4444`, text `#ef4444`.

### Input Fields & Search Bars
- Background `#121212`, 1px border `#27272a`, text `#ffffff` in Inter regular.
- Focus state: Border instantly snaps to `#ccff00`, with zero outer glow rings.
- Query/Filter fields include monospace placeholder text (e.g., `SEARCH_BY_HASH: 0x...`).

### Chips & Status Tags
- Height: 24px, radius: 4px.
- Inactive / Neutral: Background `#181818`, 1px border `#27272a`, text `#a1a1aa` in JetBrains Mono 10px uppercase.
- Verified Match / Active: Background `#121212`, 1px border `#ccff00`, text `#ccff00` with a 4px solid `#ccff00` live status indicator pip.

### Forensic Cards & Data Modules
- Background `#121212`, 1px border `#27272a`, padding `space-md`.
- Header sub-bar: 1px divider `#1f1f23` separating title block from payload.
- Key-Value rows: Attribute label in Inter Regular 12px (`#71717a`), value rendered in JetBrains Mono 12px (`#ffffff`).

### Selection Controls (Checkboxes & Radios)
- Square (checkbox: 4px radius) or circular (radio), size: 16px × 16px.
- Unchecked: 1px border `#3f3f46`, background `#0a0a0a`.
- Checked: Background `#ccff00`, check icon/dot `#0a0a0a`.

### Specialized Biometric Modules
- **Telemetry Readout Strip:** Full-width dark strip (`#0a0a0a`) displaying real-time stream FPS, ingestion rate, and UTC ISO-8601 timestamps in JetBrains Mono 10px.
- **Biometric Target Reticle:** Hairline viewport frame (`#27272a`) with 4-corner bracket overlays in `#ccff00` marking biometric acquisition areas.