---
name: GoneeeeBot New Pool Scout
description: Minimal design tokens for demo assets (title/end cards, captions, README surfaces). Format follows the DESIGN.md convention (google-labs-code/design.md, still alpha) - kept deliberately small. Palette is shared with the CryptoNite 16:9 cards so every surface reads as one identity.
colors:
  background: "#0A1628"
  surface: "#10223C"
  accent: "#38BDF8"
  text: "#FFFFFF"
  muted: "#94A3B8"
  positive: "#22C55E"
  negative: "#EF4444"
  highlight: "#FACC15"
typography:
  family: "One versatile sans across weights (Inter or system sans); tabular-nums for scores, prices, and counts"
  display: "Bold, tight tracking (-0.02em), sentence case"
  bodySizes: "At most 3 steps below display size; nothing under 13px equivalent on screen"
spacing:
  grid: "8px"
  cardPadding: "24px"
rounded:
  card: "12px"
  chip: "999px (interactive controls only)"
motion:
  transitions: "140-240ms ease-out cubic-bezier(0.22, 1, 0.36, 1); honor prefers-reduced-motion"
---

# GoneeeeBot New Pool Scout - design notes

## Overview

Screening with receipts. The visual story is auditability: every score shows its
points, its number, and the exact CoinGecko API field it came from. Surfaces are
dark, quiet, and data-first so the numbers carry the frame. No decorative chrome,
no fake telemetry, no marketing hero on data surfaces.

## Colors

Deep navy background (`#0A1628`) with a slightly lifted surface (`#10223C`) for
cards and dividers. One deliberate accent, sky (`#38BDF8`), for the wordmark,
links, and the single primary action. White text, muted slate (`#94A3B8`) for
secondary labels at WCAG AA contrast or better. Green (`#22C55E`) and red
(`#EF4444`) are semantic only: pass/fail, up/down. Gold (`#FACC15`) is reserved
for the single top highlight per surface (for example the top-scored pool), never
as general decoration.

## Typography

One sans family across weights. Display type is bold with tight tracking and
sentence case; no tracked-out ALL CAPS micro-labels, no eyebrow kickers above
headings. Scores, prices, and counts use tabular numbers so columns align.
Headings lead with the benefit or the finding, not raw specs.

## Layout

Title and end cards: full-bleed navy, centered wordmark at architectural scale,
at most two short supporting lines, one accent rule. Captions: white on navy,
bottom-anchored, never over busy screenshot areas. README surfaces open directly
into content (what it does, hard filters, scoring, setup) with no hero banner.
Group with whitespace and 1px surface dividers, not nested bordered cards.

## Do's and Don'ts

- Do show real screenshots and real numbers only; every number traceable to a run.
- Do end demo surfaces with "Data by CoinGecko API - Not financial advice."
- Don't show the CoinGecko API key, .env contents, bot token, or wallet data in any frame.
- Don't add decorative numbering, LIVE dots, badges, or stat strips.
- Don't introduce new colors per surface; extend this token set instead.
