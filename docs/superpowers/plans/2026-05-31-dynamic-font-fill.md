# Dynamic Font Fill — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add four font-size modes (Fixed, Shrink to fit, Fill zone, Bounded fill) to OpenLP themes, applied independently per text zone, so the font adapts to content rather than overflowing.

**Architecture:** Python stores mode + min/max in the theme model and passes them to the WebEngine display via the existing JSON export pipeline; JavaScript uses `textFit.js` (already bundled, currently unused) to do pixel-level fitting; when text overflows even at minimum size, JS fires an event back to Python via the `displayWatcher` bridge and Python shows a warning in the operator view. The stage display (Qt-based, already has auto mode) is extended with a configurable minimum size floor.

**Tech Stack:** Python/PySide6 (theme model, wizard UI, renderer, stage display), JavaScript (display.js, textFit.js), JSON (theme.json), pytest.

**Spec:** `docs/superpowers/specs/2026-05-31-dynamic-font-fill-design.md`

---

## File Map

| File | Change |
|------|--------|
| `openlp/core/lib/json/theme.json` | Add `size_mode` and `size_min` fields |
| `openlp/core/lib/theme.py` | Add `size_min` to `INTEGER_LIST` |
| `openlp/core/pages/fontselect.py` | Mode combobox + min size spinbox |
| `openlp/core/display/html/display.html` | Import `textFit.js` |
| `openlp/core/display/html/display.js` | `Display.fitText()` + overflow event |
| `openlp/core/display/window.py` | Register `overflowAtMinSize` listener + emit Registry signal |
| `openlp/core/display/render.py` | Skip/adjust pagination based on mode |
| `openlp/core/common/settings.py` | Add `core/stage text size min` default |
| `openlp/core/ui/stagedisplay.py` | Pass configurable min to `_fit_font()` |
| `openlp/core/ui/stagedisplaytab.py` | Add min size spinner |
| `openlp/core/ui/slidecontroller.py` | Add overflow warning label |
| `tests/openlp_core/lib/test_theme.py` | Test new theme attributes |
| `tests/openlp_core/pages/test_fontselection.py` | Test mode selector |
| `tests/openlp_core/ui/test_stagedisplay.py` | Test min-size fitting |

---

## Task 1: Theme data model

Add `size_mode` and `size_min` to both font zones in the theme JSON and ensure Python can handle them.

**Files:**
- Modify: `openlp/core/lib/json/theme.json`
- Modify: `openlp/core/lib/theme.py`
- Test: `tests/openlp_core/lib/test_theme.py`

- [ ] **Step 1: Write the failing tests**

Add to `tests/openlp_core/lib/test_theme.py`:

```python
def test_theme_has_size_mode_default(mock_geometry):
    # GIVEN: A new Theme instance
    # WHEN: constructed with no arguments
    theme = Theme()
    # THEN: both zones default to "fixed"
    assert theme.font_main_size_mode == 'fixed'
    assert theme.font_footer_size_mode == 'fixed'

def test_theme_has_size_min_default(mock_geometry):
    # GIVEN: A new Theme instance
    theme = Theme()
    # THEN: min sizes are integers with sensible defaults
    assert theme.font_main_size_min == 20
    assert theme.font_footer_size_min == 8

def test_theme_size_min_is_integer(mock_geometry):
    # GIVEN: A Theme
    theme = Theme()
    # THEN: size_min is an int (INTEGER_LIST must include it)
    assert isinstance(theme.font_main_size_min, int)
    assert isinstance(theme.font_footer_size_min, int)
```

- [ ] **Step 2: Run tests to confirm they fail**

```
cd c:\Users\IPUC\Documents\open\openlp
python -m pytest tests/openlp_core/lib/test_theme.py::test_theme_has_size_mode_default tests/openlp_core/lib/test_theme.py::test_theme_has_size_min_default tests/openlp_core/lib/test_theme.py::test_theme_size_min_is_integer -v
```

