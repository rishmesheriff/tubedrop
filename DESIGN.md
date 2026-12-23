---
name: TubeDrop Studio Slate
description: A compact Windows media workspace with graphite surfaces and aqua selection.
colors:
  background: "#10181c"
  caption: "#202f34"
  panel: "#19262b"
  bezel: "#33484e"
  field: "#142126"
  preview: "#111c20"
  ink: "#edf5f4"
  muted: "#a9c0c1"
  border: "#69878a"
  accent: "#58d9c4"
  accent-ink: "#102f2a"
  focus: "#9af0e0"
  selected: "#244e4a"
  toolbar: "#293d42"
  progress-track: "#283e43"
  success: "#9be4b8"
  error: "#ffb2a0"
typography:
  wordmark:
    fontFamily: "Segoe UI Semibold"
    fontSize: "19pt"
  dialog-title:
    fontFamily: "Segoe UI Semibold"
    fontSize: "17pt"
  value-title:
    fontFamily: "Segoe UI Semibold"
    fontSize: "13pt"
  section-heading:
    fontFamily: "Segoe UI Semibold"
    fontSize: "12pt"
  body:
    fontFamily: "Segoe UI"
    fontSize: "10pt"
  label:
    fontFamily: "Segoe UI Semibold"
    fontSize: "10pt"
  detail:
    fontFamily: "Segoe UI"
    fontSize: "9pt"
  badge:
    fontFamily: "Segoe UI Semibold"
    fontSize: "9pt"
  timeline-tick:
    fontFamily: "Segoe UI"
    fontSize: "8pt"
rounded:
  control: "6px"
  square: "0px"
spacing:
  half-gap: "4px"
  compact: "6px"
  control-gap: "8px"
  section-gap: "10px"
  column-gap: "12px"
  panel-inset: "14px"
  form-inset: "15px"
  workspace-inset: "22px"
  header-inset: "24px"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.control}"
    padding: "9px 17px"
  button-primary-hover:
    backgroundColor: "#80e6d5"
  button-primary-pressed:
    backgroundColor: "#41bfae"
  button-primary-disabled:
    backgroundColor: "#294247"
    textColor: "#a3bfc1"
  button-secondary:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.control}"
    padding: "7px 14px"
  button-secondary-hover:
    backgroundColor: "#24383d"
  button-secondary-pressed:
    backgroundColor: "#2c4c50"
  button-toolbar:
    backgroundColor: "{colors.toolbar}"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.control}"
    padding: "6px 13px"
  button-toolbar-hover:
    backgroundColor: "#30474b"
  input:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.control}"
    padding: "6px 10px"
  input-disabled:
    backgroundColor: "#19282d"
    textColor: "{colors.muted}"
  combobox:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.control}"
    padding: "6px 10px"
  segment:
    backgroundColor: "{colors.field}"
    textColor: "{colors.muted}"
    typography: "{typography.label}"
    rounded: "{rounded.control}"
    padding: "5px 10px"
  segment-selected:
    backgroundColor: "{colors.selected}"
    textColor: "#d2fff6"
  media-preview:
    backgroundColor: "{colors.preview}"
    rounded: "{rounded.square}"
  timeline:
    backgroundColor: "{colors.field}"
    rounded: "{rounded.square}"
    height: "44px"
  timeline-selection:
    backgroundColor: "{colors.selected}"
    height: "15px"
  progress:
    backgroundColor: "{colors.progress-track}"
    rounded: "{rounded.square}"
    height: "6px"
---

# Design System: TubeDrop Studio Slate

## Overview

**Creative North Star: "Studio Slate"**

TubeDrop has the character of a compact media workstation. Deep graphite surfaces, tinted slate text and matte edges organize the source, time range, output settings and status into a coherent working area. The source thumbnail supplies the visual richness, and aqua identifies actions and meaningful selections.

The workspace accommodates detailed controls and technical readouts in a single window. Familiar Segoe UI type, clear control states and native Windows window chrome make it practical for people sharing the portable app.

**Key Characteristics:**

- Graphite panels and restrained aqua selection.
- A compact two-column workspace with persistent download and status controls.
- Straight-edged structural surfaces and softly rounded interactive controls.
- Legible source, format, clip and progress details.

## Colors

Cool graphite and slate provide the working surfaces, with aqua as the principal accent.

### Primary

- **Studio aqua** (`#58d9c4`) marks the primary action, selected clip edges and handles, source resolution and progress fill.
- **Deep aqua ink** (`#102f2a`) keeps text on primary buttons and selected field text legible.
- **Pale aqua focus** (`#9af0e0`) outlines focused fields and secondary controls.
- **Selected slate** (`#244e4a`) fills the selected mode and time interval, distinguished with aqua outlines.

### Neutral

- **Graphite background** (`#10181c`), **caption slate** (`#202f34`) and **panel slate** (`#19262b`) establish the window, header and working panels.
- **Recessed field** (`#142126`) and **preview well** (`#111c20`) distinguish input and media areas from their containing panels.
- **Bezel** (`#33484e`) outlines panels and divides sections. **Control border** (`#69878a`) gives interactive controls a clearer edge.
- **Toolbar slate** (`#293d42`) fills the sign-in control against the header. **Progress track** (`#283e43`) grounds the progress fill.
- **Porcelain ink** (`#edf5f4`) carries content and controls. **Muted slate text** (`#a9c0c1`) carries supporting labels, guidance and duration ticks.

### Status

