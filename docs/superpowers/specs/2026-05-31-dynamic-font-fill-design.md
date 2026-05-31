# Dynamic Font Fill — Design Spec

**Date:** 2026-05-31
**Status:** Approved for implementation

---

## Context

OpenLP themes currently use fixed font sizes for all text zones. When text overflows a zone, the renderer paginates (splits to the next slide). There is no way to make the font adapt to the amount of text — the operator must manually tune font sizes per theme and hope they fit every verse.

This spec adds a **dynamic fill** system where each text zone can optionally scale its font to fill the available space, shrink to prevent overflow, or stay within a bounded range — all without the operator having to adjust font sizes per slide.

---

## Scope

Both displays:
- **Main audience display** (WebEngine/Reveal.js — what the congregation sees)
- **Stage display** (Qt widget — what the presenter sees; already has basic auto mode, to be extended)

---

## Four Font Size Modes

Each zone (main and footer) independently chooses one of four modes:

| Mode | Short text | Long text | Existing `size` field becomes |
|------|-----------|-----------|-------------------------------|
| **Fixed** | Stays at set size | Paginates (current behavior) | Exact size (unchanged) |
| **Shrink to fit** | Stays at preferred size | Shrinks until it fits | Max / preferred size |
| **Fill zone** | Grows to fill zone | Shrinks to fit | Ignored (free scaling) |
| **Bounded fill** | Grows up to max | Shrinks down to min floor | Max size (min is a new field) |

**Overflow fallback** (when text overflows even at minimum size):
- Paginate (split to next slide) — same as Fixed mode
- Show a non-blocking warning in the operator view

---

## Theme Data Model

### `theme.json` — new fields under `font.main` and `font.footer`

```json
{
  "font": {
    "main": {
      "size": 40,
      "size_mode": "fixed",
      "size_min": 20
    },
    "footer": {
      "size": 12,
      "size_mode": "fixed",
      "size_min": 8
    }
  }
}
```

- `size_mode`: `"fixed"` | `"shrink"` | `"fill"` | `"bounded"`. Default: `"fixed"`.
- `size_min`: only active in `"bounded"` mode. Default: `20`.
- `size` becomes "max / preferred" in all dynamic modes; unchanged in `"fixed"` mode.
- **Backwards compatibility:** existing themes omit the new fields and default to `"fixed"` — zero behavior change.

### `theme.py`

Add two attributes per zone to the `Theme` class:
- `font_main_size_mode` (str, default `"fixed"`)
- `font_main_size_min` (int, default `20`)
- `font_footer_size_mode` (str, default `"fixed"`)
- `font_footer_size_min` (int, default `8`)

These flow through `export_theme_self_contained()` into the JSON passed to the WebEngine display.

---

## Theme Wizard UI

**File:** `openlp/core/pages/fontselect.py`

Add a mode selector per zone (main and footer sections are already separate). The selector has four buttons/radio options: Fixed, Shrink to fit, Fill zone, Bounded fill.

- The existing font size spinner label changes to "Max size" when any dynamic mode is active.
- A new "Min size" spinner appears only when "Bounded fill" is selected. Hidden otherwise.
- Both spinners remain fully functional in all modes (min is just disabled/hidden when irrelevant).

---

## Data Flow: Python → JS → Python

```
Theme (Python)
  font_main_size_mode = "shrink"
  font_main_size      = 40   ← max/preferred
  font_main_size_min  = 20   ← floor (bounded only)
        ↓  export_theme_self_contained() → JSON to WebEngine

display.js  applyTheme()
  reads mode + min + max, stores on Display._fittingConfig
        ↓  on each setTextSlide()

display.js  fitText()   — uses textFit.js (already included, currently unused)
  "fixed"   → apply font_size directly (no change)
  "shrink"  → textFit(el, { minFontSize: 6,    maxFontSize: size })  ← 6pt absolute floor
  "fill"    → textFit(el, { minFontSize: 6,    maxFontSize: size })  ← same floor, always grows too
  "bounded" → textFit(el, { minFontSize: min,  maxFontSize: size })  ← user-defined floor
        ↓  if content still overflows at min size

JS fires: window.openlp.overflow_at_min_size(zone)
        ↓  window.py catches via JS bridge

Python LiveController shows non-blocking operator warning
```

### JS event bridge

