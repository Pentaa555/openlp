# -*- coding: utf-8 -*-

##########################################################################
# OpenLP - Open Source Lyrics Projection                                 #
# ---------------------------------------------------------------------- #
# Copyright (c) 2008 OpenLP Developers                                   #
# ---------------------------------------------------------------------- #
# This program is free software: you can redistribute it and/or modify   #
# it under the terms of the GNU General Public License as published by   #
# the Free Software Foundation, either version 3 of the License, or      #
# (at your option) any later version.                                    #
#                                                                        #
# This program is distributed in the hope that it will be useful,        #
# but WITHOUT ANY WARRANTY; without even the implied warranty of         #
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the          #
# GNU General Public License for more details.                           #
#                                                                        #
# You should have received a copy of the GNU General Public License      #
# along with this program.  If not, see <https://www.gnu.org/licenses/>. #
##########################################################################
"""
Native stage display for the presenter monitor.

StageDisplayWindow is a pure-Qt widget — no WebEngine, no Reveal.js.
It reads slide text directly from the live controller and auto-sizes the
current-slide text to fill the available area.

Layout (black background):
  ┌───────────────────────────────────────────────────────┐
  │  Text size: [━━━━●━━━]                    14:10:35    │  ← header
  ├───────────────────────────────────────────────────────┤
  │                                                       │
  │            C U R R E N T   L Y R I C S                │  ← auto-sized
  │                                                       │
  ├───────────────────────────────────────────────────────┤
  │  NEXT ▸  next slide text …                            │  ← footer
  └───────────────────────────────────────────────────────┘

LivePreviewWindow (single-monitor simulation) is still a DisplayWindow
subclass with Qt::Window flags — it renders the full themed audience view.
"""
import datetime
import logging
import re

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget

from openlp.core.common.i18n import translate
from openlp.core.common.registry import Registry
from openlp.core.display.window import DisplayWindow

log = logging.getLogger(__name__)

# Geometry for single-monitor simulation mode
_SIM_W = 700
_SIM_H = 394       # 16:9 at 700 px wide

_STRIP_HTML = re.compile(r'<[^>]+>', re.IGNORECASE)
_STRIP_SUP = re.compile(r'<sup[^>]*>.*?</sup>', re.IGNORECASE | re.DOTALL)
_MULTI_NL = re.compile(r'\n{3,}')


def _plain(html_text: str, strip_sup: bool = False) -> str:
    """Convert OpenLP slide HTML to plain text, preserving line structure."""
    text = html_text or ''
    if strip_sup:
        text = _STRIP_SUP.sub('', text)
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</?p[^>]*>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</div>', '\n', text, flags=re.IGNORECASE)
    text = _STRIP_HTML.sub('', text)
    text = (text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
                .replace('&nbsp;', ' ').replace('&#160;', ' '))
    text = _MULTI_NL.sub('\n\n', text)
    return text.strip()


# ---------------------------------------------------------------------------
# Audience simulation window (single-monitor test mode)
# ---------------------------------------------------------------------------

class LivePreviewWindow(DisplayWindow):
    """
    Simulates the audience-facing screen as a normal window.
    Receives the same content as the live display via stage_displays.
    Used only by the single-monitor test / simulation mode.
    """

    def __init__(self):
        super().__init__(
            parent=None,
            can_show_startup_screen=False,
            after_loaded_callback=self._on_display_ready,
        )
        # DisplayWindow forces Tool | FramelessWindowHint | WindowStaysOnTopHint.
        # Override immediately (before show()) so this behaves as a normal window.
        self.setWindowFlags(QtCore.Qt.WindowType.Window)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.setWindowTitle(translate('OpenLP.StageDisplay', 'Audience View  [simulation]'))

    def _on_display_ready(self):
        try:
            Registry().get('live_controller').add_stage_display(self)
        except Exception:
            self.log_exception('LivePreviewWindow: failed to register with live controller')

    def show_at(self, rect: QtCore.QRect):
        self.setGeometry(rect)
        self.show()
        self.raise_()
        if self._is_initialised:
            self._on_display_ready()

    def closeEvent(self, event):
        try:
            Registry().get('live_controller').remove_stage_display(self)
        except Exception:
            pass
        event.accept()