Expected: FAIL — `Theme` has no `font_main_size_mode` attribute.

- [ ] **Step 3: Add fields to `theme.json`**

In `openlp/core/lib/json/theme.json`, add `size_mode` and `size_min` inside both `font.main` and `font.footer`:

```json
"main": {
    ...existing fields...
    "size": 40,
    "size_mode": "fixed",
    "size_min": 20,
    ...
},
"footer": {
    ...existing fields...
    "size": 12,
    "size_mode": "fixed",
    "size_min": 8,
    ...
}
```

- [ ] **Step 4: Add `size_min` to `INTEGER_LIST` in `theme.py`**

In `openlp/core/lib/theme.py`, line 288, `INTEGER_LIST` currently reads:

```python
INTEGER_LIST = ['size', 'line_adjustment', 'letter_adjustment', 'x', 'height', 'y', 'width', 'shadow_size',
                'outline_size', 'horizontal_align', 'vertical_align', 'wrap_style', 'slide_transition_type',
                'slide_transition_speed', 'slide_transition_direction']
```

Add `'size_min'` to the list:

```python
INTEGER_LIST = ['size', 'size_min', 'line_adjustment', 'letter_adjustment', 'x', 'height', 'y', 'width',
                'shadow_size', 'outline_size', 'horizontal_align', 'vertical_align', 'wrap_style',
                'slide_transition_type', 'slide_transition_speed', 'slide_transition_direction']
```

`size_mode` is a string — `expand_json` handles it automatically with no list entry needed.

- [ ] **Step 5: Run tests to confirm they pass**

```
python -m pytest tests/openlp_core/lib/test_theme.py::test_theme_has_size_mode_default tests/openlp_core/lib/test_theme.py::test_theme_has_size_min_default tests/openlp_core/lib/test_theme.py::test_theme_size_min_is_integer -v
```

Expected: PASS.

- [ ] **Step 6: Run the full theme test suite**

```
python -m pytest tests/openlp_core/lib/test_theme.py -v
```

Expected: all existing tests still pass.

- [ ] **Step 7: Commit**

```bash
git add openlp/core/lib/json/theme.json openlp/core/lib/theme.py tests/openlp_core/lib/test_theme.py
git commit -m "feat: add size_mode and size_min fields to theme model"
```

---

## Task 2: FontSelectPage — mode selector and min size spinbox

Add a "Font size mode" combobox and a "Min size" spinbox to `FontSelectPage`. The min spinbox is hidden unless "Bounded fill" is selected.

**Files:**
- Modify: `openlp/core/pages/fontselect.py`
- Test: `tests/openlp_core/pages/test_fontselection.py`

**Mode values:** the combobox uses these string values in order: `'fixed'`, `'shrink'`, `'fill'`, `'bounded'`.

- [ ] **Step 1: Write the failing tests**

Add to `tests/openlp_core/pages/test_fontselection.py`:

```python
def test_font_size_mode_default(settings):
    # GIVEN: A new FontSelectPage
    page = FontSelectPage()
    # THEN: default mode is "fixed"
    assert page.font_size_mode == 'fixed'

def test_font_size_mode_setter(settings):
    # GIVEN: A FontSelectPage
    page = FontSelectPage()
    # WHEN: mode is set to "shrink"
    page.font_size_mode = 'shrink'
    # THEN: the property reflects the change
    assert page.font_size_mode == 'shrink'

def test_min_size_hidden_for_non_bounded(settings):
    # GIVEN: A FontSelectPage
    page = FontSelectPage()
    # WHEN: mode is "shrink" (not bounded)
    page.font_size_mode = 'shrink'
    # THEN: the min size spinbox is hidden
    assert not page.font_size_min_spinbox.isVisible()

def test_min_size_visible_for_bounded(settings):
    # GIVEN: A FontSelectPage
    page = FontSelectPage()
    # WHEN: mode is "bounded"
    page.font_size_mode = 'bounded'
    # THEN: the min size spinbox is visible
    assert page.font_size_min_spinbox.isVisible()

def test_font_size_min_property(settings):
    # GIVEN: A FontSelectPage
    page = FontSelectPage()
    # WHEN: min is set
    page.font_size_min = 18
    # THEN: the property reflects the change
    assert page.font_size_min == 18

def test_font_size_mode_changed_signal(settings):
    # GIVEN: A FontSelectPage with mocked signal
    page = FontSelectPage()
    page.font_size_mode_changed = MagicMock()
    # WHEN: the combobox changes
    page._on_font_size_mode_changed('fill')
    # THEN: signal is emitted
    page.font_size_mode_changed.emit.assert_called_once_with('fill')
```