OpenLP uses `QtWebChannel` with a `DisplayWatcher` object registered as `"displayWatcher"`. JS fires events via:

```javascript
window.displayWatcher.dispatchEvent('overflowAtMinSize', zone)
// zone: "main" or "footer"
```

Python registers a listener in `window.py`:

```python
self.display_watcher.register_event_listener('overflowAtMinSize', self.handle_overflow_at_min_size)
```

`handle_overflow_at_min_size` emits a Registry signal (`live_overflow_at_min_size`) that `LiveController` connects to in order to show the warning.

---

## Renderer / Pagination Changes

**File:** `openlp/core/display/render.py`

The renderer uses `_text_fits_on_slide()` / `doesContentFit()` to decide whether to paginate. In dynamic modes, this logic changes:

| Mode | Renderer paginates? | Strategy |
|------|---------------------|----------|
| Fixed | Yes (current) | `doesContentFit()` at fixed size |
| Shrink to fit | Reactively, via JS event | Renderer skips upfront check; JS fires `overflowAtMinSize` if 6pt floor hit |
| Fill zone | Reactively, via JS event | Same — renderer skips upfront check; floor at 6pt |
| Bounded fill | Only at min floor | `doesContentFit()` at min size — paginate if still too long |

The renderer reads `theme.font_main_size_mode` (and footer equivalent) to decide which path to take.

---

## Stage Display Changes

**File:** `openlp/core/ui/stagedisplay.py`  
**File:** `openlp/core/common/settings.py`  
**File:** `openlp/core/ui/stagedisplaytab.py`

The stage display already has a binary-search `_fit_font()` and an `auto` / `fixed` mode toggle. Extend it:

### New setting
```python
'core/stage text size min': 20   # floor for auto mode (new)
```

### `_fit_font()` change
Currently uses a hardcoded `14` px floor. Replace with the configured min size:
```python
def _fit_font(self, text, rect, min_px=14, max_px=None):
    # binary search between min_px and max_px
```

### `_apply_settings()` change
Read `core/stage text size min` and pass it as `min_px` to `_fit_font()`.

### Stage display tab UI
Add a "Minimum font size" spinner next to the existing font size control, visible only when mode is "auto".

---

## Operator Warning

When JS fires `overflow_at_min_size`, the LiveController shows a non-blocking inline warning above the slide navigator:

> ⚠ Slide split: text overflowed minimum font size (20pt). Consider increasing the zone height or minimum size in the theme.

The warning is per-slide — it disappears when the operator navigates away. It does not interrupt playback.

---

## Files to Create / Modify

| File | Change |
|------|--------|
| `openlp/core/lib/json/theme.json` | Add `size_mode` and `size_min` fields under `font.main` and `font.footer` |
| `openlp/core/lib/theme.py` | Add four new attributes with defaults |
| `openlp/core/pages/fontselect.py` | Add mode selector + conditional min size spinner |
| `openlp/core/display/html/display.js` | Add `fitText()` function wiring `textFit.js`; fire overflow event |
| `openlp/core/display/window.py` | Handle `overflow_at_min_size` JS event; emit signal |
| `openlp/core/display/render.py` | Skip/adjust pagination based on mode |
| `openlp/core/ui/stagedisplay.py` | Pass min size to `_fit_font()`; handle bounded mode |
| `openlp/core/common/settings.py` | Add `core/stage text size min` default |
| `openlp/core/ui/stagedisplaytab.py` | Add min size spinner to stage display settings UI |
| `openlp/core/ui/livecontroller.py` | Show/hide overflow warning |

---

## Verification

1. **Create a theme** with mode = "Shrink to fit", max size = 40pt. Load a song with a very long verse. Confirm font shrinks to fit without paginating.
2. **Bounded fill**: set min = 20pt, max = 40pt. Load a short verse — font grows toward 40pt. Load an extremely long verse — font shrinks to 20pt, remaining text paginates, operator warning appears.
3. **Fill zone**: load a two-word slide ("Jesus wept.") — confirm font fills the zone.
4. **Fixed mode (existing theme)**: confirm zero behavior change.
5. **Stage display**: enable auto mode, set min size — confirm font fills the stage zone and stops at the floor.
6. **Run existing tests**: `tests/openlp_core/ui/test_stagedisplay.py` must still pass.
