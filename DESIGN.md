---
name: Nemotron AI Studio
description: Premium technical AI developer platform interface.
colors:
  primary: "#76b900"
  base-bg: "#0e0e0f"
  surface: "#141415"
  surface-2: "#1a1a1c"
  surface-3: "#202022"
  border: "#2a2a2d"
  text-primary: "#e8e8ea"
  text-secondary: "#9b9ba4"
  text-muted: "#5a5a64"
typography:
  body:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    fontSize: "13px"
    lineHeight: "1.5"
  mono:
    fontFamily: "'JetBrains Mono', 'Fira Code', monospace"
    fontSize: "12px"
rounded:
  xs: "2px"
  sm: "4px"
  md: "6px"
  lg: "8px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "24px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "#0e0e0f"
    rounded: "{rounded.sm}"
    padding: "7px 16px"
  button-secondary:
    backgroundColor: "{colors.surface-2}"
    textColor: "{colors.text-secondary}"
    rounded: "{rounded.sm}"
    padding: "7px 16px"
  input-field:
    backgroundColor: "{colors.surface-2}"
    textColor: "{colors.text-primary}"
    rounded: "{rounded.md}"
    padding: "11px 14px"
---

# Design System: Nemotron AI Studio

## Overview

**Creative North Star: "The Hardware Console"**

Nemotron AI Studio is designed as a serious developer workspace. The interface adopts a terminal/editor aesthetic that recedes entirely so that the model's technical outputs, code, and agent plans lead. The design rejects consumer-oriented AI paradigms—such as playful gradients, excessive rounded cards, glows, and glassmorphism—in favor of a high-density, precise, and flat panel-based grid. 

**Key Characteristics:**
- **Receding Chrome:** Near-black background base with hairline division lines.
- **Sparse Accents:** Restrained use of NVIDIA green (#76b900) exclusively for state, key actions, and active indicators.
- **Typographic Density:** A combination of clean system-ui fonts and JetBrains Mono for a professional, code-centric hierarchy.
- **Keyboard-Ready Layout:** Form layout and inputs optimized for fast, terminal-like interactions.

## Colors

The color palette is dark-first, functional, and highly restrained, reflecting a physical hardware console's minimal emit colors.

### Primary
- **NVIDIA Green** (#76b900): Used for active highlights, model badges, primary buttons, and critical states. It represents the hardware layer and computational ready-state.

### Neutral
- **Base Ground** (#0e0e0f): The master background canvas.
- **Panel Surface** (#141415): Secondary background for sidebars and headers.
- **Component Ground** (#1a1a1c): Input backgrounds, tertiary borders, and panel-section containers.
- **Highlight Ground** (#202022): Hover state ground and active list elements.
- **Primary Text** (#e8e8ea): Code text, titles, and main chat bubbles.
- **Secondary Text** (#9b9ba4): Labels, summaries, and system notes.
- **Muted Text** (#5a5a64): Placeholder texts, timestamp info, and inactive statuses.

### Named Rules
**The Single-Accent Rule.** NVIDIA green is the single color accent allowed. It must cover no more than 5% of any viewport. If it draws the eye, it must point to an interactive affordance or status marker.

## Typography

**UI Font:** System UI Stack (`-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif`)
**Code/Data Font:** `JetBrains Mono`

The typography system values legibility and density over whitespace. Monospace is used strictly for logs, code fragments, status readouts, and metrics.

### Hierarchy
- **Title / Welcome Heading** (semi-bold, 26px, line-height 1.2, letter-spacing -0.03em): Workspace onboarding titles.
- **Section Label** (semi-bold, 10px, line-height 1.4, letter-spacing 0.08em, uppercase): Sidebar group tags and control labels.
- **Body Text** (regular, 13.5px, line-height 1.75): Chat message text, system descriptions, and document text.
- **Code / Mono** (regular, 12px, line-height 1.6): Block and inline code presentations.

## Layout

Layout structure is structured as a series of flush, interlocking panels split by 1px borders.
- **Sidebar Width:** 240px.
- **Side Panel Width:** 300px.
- **Chat Max Width:** 720px.
- **Margins:** Tight margins (8px to 16px) for tools; generous layout canvas padding (24px to 28px) for readable code columns.

## Elevation & Depth

Nemotron AI Studio does not use soft floating shadows. Depth is communicated strictly through hairline boundaries and tonal shifts.

### Named Rules
**The Flat Panel Rule.** All panel interfaces are co-planar. Shadows are only used for transient overlays, such as dropdown menus or system modals, to guarantee visual hierarchy.

## Shapes

The Console aesthetic is characterized by sharp corners, straight lines, and precise hairline boundaries.
- **Borders:** Constant 1px thickness using (#2a2a2d).
- **Corner Radii:** Compact radii (var(--r-xs) = 2px, var(--r-sm) = 4px, var(--r-md) = 6px) to maintain a structural, system-like appearance. Rounded corners above 8px are banned.

## Components

### Buttons
- **Shape:** Compact radius (4px).
- **Primary:** NVIDIA Green background, near-black text, bold weight.
- **Secondary:** Surface-2 background, border (1px solid var(--c-border)), secondary text.

### Inputs
- **Shape:** Compact radius (6px).
- **Structure:** Surface-2 background, input border (1px solid var(--c-border)), focus border (1px solid var(--c-accent)).

### Cards / Containers
- **Border:** 1px solid (#2a2a2d) or (#252528) for code. No background fills other than (#141415) or (#111113).

## Do's and Don'ts

### Do:
- **Do** wrap all code segments in syntax-highlighted containers with explicit language tags.
- **Do** preserve vertical alignment in file hierarchies and markdown tables using tabular numbers.
- **Do** highlight active interactive paths using green accent dots or subtle tint overlays.

### Don't:
- **Don't** use decorative purple, blue, or pink gradient washes in backgrounds or buttons.
- **Don't** use emojis in titles, headers, status listings, or navigation items. Use clean vector SVGs instead.
- **Don't** center body content or paragraphs. Keep everything left-aligned to mirror code document structures.