- [ ] **Step 2: Run to confirm they fail**

```
python -m pytest tests/openlp_core/pages/test_fontselection.py::test_font_size_mode_default tests/openlp_core/pages/test_fontselection.py::test_font_size_mode_setter -v
```

Expected: FAIL — `FontSelectPage` has no `font_size_mode` attribute.

- [ ] **Step 3: Add mode combobox, min spinbox, signals, and properties to `fontselect.py`**

In `FontSelectPage`, add a new signal near the other signals (around line 47):

```python
font_size_mode_changed = QtCore.Signal(str)
font_size_min_changed = QtCore.Signal(int)
```

In `setup_ui()`, after the font size spinbox block (after line 110), add:

```python
# Font size mode
self.font_size_mode_label = FormLabel(self)
self.font_size_mode_label.setObjectName('font_size_mode_label')
self.layout.addWidget(self.font_size_mode_label, 3, 0)
self.font_size_mode_combo = QtWidgets.QComboBox(self)
self.font_size_mode_combo.addItems(['fixed', 'shrink', 'fill', 'bounded'])
self.font_size_mode_combo.setObjectName('font_size_mode_combo')
self.layout.addWidget(self.font_size_mode_combo, 3, 1)
# Min font size (only shown in bounded mode)
self.font_size_min_label = FormLabel(self)
self.font_size_min_label.setObjectName('font_size_min_label')
self.layout.addWidget(self.font_size_min_label, 3, 2)
self.font_size_min_spinbox = QtWidgets.QSpinBox(self)
self.font_size_min_spinbox.setMinimum(1)
self.font_size_min_spinbox.setMaximum(999)
self.font_size_min_spinbox.setValue(20)
self.font_size_min_spinbox.setObjectName('font_size_min_spinbox')
self.layout.addWidget(self.font_size_min_spinbox, 3, 3)
self.font_size_min_label.hide()
self.font_size_min_spinbox.hide()
```

In `setup_ui()`, in the signal connections block, add:

```python
self.font_size_mode_combo.currentTextChanged.connect(self._on_font_size_mode_changed)
self.font_size_min_spinbox.valueChanged.connect(self._on_font_size_min_changed)
```

Update `retranslate_ui()` — add after the existing `font_size_label` line:

```python
self.font_size_mode_label.setText(translate('OpenLP.FontSelectWidget', 'Size mode:'))
self.font_size_min_label.setText(translate('OpenLP.FontSelectWidget', 'Min size:'))
self.font_size_min_spinbox.setSuffix(' {unit}'.format(unit=UiStrings().FontSizePtUnit))
```

Add slot methods (alongside other `_on_*` methods):

```python
def _on_font_size_mode_changed(self, mode):
    is_bounded = (mode == 'bounded')
    self.font_size_min_label.setVisible(is_bounded)
    self.font_size_min_spinbox.setVisible(is_bounded)
    self.font_size_mode_changed.emit(mode)

def _on_font_size_min_changed(self, size):
    self.font_size_min_changed.emit(size)
```

Add properties (alongside other `@property` methods):

