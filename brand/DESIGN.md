---
name: "{{BRAND_NAME}}"
description: "{{DESIGN_ONE_LINE}}"
colors:
  primary: "{{COLOR_PRIMARY}}"
  on-primary: "{{COLOR_ON_PRIMARY}}"
  background: "{{COLOR_BACKGROUND}}"
  text: "{{COLOR_TEXT}}"
  muted: "{{COLOR_MUTED}}"
typography:
  headline:
    fontFamily: "{{FONT_HEADLINE}}"
    fontSize: "{{FONT_HEADLINE_SIZE}}"
    fontWeight: "{{FONT_HEADLINE_WEIGHT}}"
  body:
    fontFamily: "{{FONT_BODY}}"
    fontSize: "{{FONT_BODY_SIZE}}"
rounded:
  md: "{{CORNER_RADIUS}}"
spacing:
  md: "{{SPACING_BASE}}"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.md}"
---

# Design: {{BRAND_NAME}}

Uses the open [DESIGN.md format](https://github.com/google-labs-code/design.md). The values above are exact. The text below says how to use them.

## Overview

{{DESIGN_OVERVIEW}}

## Colors

{{COLOR_ROLES}}

## Typography

{{TYPOGRAPHY_ROLES}}

## Layout

{{LAYOUT_RULES}}

## Elevation & Depth

{{ELEVATION_RULES}}

## Shapes

{{SHAPE_RULES}}

## Components

{{COMPONENT_RULES}}

## Do's and Don'ts

{{DESIGN_DOS_AND_DONTS}}

## Assets and rights

- Logo file, clear space and minimum size, or `no logo supplied`: {{LOGO_ASSET_RULES}}
- Font licenses and the fallback when a font is not available: {{FONT_RIGHTS_AND_FALLBACK}}
- Image sources and usage rights: {{IMAGE_ASSET_RULES}}

## Evidence

- Pages read and date checked: {{DESIGN_SOURCES_AND_DATE}}
- Assumptions to confirm: {{DESIGN_ASSUMPTIONS}}

## Visual review

1. **V1 — Traceable choices.** Colors, type and spacing follow the values above. Record intentional exceptions.
2. **V2 — Readable in context.** Inspect the finished file at its real size, including contrast, cropping and overflow.
3. **V3 — Assets used as authorized.** Use supplied logos and images under their stated permissions. Never recreate a missing logo or present a generated image as a real product screenshot.
4. **V4 — Render checked.** Check the finished file, its fonts and any non-Latin characters. A source file alone is not a visual check.
5. **V5 — Claims match the copy.** Labels, charts and captions need the same evidence as prose.