# ---------------------------------------------------------------------------
# Stage display window — pure Qt, no WebEngine
# ---------------------------------------------------------------------------

class StageDisplayWindow(QtWidgets.QWidget):
    """
    Presenter monitor window.

    Reads slide text from the live controller and displays it with
    auto-sized font (largest that fits).  A slider lets the operator
    scale the text down from the auto-fit maximum.

    Because there is no WebEngine involved, _is_initialised always
    returns True and registration with the live controller is immediate.
    """

    def __init__(self, screen_number=None):
        """
        :param screen_number: Index into QApplication.screens(); when set, the window
            opens fullscreen on that screen. When None, opens as a regular window
            (restored geometry / centered fallback).
        """
        super().__init__(None)
        self._screen_number = screen_number
        if screen_number is not None:
            self.setWindowFlags(
                QtCore.Qt.WindowType.Tool | QtCore.Qt.WindowType.FramelessWindowHint |
                QtCore.Qt.WindowType.WindowStaysOnTopHint
            )
        else:
            self.setWindowFlags(QtCore.Qt.WindowType.Tool)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.setWindowTitle(translate('OpenLP.StageDisplay', 'Stage Display'))
        self.setStyleSheet('background-color: #000000;')
        self._connected = False
        self._current_text = ''
        self._current_image_path = ''
        self._current_video_path = ''
        self._text_mode = 'auto'
        self._text_size = 48
        self._text_size_min = 14
        self._clock_px = 20
        self._next_h = 50
        self._next_font_px = 20
        self._show_verse_numbers = False

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(16, 0, 16, 6)  # No top margin (header removed)
        root.setSpacing(4)

        # --- Content stack (label for text/images, video widget for media) ---
        self._content_stack = QtWidgets.QStackedWidget()

        self._current_label = QtWidgets.QLabel()
        self._current_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self._current_label.setWordWrap(True)
        self._current_label.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Ignored)
        self._current_label.setStyleSheet('color: #ffffff;')
        self._content_stack.addWidget(self._current_label)   # index 0 — text / image

        self._video_widget = QVideoWidget()
        self._video_widget.setStyleSheet('background-color: #000000;')
        self._content_stack.addWidget(self._video_widget)    # index 1 — video

        self._video_player = QMediaPlayer(self)
        self._video_audio = QAudioOutput()
        self._video_player.setAudioOutput(self._video_audio)
        self._video_player.setVideoOutput(self._video_widget)
        self._video_audio.setVolume(0.0)   # audio comes from the live display

        root.addWidget(self._content_stack, 1)

        # --- Separator -------------------------------------------------------
        sep = QtWidgets.QFrame()
        sep.setFrameShape(QtWidgets.QFrame.Shape.HLine)
        sep.setStyleSheet('background-color: #333333; max-height: 1px;')
        root.addWidget(sep)

        # --- Footer: next slide (left) + clock (right) on the same row --------
        self._footer = QtWidgets.QWidget()
        self._footer.setFixedHeight(self._next_h)
        ftr = QtWidgets.QHBoxLayout(self._footer)
        ftr.setContentsMargins(0, 4, 0, 0)
        ftr.setSpacing(12)

        # Next slide text — left side, expands to fill available width
        self._next_label = QtWidgets.QLabel()
        self._next_label.setStyleSheet('color: #888888; font-size: 13px;')
        self._next_label.setWordWrap(False)
        self._next_label.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Ignored)
        self._next_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft)
        ftr.addWidget(self._next_label, 1)

        # Clock label — right side, takes only the space it needs
        self._clock_label = QtWidgets.QLabel()
        self._clock_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignRight)
        self._clock_label.setStyleSheet('color: #FFFF00; font-size: 20px; font-weight: bold;')
        ftr.addWidget(self._clock_label, 0)

        root.addWidget(self._footer)

        # --- Clock timer -----------------------------------------------------
        self._clock_timer = QtCore.QTimer(self)
        self._clock_timer.timeout.connect(self._tick)
        self._clock_timer.start(1000)
        self._tick()

    # ------------------------------------------------------------------
    # Clock
    # ------------------------------------------------------------------

    def _tick(self):
        self._clock_label.setText(datetime.datetime.now().strftime('%H:%M:%S'))

    # ------------------------------------------------------------------
    # Auto-sizing font
    # ------------------------------------------------------------------

    def _fit_font(self, text: str, rect: QtCore.QRect, min_px: int = 14) -> QtGui.QFont:
        """Return the largest QFont (pixel size) that fits text in rect.

        Uses QTextDocument for measurement — the same engine QLabel uses to
        word-wrap and render — so the size is always accurate.
        """
        if not text or rect.width() <= 0 or rect.height() <= 0:
            return QtGui.QFont()
        font = QtGui.QFont()
        font.setBold(True)
        if self._text_mode == 'fixed':
            font.setPixelSize(max(12, self._text_size))
            return font
        max_px = max(14, int(min(rect.height(), rect.width() // 2)))
        doc = QtGui.QTextDocument()
        doc.setDocumentMargin(0)
        doc.setPlainText(text)
        doc.setTextWidth(rect.width())
        words = text.split() or ['']
        lo, hi = min_px, max_px
        while lo < hi:
            mid = (lo + hi + 1) // 2
            font.setPixelSize(mid)
            doc.setDefaultFont(font)
            fm = QtGui.QFontMetrics(font)
            max_word_w = max(fm.horizontalAdvance(w) for w in words)
            if doc.size().height() <= rect.height() and max_word_w <= rect.width():
                lo = mid
            else:
                hi = mid - 1
        font.setPixelSize(lo)
        return font

    def _show_video(self, video_path: str) -> None:
        """Start video playback in the stage display, or resume if stopped.

        Intentionally leaves a paused video alone — the live operator may have
        paused it via the pause button and _on_live_media_paused().  Calling
        play() here would immediately undo that pause.
        """
        url = QtCore.QUrl.fromLocalFile(video_path)
        if self._video_player.source() != url:
            self._video_player.setSource(url)
            self._video_player.setLoops(QMediaPlayer.Loops.Infinite)
            self._video_player.play()
        elif self._video_player.playbackState() == QMediaPlayer.PlaybackState.StoppedState:
            # Only restart if fully stopped; leave paused video paused.
            self._video_player.play()
        self._content_stack.setCurrentIndex(1)

    def _stop_video(self) -> None:
        """Stop video and switch back to the text/image label."""
        if self._video_player.playbackState() != QMediaPlayer.PlaybackState.StoppedState:
            self._video_player.stop()
        self._content_stack.setCurrentIndex(0)

    def _apply_font(self):
        if not self._current_text:
            return
        rect = self._current_label.contentsRect()
        self._current_label.setFont(self._fit_font(self._current_text, rect, min_px=self._text_size_min))

    def _apply_image(self):
        if not self._current_image_path:
            return
        rect = self._current_label.contentsRect()
        if rect.width() <= 0 or rect.height() <= 0:
            return
        pixmap = QtGui.QPixmap(self._current_image_path)
        if not pixmap.isNull():
            scaled_pixmap = pixmap.scaled(
                rect.size(),
                QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                QtCore.Qt.TransformationMode.SmoothTransformation
            )
            self._current_label.setPixmap(scaled_pixmap)

    def _apply_settings(self, *_args):
        """Read stage display settings and update widget geometry / styles."""
        clock_color = '#FFFF00'
        next_color = '#888888'
        try:
            s = Registry().get('settings')
            self._text_mode = s.value('core/stage text mode')
            self._text_size = s.value('core/stage text size')
            self._text_size_min = s.value('core/stage text size min')
            self._clock_px = s.value('core/stage clock size')
            self._next_h = s.value('core/stage next height')
            self._next_font_px = s.value('core/stage next font size')
            self._show_verse_numbers = s.value('core/stage verse numbers')
            clock_color = s.value('core/stage clock color')
            next_color = s.value('core/stage next color')
        except Exception:
            pass
        # Apply clock color and size
        self._clock_label.setStyleSheet(
            f'color: {clock_color}; font-size: {self._clock_px}px; font-weight: bold;'
        )
        # Cap next font so it never exceeds half the footer height —
        # the next-slide preview is a hint, not a headline.
        effective_next_px = min(self._next_font_px, max(10, self._next_h // 3))
        self._next_label.setStyleSheet(
            f'color: {next_color}; font-size: {effective_next_px}px;'
        )
        # Footer height = next slide area setting; clock and next text share the row
        self._footer.setFixedHeight(self._next_h)
        if self._current_image_path:
            self._apply_image()
        elif not self._current_video_path:
            self._apply_font()
        # Re-render content to reflect any settings changes (e.g., next slide count/display mode)
        try:
            self._refresh_content()
        except Exception:
            pass

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._current_image_path:
            QtCore.QTimer.singleShot(0, self._apply_image)
        elif not self._current_video_path:
            QtCore.QTimer.singleShot(0, self._apply_font)

    # ------------------------------------------------------------------
    # Content methods (called by SlideController)
    # ------------------------------------------------------------------

    @property
    def _is_initialised(self):
        return True   # no webview — always ready

    def set_theme(self, *args, **kwargs):
        pass

    def load_verses(self, slides):
        pass

    def load_images(self, slides):
        pass

    def show_display(self):
        pass

    def finish_with_current_item(self):
        self._current_text = ''
        self._current_image_path = ''
        self._current_video_path = ''
        self._stop_video()
        self._current_label.clear()
        self._next_label.clear()

    def reload_theme(self):
        pass

    def set_background_image(self, path):
        pass

    def go_to_slide(self, row):
        self._refresh_content(row)

    # ------------------------------------------------------------------
    # Content refresh
    # ------------------------------------------------------------------

    def _refresh_content(self, row=None, *_args):
        """Read current + next slide text or image from the live controller and display it."""
        try:
            live = Registry().get('live_controller')
            item = live.service_item
            if not item or (not item.is_text() and not item.is_image() and not item.is_command()):
                self._current_text = ''
                self._current_image_path = ''
                self._current_label.clear()
                self._next_label.clear()
                return

            if row is None:
                row = live.selected_row

            # display_slides only works for text items; images and command items use raw slides
            slides = item.display_slides if item.is_text() else item.slides
            strip_sup = not self._show_verse_numbers

            self._current_text = ''
            self._current_image_path = ''
            self._current_video_path = ''

            # Current slide
            if 0 <= row < len(slides):
                if item.is_text():
                    self._current_text = _plain(slides[row].get('text', ''), strip_sup=strip_sup)
                elif item.is_image():
                    path = slides[row].get('path', '')
                    self._current_image_path = str(path) if path else ''
                else:
                    # Command item (video): play directly in the stage display video player.
                    from pathlib import Path as _Path
                    vid_dir = slides[row].get('path', '')
                    vid_title = slides[row].get('title', '')
                    if vid_dir and vid_title:
                        vid_file = _Path(str(vid_dir)) / vid_title
                        self._current_video_path = str(vid_file) if vid_file.exists() else ''
                    else:
                        self._current_video_path = ''

            # Next slides (1-3 based on settings)
            try:
                settings = Registry().get('settings')
                next_count = settings.value('core/stage next count')
                display_mode = settings.value('core/stage next display')
            except Exception:
                next_count = 1
                display_mode = 'first_line'

            next_slides_text = []
            for i in range(1, next_count + 1):
                next_row = row + i
                if next_row < len(slides):
                    label_prefix = 'NEXT' if i == 1 else f'NEXT+{i-1}'
                    if item.is_text():
                        slide_text = _plain(slides[next_row].get('text', ''), strip_sup=strip_sup)
                        if display_mode == 'first_line':
                            lines = slide_text.split('\n')
                            first_line = lines[0] if lines else ''
                            if len(first_line) > 80:
                                first_line = first_line[:77] + '…'
                            next_slides_text.append(f'{label_prefix} ▸ {first_line}')
                        else:
                            next_slides_text.append(f'{label_prefix} ▸ {slide_text}')
                    elif item.is_image():
                        slide_title = slides[next_row].get('title', '')
                        next_slides_text.append(f'{label_prefix} ▸ {slide_title}')

            if next_slides_text:
                self._next_label.setText('\n'.join(next_slides_text))
            else:
                self._next_label.clear()

            if self._current_video_path:
                self._show_video(self._current_video_path)
            elif self._current_image_path:
                self._stop_video()
                QtCore.QTimer.singleShot(0, self._apply_image)
            else:
                self._stop_video()
                self._current_label.setText(self._current_text)
                QtCore.QTimer.singleShot(0, self._apply_font)
        except Exception:
            log.exception('StageDisplayWindow: error refreshing content')

    # ------------------------------------------------------------------
    # Show
    # ------------------------------------------------------------------

    def show_stage(self):
        screens = QtWidgets.QApplication.screens()
        if self._screen_number is not None and 0 <= self._screen_number < len(screens):
            # Fullscreen on a specific screen
            target = screens[self._screen_number].geometry()
            self.setGeometry(target)
            self._apply_settings()
            self.showFullScreen()
            self.raise_()
        else:
            # Windowed mode (no screen selected) — restore saved geometry or center
            settings = Registry().get('settings')
            saved = settings.value('core/stage geometry')
            if saved:
                self.restoreGeometry(saved)
            else:
                avail = QtWidgets.QApplication.primaryScreen().availableGeometry()
                self.resize(_SIM_W, _SIM_H)
                self.move(avail.center() - self.rect().center())
            self._apply_settings()
            self.show()
            self.raise_()
        self._register_with_live_controller()

    def keyPressEvent(self, event):
        """Press Esc to close a fullscreen stage display."""
        if event.key() == QtCore.Qt.Key.Key_Escape and self._screen_number is not None:
            self.close()
            return
        super().keyPressEvent(event)

    # ------------------------------------------------------------------
    # Live controller registration
    # ------------------------------------------------------------------

    def _register_with_live_controller(self):
        try:
            live = Registry().get('live_controller')
            live.add_stage_display(self)
            if not self._connected:
                live.slidecontroller_changed.connect(self._on_slide_changed)
                Registry().register_function('config_screen_changed', self._apply_settings)
                media_ctrl = Registry().get('media_controller')
                media_ctrl.live_media_paused.connect(self._on_live_media_paused)
                media_ctrl.live_media_playing.connect(self._on_live_media_playing)
                self._connected = True
        except Exception:
            log.exception('StageDisplayWindow: failed to register with live controller')

    def _unregister_from_live_controller(self):
        try:
            live = Registry().get('live_controller')
            live.remove_stage_display(self)
            if self._connected:
                live.slidecontroller_changed.disconnect(self._on_slide_changed)
                try:
                    media_ctrl = Registry().get('media_controller')
                    media_ctrl.live_media_paused.disconnect(self._on_live_media_paused)
                    media_ctrl.live_media_playing.disconnect(self._on_live_media_playing)
                except Exception:
                    pass
                self._connected = False
        except Exception:
            pass

    def _on_slide_changed(self, *_args):
        self._refresh_content()

    def _on_live_media_paused(self):
        if self._current_video_path:
            self._video_player.pause()

    def _on_live_media_playing(self):
        if self._current_video_path:
            self._video_player.play()

    # ------------------------------------------------------------------
    # Window lifecycle
    # ------------------------------------------------------------------

    def closeEvent(self, event):
        try:
            Registry().get('settings').setValue('core/stage geometry', self.saveGeometry())
        except Exception:
            pass
        self._unregister_from_live_controller()
        event.accept()