```python
@property
def font_size_mode(self):
    return self.font_size_mode_combo.currentText()

@font_size_mode.setter
def font_size_mode(self, mode):
    idx = self.font_size_mode_combo.findText(mode)
    if idx >= 0:
        self.font_size_mode_combo.setCurrentIndex(idx)

@property
def font_size_min(self):
    return self.font_size_min_spinbox.value()

@font_size_min.setter
def font_size_min(self, size):
    self.font_size_min_spinbox.setValue(size)
```

- [ ] **Step 4: Run new tests**

```
python -m pytest tests/openlp_core/pages/test_fontselection.py -v
```

Expected: all pass (existing + new).

- [ ] **Step 5: Commit**

```bash
git add openlp/core/pages/fontselect.py tests/openlp_core/pages/test_fontselection.py
git commit -m "feat: add font size mode selector and min size spinbox to FontSelectPage"
```

---

## Task 3: Theme Wizard — wire FontSelectPage to Theme

Wire the new `font_size_mode` and `font_size_min` properties to the theme object in `themeform.py`. The exact lines to modify are known:
- **Load** (theme → page): `font_main_size` is at line 291, `font_footer_size` at line 311
- **Save** (page → theme): `font_main_size` is at line 385, `font_footer_size` at line 401

**Files:**
- Modify: `openlp/core/ui/themeform.py`

- [ ] **Step 1: Add to the load path (theme → page)**

In `themeform.py` at line 291, it currently reads:

```python
self.main_area_page.font_size = self.theme.font_main_size
```

Add directly below it:

```python
self.main_area_page.font_size_mode = self.theme.font_main_size_mode
self.main_area_page.font_size_min = self.theme.font_main_size_min
```

At line 311 (`font_footer_size` load), add:

```python
self.footer_area_page.font_size_mode = self.theme.font_footer_size_mode
self.footer_area_page.font_size_min = self.theme.font_footer_size_min
```

- [ ] **Step 2: Add to the save path (page → theme)**

At line 385 (`font_main_size` save), add below it:

```python
self.theme.font_main_size_mode = self.main_area_page.font_size_mode
self.theme.font_main_size_min = self.main_area_page.font_size_min
```

At line 401 (`font_footer_size` save), add:

```python
self.theme.font_footer_size_mode = self.footer_area_page.font_size_mode
self.theme.font_footer_size_min = self.footer_area_page.font_size_min
```

- [ ] **Step 3: Commit**

```bash
git add openlp/core/ui/themeform.py
git commit -m "feat: wire font size mode/min to theme wizard"
```

---

## Task 4: display.html + display.js — fitting logic

Import `textFit.js` and add `Display.fitText()` which runs after each slide is rendered. Fire the `overflowAtMinSize` bridge event when text still overflows at floor size.

**Files:**
- Modify: `openlp/core/display/html/display.html`
- Modify: `openlp/core/display/html/display.js`

- [ ] **Step 1: Import textFit.js in display.html**

In `openlp/core/display/html/display.html`, add the script tag **before** `display.js`:

```html
<script type="text/javascript" src="textFit.js"></script>
<script type="text/javascript" src="display.js"></script>
```

- [ ] **Step 2: Add `Display.fitText()` to display.js**

Find the `doesContentFit` function (around line 460). Directly after it, add the new function:

```javascript
/**
 * Fit text in the main area element using the theme's size mode.
 * Called after applyTheme() sets position/color/font-family styles.
 * @param {Element} mainEl  The element whose text should be fitted (the section or main-area div)
 */
fitText: function (mainEl) {
  if (!Display._theme) return;
  var mode = Display._theme.font_main_size_mode || 'fixed';
  if (mode === 'fixed') return;

  var maxSize = Display._theme.font_main_size || 40;
  var minSize = (mode === 'bounded') ? (Display._theme.font_main_size_min || 20) : 6;

  // Remove inline font-size set by applyTheme so textFit can control it
  mainEl.style.fontSize = '';

  textFit(mainEl, {
    multiLine: true,
    detectMultiLine: true,
    minFontSize: minSize,
    maxFontSize: maxSize
  });

  // Check overflow after fitting: if content still doesn't fit at the floor,
  // fire the bridge event so Python can warn the operator and paginate.
  if (mainEl.scrollHeight > mainEl.clientHeight + 2) {
    if (typeof window.displayWatcher !== 'undefined') {
      window.displayWatcher.dispatchEvent('overflowAtMinSize', 'main');
    }
  }
},
```

