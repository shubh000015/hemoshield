---
name: Botanical Telemetry
colors:
  surface: '#ffffff'
  surface-dim: '#121410'
  surface-bright: '#383a35'
  surface-container-lowest: '#0d0f0b'
  surface-container-low: '#1a1c18'
  surface-container: '#1e201c'
  surface-container-high: '#292b26'
  surface-container-highest: '#343531'
  on-surface: '#e3e3dc'
  on-surface-variant: '#c6c7bd'
  inverse-surface: '#e3e3dc'
  inverse-on-surface: '#2f312c'
  outline: '#909288'
  outline-variant: '#454840'
  surface-tint: '#bfcaaf'
  primary: '#e5f0d3'
  on-primary: '#2a3320'
  primary-container: '#c9d4b8'
  on-primary-container: '#525c46'
  inverse-primary: '#58624b'
  secondary: '#a5cfc9'
  on-secondary: '#0a3633'
  secondary-container: '#28504c'
  on-secondary-container: '#97c0bb'
  tertiary: '#f6ebce'
  on-tertiary: '#36301d'
  tertiary-container: '#dacfb3'
  on-tertiary-container: '#5f5842'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#dce7ca'
  primary-fixed-dim: '#bfcaaf'
  on-primary-fixed: '#151e0c'
  on-primary-fixed-variant: '#404a35'
  secondary-fixed: '#c0ebe5'
  secondary-fixed-dim: '#a5cfc9'
  on-secondary-fixed: '#00201e'
  on-secondary-fixed-variant: '#254d49'
  tertiary-fixed: '#ede2c5'
  tertiary-fixed-dim: '#d0c6aa'
  on-tertiary-fixed: '#201b09'
  on-tertiary-fixed-variant: '#4d4631'
  background: '#121410'
  on-background: '#e3e3dc'
  surface-variant: '#343531'
  night: '#0f110d'
  paper: '#f0e5c8'
  dots: '#c9d4b8'
  tech: '#7fa8a3'
  muted: '#7f8a6a'
  ink: '#111111'
  line: rgba(17, 17, 17, 0.1)
  verified: '#62c370'
  suspicious: '#e0533c'
  inconclusive: '#e0a93c'
typography:
  display-hero:
    fontFamily: EB Garamond
    fontSize: 56px
    fontWeight: '400'
    lineHeight: 64px
    letterSpacing: -0.02em
  display-hero-mobile:
    fontFamily: EB Garamond
    fontSize: 36px
    fontWeight: '400'
    lineHeight: 44px
    letterSpacing: -0.01em
  headline-lg:
    fontFamily: EB Garamond
    fontSize: 32px
    fontWeight: '400'
    lineHeight: 40px
  headline-md:
    fontFamily: Geist
    fontSize: 24px
    fontWeight: '500'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Geist
    fontSize: 18px
    fontWeight: '500'
    lineHeight: 26px
  body-lg:
    fontFamily: Geist
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Geist
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Geist
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 18px
  label-mono:
    fontFamily: JetBrains Mono
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 18px
    letterSpacing: 0.02em
  label-mono-sm:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: '400'
    lineHeight: 14px
    letterSpacing: 0.04em
  telemetry-data:
    fontFamily: JetBrains Mono
    fontSize: 10px
    fontWeight: '500'
    lineHeight: 12px
    letterSpacing: 0.06em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 1.5rem
  gutter-sm: 1rem
  margin: 2.5rem
  margin-mobile: 1.25rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2.5rem
  space-2xl: 4rem
---

# Noa Ellsworth: a botanist made of 66,000 dots / HemoShield Design System
Build a single-page, full-screen portfolio hero: a dark moss-black room where the head-and-shoulders bust of a fictional botanist, Noa Ellsworth, is drawn entirely from about 66,000 soft glowing dots in WebGL (three.js). Her hair is gathered into a loose bun with a small sprig of leaves tucked into its right side, a few wavy strands hang beside her cheeks and neck, she wears a linen shirt with an open pointed collar, and across her eyes sits a single wraparound visor, also made of dots, with a faint sage-tinted lens. Her face is smooth and featureless, like a clay sculpture: the likeness lives in the silhouette, the hair, the leaves and the visor, never in eyes or a mouth.

## Color Tokens & Foundations
- `--color-night`: #0f110d (Page background and the WebGL clear colour)
- `--color-paper`: #f0e5c8 (Cream: logo, name, loader text and ring dots, shine highlight)
- `--color-dots`: #c9d4b8 (Soft moss-green ink of bust dots, biometric markers, dust)
- `--color-tech`: #7fa8a3 (Sage-teal: glint color, lens tint, signal processing highlight, active rPPG trace)
- `--color-muted`: #7f8a6a (Tagline, secondary indicators, telemetry metadata)
- `--color-surface`: #ffffff (Card / pill surface)
- `--color-ink`: #111111 (High contrast text on light pill)
- `--color-line`: rgba(17, 17, 17, 0.1) (Hairline ring border)
- Biometric & Forensic status accents:
  - `--color-verified`: #62c370 (Verified Live pulse indicator)
  - `--color-suspicious`: #e0533c (Suspicious replay / deepfake warning)
  - `--color-inconclusive`: #e0a93c (Inconclusive / low signal quality)

## Typography
- Sans: Geist, ui-sans-serif, system-ui, sans-serif
- Mono: Geist Mono, ui-monospace, SFMono-Regular, Menlo, monospace
- Serif / Monogram: Instrument Serif, Georgia, serif

## Visual Language & Motion Rules
- Atmosphere: Dark moss-black room, microscopic film grain overlay, calm biometric scan aesthetic.
- Moving human point-cloud / mesh aesthetic for hero, transitioning into precision digital forensics scanning and physiological telemetry on /verify.