- **Completion green** (`#9be4b8`) colors successful completion titles.
- **Error coral** (`#ffb2a0`) colors error titles and range or sign-in validation guidance.

## Typography

Segoe UI is the reading and control family. Segoe UI Semibold establishes headings, labels and important values. Sizes follow the Tk font definitions in points.

### Hierarchy

- Wordmark (19pt Semibold) for the TubeDrop header.
- Dialog title (17pt Semibold) for modal headings.
- Value title (13pt Semibold) for the media title and estimated download size.
- Section heading (12pt Semibold) for Source media, Output settings and Download details.
- Body and labels (10pt regular and Semibold) for fields, buttons, mode selectors and core values.
- Detail and badges (9pt regular and Semibold) for supporting text, technical metadata, duration and percentage readouts.
- Timeline ticks (8pt regular) for the source-time scale.

## Layout

The window opens up to 1180 × 870px, limited by available screen space. The requested minimum is 900 × 700px, limited by the initial size. A full-width header sits above the link panel. The workspace uses 22px horizontal inset and 24px header inset.

Main content uses a 6:5 weighted grid for the media and export panels, with a 12px gutter, a 340px left column minimum and a 350px right column minimum. Panels use recurring 14–15px insets. Paired controls use equal-width columns and an 8px gap. Section separators and supporting controls typically use vertical separations of 6–10px.

The media preview grows vertically with the left panel and uses aspect-preserving image containment. The export form scrolls when its contents exceed available height. The estimate and download action remain anchored at the bottom, with status and progress in a full-width footer.

## Elevation & Depth

The visual system is flat. Graphite canvas, panel slate, recessed fields, preview well and one-pixel tonal boundaries establish depth. Native Windows window and dialog chrome provide the OS-level treatment.

## Shapes

Interactive buttons, entries, comboboxes and mode selectors use 6px corner radii and one-pixel outlines. Structural panels, image wells, dividers, progress tracks and timeline rectangles use square corners. The timeline handles are simple aqua rectangles 6px wide and 21px high.

## Components

### Buttons

Primary buttons have a solid Studio aqua fill and deep aqua ink. Their padding is 17px horizontal and 9px vertical. Hover and keyboard focus brighten the fill (`#80e6d5`), while pressing deepens it (`#41bfae`). Focus adds a light outline. Disabled buttons use a muted slate fill (`#294247`) and subdued light text (`#a3bfc1`).

Secondary buttons use recessed fields, control borders and porcelain ink with 14px horizontal and 7px vertical padding. The toolbar sign-in button uses a slightly brighter fill with 13px horizontal and 6px vertical padding. Hover and pressed states deepen the slate, and keyboard focus uses pale aqua. Disabled secondary and toolbar buttons have muted outlines and text.

### Inputs and comboboxes

Both use 10px horizontal and 6px vertical padding, a recessed fill and the standard control border. Entries have a visible caret, aqua text selection and a pale aqua focus edge. Comboboxes use a small slate down chevron, with aqua and deep aqua ink for the selected option in the dropdown. Disabled fields use `#19282d` and muted slate text. Labels sit immediately above their controls.

### Mode and range selectors

Paired radio controls share equal width and use a 6px radius with 10px horizontal and 5px vertical padding. Inactive choices use muted text on recessed fields. Selected choices use the selected slate fill, `#55bfb1` outline and `#d2fff6` text. Hover changes the inactive fill to `#253a3f`. A pale aqua outline marks keyboard focus, and muted colors communicate disabled selections.

### Media preview

The square preview well contains the analyzed thumbnail at its original aspect ratio. Empty state uses a muted outlined playback glyph. Duration appears in a small graphite-backed Semibold badge at the lower right. Media title, supporting source text and source resolution sit in the caption beneath the preview.

### Clip timeline

The 44px canvas contains a 15px recessed track with a one-pixel bezel. Tick lines divide the known duration into quarters, with the start, midpoint and end timestamps beneath. Selected time is filled with selected slate and outlined in aqua. Drag handles appear in Time range mode, and the two timestamp entries supply precise start and end values. With no known duration, the timeline displays `0:00` and an em dash.

### Download details and status

Download details are laid out in two equal-width columns with muted 9pt labels and 10pt Semibold values. The estimated download size uses a 13pt Semibold value near the bottom action. The full-width status panel pairs a 10pt Semibold title with a 9pt supporting message, a 6px progress track and a right-aligned percentage or Working label. Success and error colors apply to the status title. Recovery, cancellation and file actions appear when relevant to the current state.

### Sign-in dialog

A compact slate dialog uses the shared input, combobox and button styles, 22px horizontal and 18px vertical padding, and a 17pt Semibold heading. Muted guidance explains the selected connection method. Coral validation text stays near the relevant controls. Its primary action reads Use connection, and its secondary browser action reads Open default browser.

## Do's and Don'ts

### Do:

- **Do** reserve Studio aqua for meaningful selection, progress, source resolution and primary actions.
- **Do** use visible control borders (`#69878a`) and pale aqua keyboard focus (`#9af0e0`).
- **Do** preserve the 6px control radius and one-pixel matte panel borders.
- **Do** retain aspect-preserving thumbnails and a readable, resizable timeline.
- **Do** keep the estimate, download action and status available as the settings form scrolls.

### Don't:

- **Don't** apply bright accent fills to decorative regions or inactive controls.
- **Don't** introduce shadows, gradients or translucent panels into the working surfaces.
- **Don't** rely on color alone for selection, disabled state, progress or an error. Preserve the accompanying labels, outlines or status messages.