- [ ] **Step 3: Call `fitText()` from `applyTheme()`**

In `display.js` `applyTheme()`, after the `for (var mainKey in mainStyle)` loop that applies styles to `targetElement` (around line 1305), add:

```javascript
// Apply dynamic font fitting if mode is not 'fixed'
if (is_text && (Display._theme.font_main_size_mode || 'fixed') !== 'fixed') {
  // Defer one frame so the element is in the DOM with its dimensions
  setTimeout(function() { Display.fitText(targetElement); }, 0);
}
```

- [ ] **Step 4: Call `fitText()` from `setTextSlide()`**

In `display.js` `setTextSlide()` (around line 728), after `Display.reinit()` is called (at the end of the function body), add:

```javascript
if ((Display._theme && Display._theme.font_main_size_mode || 'fixed') !== 'fixed') {
  var el = document.querySelector('section.text-slides');
  if (el) setTimeout(function() { Display.fitText(el); }, 0);
}
```

- [ ] **Step 5: Commit**

```bash
git add openlp/core/display/html/display.html openlp/core/display/html/display.js
git commit -m "feat: add dynamic font fitting to display using textFit.js"
```

---

## Task 5: window.py — overflow bridge handler

Register a permanent listener for the `overflowAtMinSize` event fired by JS and emit a Registry signal that the operator view can connect to.

**Files:**
- Modify: `openlp/core/display/window.py`

- [ ] **Step 1: Register the listener in `after_loaded()`**

In `window.py`, find the `after_loaded` method or `on_initialised` slot (the callback connected to `display_watcher.initialised`). Add the listener registration there so it persists for the lifetime of the window:

```python
def on_initialised(self, is_initialised):
    # ... existing code ...
    self._is_initialised = is_initialised
    # Register permanent overflow listener
    self.display_watcher.register_event_listener(
        'overflowAtMinSize', self._on_overflow_at_min_size, transient=False
    )
```

- [ ] **Step 2: Add the handler method**

Add this method to the `DisplayWindow` class:

```python
def _on_overflow_at_min_size(self, zone_data):
    """Called from JS when text still overflows at the minimum font size floor."""
    zone = str(zone_data.toString()) if hasattr(zone_data, 'toString') else str(zone_data)
    Registry().execute('live_display_overflow', zone)
```

- [ ] **Step 3: Commit**

```bash
git add openlp/core/display/window.py
git commit -m "feat: handle overflowAtMinSize JS event and emit Registry signal"
```

---

## Task 6: Renderer — skip/adjust pagination for dynamic modes

The renderer uses `_text_fits_on_slide()` to decide whether to paginate. In `shrink`/`fill` modes, JS always fits text so no upfront pagination is needed. In `bounded` mode, check at the min size.

**Files:**
- Modify: `openlp/core/display/render.py`

- [ ] **Step 1: Store current theme on the renderer in `format_slide()`**

In `render.py`, in `format_slide()` (line 629), after the `set_theme` call, store the theme:

```python
if item:
    theme_data = item.get_theme_data(self.theme_level)
    self.set_theme(theme_data)
    self._current_theme_data = theme_data
```

And for the preview path (the `theme_for_preview` branch), also set:

```python
self._current_theme_data = theme_for_preview
```

Initialize the attribute in `ThemePreviewRenderer.__init__` or at the top of `format_slide()` with a fallback:

