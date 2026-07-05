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
Tests for StageDisplayWindow._fit_font() — verifies that the auto-sizing
binary search never produces a font that overflows horizontally.
"""
import pytest
from unittest.mock import MagicMock, patch
from PySide6 import QtCore, QtGui

from openlp.core.common.registry import Registry


@pytest.fixture
def fit_font():
    """Return a bound _fit_font callable without constructing the full window."""
    from openlp.core.ui.stagedisplay import StageDisplayWindow
    # Build just enough of an instance to call _fit_font
    win = StageDisplayWindow.__new__(StageDisplayWindow)
    win._text_mode = 'auto'
    win._text_size = 48
    return win._fit_font


def test_fit_font_long_word_no_horizontal_overflow(qapp, fit_font):
    """A single very long word must never produce a font that overflows the rect width."""
    long_word = 'A' * 60
    rect = QtCore.QRect(0, 0, 800, 600)
    font = fit_font(long_word, rect)
    fm = QtGui.QFontMetrics(font)
    assert fm.horizontalAdvance(long_word) <= rect.width(), (
        f"Word width {fm.horizontalAdvance(long_word)} exceeds rect width {rect.width()}"
    )


def test_fit_font_long_portuguese_word_no_overflow(qapp, fit_font):
    """Long Portuguese words common in hymns must not overflow a 1888×980 rect."""
    text = 'ressurreição misericórdia santificação'
    rect = QtCore.QRect(0, 0, 1888, 980)
    font = fit_font(text, rect)
    fm = QtGui.QFontMetrics(font)
    for word in text.split():
        assert fm.horizontalAdvance(word) <= rect.width(), (
            f"Word '{word}' width {fm.horizontalAdvance(word)} exceeds rect width {rect.width()}"
        )


def test_fit_font_normal_lyrics_fill_height(qapp, fit_font):
    """Normal multi-line lyrics should produce a font that fills close to the available height."""
    text = 'Great is thy faithfulness\nGreat is thy faithfulness\nMorning by morning new mercies I see'
    rect = QtCore.QRect(0, 0, 1888, 980)
    font = fit_font(text, rect)
    # Font should be non-trivially large (fills the space)
    assert font.pixelSize() >= 14, "Font should be at least the minimum search size"
    # Verify no word overflows the width
    fm = QtGui.QFontMetrics(font)
    for word in text.split():
        assert fm.horizontalAdvance(word) <= rect.width()


def test_fit_font_empty_text_returns_font(qapp, fit_font):
    """Empty text returns a default QFont without crashing."""
    font = fit_font('', QtCore.QRect(0, 0, 800, 600))
    assert isinstance(font, QtGui.QFont)


def test_fit_font_zero_rect_returns_font(qapp, fit_font):
    """Zero-size rect returns a default QFont without crashing."""
    font = fit_font('some text', QtCore.QRect(0, 0, 0, 0))
    assert isinstance(font, QtGui.QFont)


def test_refresh_content_clears_video_when_switching_to_text(qapp, registry):
    """
    Regression test: after a video item has been live, switching to a song must clear
    _current_video_path. Otherwise _refresh_content's final dispatch keeps calling
    _show_video() with the stale path forever, leaving the stage display stuck on the
    video even though the live item is now text.
    """
    from openlp.core.ui.stagedisplay import StageDisplayWindow

    win = StageDisplayWindow()

    mocked_settings = MagicMock()
    mocked_settings.value.side_effect = lambda key: {
        'core/stage next count': 1,
        'core/stage next display': 'first_line',
    }.get(key)
    Registry().register('settings', mocked_settings)

    # GIVEN: the stage display is currently showing a video (as a prior video item would leave it)
    win._current_video_path = '/fake/path/video.mp4'
    win._content_stack.setCurrentIndex(1)

    text_item = MagicMock()
    text_item.is_text.return_value = True
    text_item.is_image.return_value = False
    text_item.is_command.return_value = False
    text_item.display_slides = [{'text': 'Amazing grace', 'verse': ''}]
    mocked_live = MagicMock()
    mocked_live.service_item = text_item
    mocked_live.selected_row = 0
    Registry().register('live_controller', mocked_live)

    # WHEN: the live item switches to a song
    with patch.object(win, '_show_video') as mocked_show_video:
        win._refresh_content(row=0)

    # THEN: the stale video path is cleared, the video is not re-triggered, and the
    # stage display switches back to the text/label view
    assert win._current_video_path == ''
    mocked_show_video.assert_not_called()
    assert win._content_stack.currentIndex() == 0