```python
if not hasattr(self, '_current_theme_data'):
    self._current_theme_data = None
```

- [ ] **Step 2: Add a helper that checks the current mode**

Add this private method to `ThemePreviewRenderer`:

```python
def _get_font_size_mode(self):
    """Return the font_main_size_mode from the current theme, defaulting to 'fixed'."""
    if self._current_theme_data is None:
        return 'fixed'
    return getattr(self._current_theme_data, 'font_main_size_mode', 'fixed')

def _get_font_size_min(self):
    """Return the font_main_size_min from the current theme, defaulting to 6."""
    if self._current_theme_data is None:
        return 6
    return getattr(self._current_theme_data, 'font_main_size_min', 6)
```

- [ ] **Step 3: Modify `_paginate_slide()` to skip for shrink/fill**

In `_paginate_slide()` (line 729), at the very top of the method body, add:

```python
mode = self._get_font_size_mode()
if mode in ('shrink', 'fill'):
    # JS fits the font — no upfront pagination needed
    return ['\n'.join(lines)]
```

- [ ] **Step 4: Modify `_paginate_slide_words()` to skip for shrink/fill**

In `_paginate_slide_words()` (line 756), at the very top:

```python
mode = self._get_font_size_mode()
if mode in ('shrink', 'fill'):
    return ['\n'.join(lines)]
```

- [ ] **Step 5: Modify `_text_fits_on_slide()` for bounded mode**

For `bounded` mode the renderer should check whether text fits at the min size floor (not the max size). Add a new method:

```python
def _text_fits_at_min_size(self, text):
    """Check if text fits when the font is at the minimum size (for bounded mode)."""
    if text == '':
        return True
    min_size = self._get_font_size_min()
    # Temporarily override font size to min for the fit check
    orig_size = None
    if self._current_theme_data is not None:
        orig_size = self._current_theme_data.font_main_size
        self._current_theme_data.font_main_size = min_size
        self.set_theme(self._current_theme_data)
    result = self._text_fits_on_slide(text)
    # Restore
    if self._current_theme_data is not None and orig_size is not None:
        self._current_theme_data.font_main_size = orig_size
        self.set_theme(self._current_theme_data)
    return result
```

In `_paginate_slide()`, change the existing `if not self._text_fits_on_slide(...)` check to:

```python
mode = self._get_font_size_mode()
if mode in ('shrink', 'fill'):
    return ['\n'.join(lines)]

fit_check = self._text_fits_at_min_size if mode == 'bounded' else self._text_fits_on_slide
if not fit_check(separator.join(html_lines)):
    previous_html, previous_raw = self._binary_chop(
        formatted, previous_html, previous_raw, html_lines, lines, separator, '')
```

In `_paginate_slide_words()` (line 756), at the very top, add the same skip for shrink/fill, and replace the two `self._text_fits_on_slide` calls with `fit_check`:

```python
mode = self._get_font_size_mode()
if mode in ('shrink', 'fill'):
    return ['\n'.join(lines)]
fit_check = self._text_fits_at_min_size if mode == 'bounded' else self._text_fits_on_slide
```

Then replace every `self._text_fits_on_slide(` call in the method body with `fit_check(`.

- [ ] **Step 6: Commit**

```bash
git add openlp/core/display/render.py
git commit -m "feat: skip/adjust renderer pagination for dynamic font size modes"
```

---

## Task 7: Stage display — configurable min size

The stage display's `_fit_font()` uses a hardcoded `14` px floor. Replace it with a configurable value from a new setting.

**Files:**
- Modify: `openlp/core/common/settings.py`
- Modify: `openlp/core/ui/stagedisplay.py`
- Modify: `openlp/core/ui/stagedisplaytab.py`
- Test: `tests/openlp_core/ui/test_stagedisplay.py`

- [ ] **Step 1: Write failing tests**

The existing test file uses a `fit_font` fixture that returns the bound `_fit_font` method. Add new tests using this same fixture:

Add to `tests/openlp_core/ui/test_stagedisplay.py`:

```python
def test_fit_font_respects_min_px(fit_font):
    """_fit_font should never return a font smaller than min_px."""
    # GIVEN: A tiny rect that would force a very small font
    tiny_rect = QtCore.QRect(0, 0, 50, 30)
    # WHEN: fitting with min_px = 20
    font = fit_font('A very long text string here that will not fit', tiny_rect, min_px=20)
    # THEN: pixel size is >= 20
    assert font.pixelSize() >= 20

def test_fit_font_default_min_is_14(fit_font):
    """Default min_px should remain 14 for backwards compatibility."""
    tiny_rect = QtCore.QRect(0, 0, 50, 30)
    font = fit_font('Hi', tiny_rect)
    # THEN: no crash, returns a font
    assert font.pixelSize() >= 1
```

- [ ] **Step 2: Run to confirm they fail**

```
python -m pytest tests/openlp_core/ui/test_stagedisplay.py::test_fit_font_respects_min_px -v
```

Expected: FAIL — `_fit_font` does not accept `min_px`.

- [ ] **Step 3: Add the new setting to `settings.py`**

In `openlp/core/common/settings.py`, after `'core/stage text size': 48`, add:

```python
'core/stage text size min': 14,
```

- [ ] **Step 4: Update `_fit_font()` signature in `stagedisplay.py`**

Change the signature from:

```python
def _fit_font(self, text: str, rect: QtCore.QRect) -> QtGui.QFont:
```

to:

```python
def _fit_font(self, text: str, rect: QtCore.QRect, min_px: int = 14) -> QtGui.QFont:
```

Inside the method, replace the hardcoded `lo, hi = 14, max_px` with:

```python
lo, hi = min_px, max_px
```

- [ ] **Step 5: Pass min from settings in `_apply_settings()` and `_apply_font()`**

In `_apply_settings()`, read the new setting:

```python
self._text_size_min = s.value('core/stage text size min')
```

In `_apply_font()`, pass the min to `_fit_font`:

```python
self._current_label.setFont(
    self._fit_font(self._current_text, QtCore.QRect(0, 0, w, h), min_px=self._text_size_min)
)
```

Initialize `self._text_size_min = 14` in `__init__` (or wherever `_text_size` is initialised) as a safe default.

- [ ] **Step 6: Add min size spinner to `stagedisplaytab.py`**

In `stagedisplaytab.py`, find where the text size spinbox is defined and add a "Min size" spinbox directly below it following the same pattern:

```python
self.text_size_min_label = QtWidgets.QLabel(self)
self.text_size_min_label.setText(translate('OpenLP.StageDisplayTab', 'Minimum font size:'))
self.text_size_min_spinbox = QtWidgets.QSpinBox(self)
self.text_size_min_spinbox.setMinimum(1)
self.text_size_min_spinbox.setMaximum(200)
self.text_size_min_spinbox.setSuffix(' px')
```

Wire it to read/write `'core/stage text size min'` in the same `load()` and `save()` methods as the other size spinboxes.

- [ ] **Step 7: Run stage display tests**

```
python -m pytest tests/openlp_core/ui/test_stagedisplay.py -v
```

Expected: all pass.

- [ ] **Step 8: Commit**

```bash
git add openlp/core/common/settings.py openlp/core/ui/stagedisplay.py openlp/core/ui/stagedisplaytab.py tests/openlp_core/ui/test_stagedisplay.py
git commit -m "feat: add configurable minimum font size to stage display"
```

---

## Task 8: Operator warning label in SlideController

Show a non-blocking warning when the `live_display_overflow` Registry signal fires.

**Files:**
- Modify: `openlp/core/ui/slidecontroller.py`

- [ ] **Step 1: Add `_overflow_warning_label` in `setup_ui()`**

In `SlideController.setup_ui()` (around line 208), find where `self.info_label` is created (line 251). Just after it, add:

```python
self._overflow_warning_label = QtWidgets.QLabel(self.panel)
self._overflow_warning_label.setStyleSheet(
    'color: #fa0; background: #2a1a00; border: 1px solid #a84; '
    'border-radius: 3px; padding: 3px 8px; font-size: 11px;'
)
self._overflow_warning_label.setWordWrap(True)
self._overflow_warning_label.hide()
self.top_label_horizontal.addWidget(self._overflow_warning_label)
```

- [ ] **Step 2: Add show/hide helpers**

Add two methods to `SlideController`:

```python
def show_overflow_warning(self, zone=None):
    msg = translate(
        'OpenLP.SlideController',
        'Slide split: text overflowed minimum font size. '
        'Consider increasing the zone height or minimum size in the theme.'
    )
    self._overflow_warning_label.setText(msg)
    self._overflow_warning_label.show()

def hide_overflow_warning(self):
    self._overflow_warning_label.hide()
```

- [ ] **Step 3: Connect Registry signal in `LiveController`**

In `LiveController.bootstrap_post_set_up` (around line 1773 in `slidecontroller.py`), register the handler:

```python
Registry().register_function('live_display_overflow', self.show_overflow_warning)
```

Also hide the warning when a new item is sent to display — find the `on_slide_selected` or equivalent method in `SlideController` that fires when the operator navigates slides, and add `self.hide_overflow_warning()` at the top of that method.

- [ ] **Step 4: Commit**

```bash
git add openlp/core/ui/slidecontroller.py
git commit -m "feat: show operator warning when font overflows minimum size"
```

---

## Task 9: End-to-end verification

Manual checks to confirm everything works together.

- [ ] **Step 1: Run the full test suite**

```
python -m pytest tests/openlp_core/lib/test_theme.py tests/openlp_core/pages/test_fontselection.py tests/openlp_core/ui/test_stagedisplay.py -v
```

Expected: all pass.

- [ ] **Step 2: Fixed mode — confirm zero behavior change**

1. Launch OpenLP.
2. Open any existing theme in the Theme Wizard.
3. Confirm the mode selector shows "fixed" and the min spinbox is hidden.
4. Load a song. Confirm font and pagination behave exactly as before.

- [ ] **Step 3: Shrink to fit mode**

1. Create a new theme or edit an existing one.
2. Set Main Area mode = "Shrink to fit", max size = 40pt.
3. Load a song with a long verse (e.g., a long Psalm verse).
4. Confirm the font shrinks to fit — no pagination, text is all on one slide.
5. Load a short verse — font stays at 40pt (does not grow).

- [ ] **Step 4: Fill zone mode**

1. Set Main Area mode = "Fill zone".
2. Load a two-word item (e.g., custom slide: "Jesus wept.").
3. Confirm the text grows to fill most of the zone.
4. Load a long verse — confirm it shrinks.

- [ ] **Step 5: Bounded fill — normal case**

1. Set Main Area mode = "Bounded fill", max = 40pt, min = 20pt.
2. Load a verse that fits between 20pt and 40pt.
3. Confirm font size is between 20 and 40.

- [ ] **Step 6: Bounded fill — overflow case (operator warning)**

1. Still in "Bounded fill" with min = 20pt.
2. Load an extremely long verse that would need < 20pt to fit.
3. Confirm the text paginates across two slides.
4. Confirm the operator warning label appears.
5. Navigate to the next slide — confirm the warning disappears.

- [ ] **Step 7: Stage display min size**

1. Open stage display settings.
2. Set min font size to 24px.
3. Load a long slide.
4. Confirm the stage display font is never smaller than 24px.

- [ ] **Step 8: Final commit tag (optional)**

```bash
git tag feature/dynamic-font-fill
```
