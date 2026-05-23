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
Tests for openlp.core.ui.webremotepanel
"""
import pytest
from unittest.mock import MagicMock, patch

import qrcode
from qrcode.image.svg import SvgPathFillImage

from openlp.core.common.registry import Registry
from openlp.core.common.settings import Settings
from openlp.core.ui.webremotepanel import WebRemotePanel


@pytest.fixture()
def web_remote_panel(registry: Registry, settings: Settings):
    """Create a WebRemotePanel with timers and initial update_display suppressed."""
    settings.setValue('api/ip address', '192.168.1.100')
    settings.setValue('api/port', 4316)
    Registry().set_flag('no_web_server', False)
    with patch('openlp.core.ui.webremotepanel.QtCore.QTimer'), \
         patch.object(WebRemotePanel, 'update_display'):
        panel = WebRemotePanel()
    return panel


def test_update_display_server_running(web_remote_panel: WebRemotePanel):
    """When server is running, URL is a hyperlink and async QR generation is triggered."""
    def set_pending(url):
        web_remote_panel._pending_url = url

    with patch('openlp.core.ui.webremotepanel.is_thread_finished', return_value=False), \
         patch.object(web_remote_panel, '_generate_qr_async', side_effect=set_pending) as mock_gen, \
         patch.object(web_remote_panel, '_scale_qr') as mock_scale:
        web_remote_panel.update_display()

    assert '<a href="http://192.168.1.100:4316/">' in web_remote_panel.url_label.text()
    assert web_remote_panel.status_label.isHidden()
    mock_gen.assert_called_once_with('http://192.168.1.100:4316/')
    mock_scale.assert_called_once()


def test_update_display_server_not_running(web_remote_panel: WebRemotePanel):
    """When server is not running, URL is greyed and status label is shown."""
    with patch('openlp.core.ui.webremotepanel.is_thread_finished', return_value=True):
        web_remote_panel.update_display()

    assert 'grey' in web_remote_panel.url_label.text()
    assert '192.168.1.100:4316' in web_remote_panel.url_label.text()
    assert not web_remote_panel.status_label.isHidden()
    assert 'not running' in web_remote_panel.status_label.text().lower()


def test_update_display_server_disabled(web_remote_panel: WebRemotePanel, registry: Registry):
    """When no_web_server flag is set, disabled message is shown."""
    Registry().set_flag('no_web_server', True)
    with patch('openlp.core.ui.webremotepanel.is_thread_finished', return_value=True):
        web_remote_panel.update_display()

    assert not web_remote_panel.status_label.isHidden()
    assert 'disabled' in web_remote_panel.status_label.text().lower()
    assert web_remote_panel._qr_pixmap is None


def test_get_ip_address_resolves_zero_url(web_remote_panel: WebRemotePanel):
    """0.0.0.0 is resolved to the first real interface IP."""
    mock_interfaces = {'eth0': {'ip': '10.0.0.5'}}
    with patch('openlp.core.ui.webremotepanel.get_network_interfaces', return_value=mock_interfaces):
        result = web_remote_panel.get_ip_address('0.0.0.0')
    assert result == '10.0.0.5'


def test_get_ip_address_passthrough(web_remote_panel: WebRemotePanel):
    """A specific IP address is returned unchanged."""
    result = web_remote_panel.get_ip_address('192.168.1.50')
    assert result == '192.168.1.50'


def test_on_qr_ready_updates_pixmap(web_remote_panel: WebRemotePanel):
    """_on_qr_ready converts SVG bytes to a pixmap and triggers scaling."""
    qr = qrcode.QRCode(box_size=10)
    qr.add_data('http://example.com/')
    data = qr.make_image(image_factory=SvgPathFillImage).to_string()
    web_remote_panel._pending_url = 'http://example.com/'

    with patch.object(web_remote_panel, '_scale_qr') as mock_scale:
        web_remote_panel._on_qr_ready(data, 'http://example.com/')

    assert web_remote_panel._qr_pixmap is not None
    assert web_remote_panel._last_url == 'http://example.com/'
    mock_scale.assert_called_once()


def test_on_qr_ready_ignores_stale_result(web_remote_panel: WebRemotePanel):
    """_on_qr_ready discards a result whose URL no longer matches the pending URL."""
    web_remote_panel._pending_url = 'http://new.example.com/'
    with patch.object(web_remote_panel, '_scale_qr') as mock_scale:
        web_remote_panel._on_qr_ready(b'irrelevant', 'http://old.example.com/')

    assert web_remote_panel._qr_pixmap is None
    mock_scale.assert_not_called()


def test_poll_qr_queue_delivers_result_and_stops_timer(web_remote_panel: WebRemotePanel):
    """_poll_qr_queue picks up a completed QR result, delivers it, and stops the poll timer."""
    qr = qrcode.QRCode(box_size=10)
    qr.add_data('http://example.com/')
    data = qr.make_image(image_factory=SvgPathFillImage).to_string()
    web_remote_panel._pending_url = 'http://example.com/'
    web_remote_panel._qr_queue.put((data, 'http://example.com/'))

    with patch.object(web_remote_panel, '_scale_qr'):
        web_remote_panel._poll_qr_queue()

    assert web_remote_panel._qr_pixmap is not None
    assert web_remote_panel._last_url == 'http://example.com/'
    web_remote_panel._qr_poll_timer.stop.assert_called_once()


def test_poll_qr_queue_noop_when_empty(web_remote_panel: WebRemotePanel):
    """_poll_qr_queue does nothing when the queue is empty."""
    with patch.object(web_remote_panel, '_on_qr_ready') as mock_ready:
        web_remote_panel._poll_qr_queue()
    mock_ready.assert_not_called()


def test_scale_qr_updates_label(web_remote_panel: WebRemotePanel):
    """_scale_qr sets a scaled pixmap on qr_label when _qr_pixmap is set."""
    from PySide6 import QtGui
    mock_pixmap = MagicMock(spec=QtGui.QPixmap)
    mock_scaled = MagicMock(spec=QtGui.QPixmap)
    mock_pixmap.scaled.return_value = mock_scaled
    web_remote_panel._qr_pixmap = mock_pixmap

    with patch.object(web_remote_panel.qr_label, 'setPixmap') as mock_set_pixmap, \
         patch.object(web_remote_panel.qr_label, 'width', return_value=200), \
         patch.object(web_remote_panel.qr_label, 'height', return_value=200):
        web_remote_panel._scale_qr()

    mock_pixmap.scaled.assert_called_once()
    mock_set_pixmap.assert_called_once_with(mock_scaled)


def test_scale_qr_noop_when_no_pixmap(web_remote_panel: WebRemotePanel):
    """_scale_qr does nothing when _qr_pixmap is None."""
    web_remote_panel._qr_pixmap = None
    web_remote_panel._scale_qr()  # Should not raise


def test_force_refresh_clears_cache_and_calls_update_display(web_remote_panel: WebRemotePanel):
    """_force_refresh clears URL caches, drains the queue, and triggers update_display."""
    web_remote_panel._last_url = 'http://192.168.1.100:4316/'
    web_remote_panel._pending_url = 'http://192.168.1.100:4316/'
    web_remote_panel._qr_queue.put((b'stale', 'http://192.168.1.100:4316/'))

    with patch.object(web_remote_panel, 'update_display') as mock_update:
        web_remote_panel._force_refresh()

    assert web_remote_panel._last_url is None
    assert web_remote_panel._pending_url is None
    assert web_remote_panel._qr_queue.empty()
    mock_update.assert_called_once()


def test_update_display_server_running_skips_qr_generation_for_same_url(web_remote_panel: WebRemotePanel):
    """QR generation is not re-triggered when the URL has not changed."""
    def set_pending(url):
        web_remote_panel._pending_url = url

    with patch('openlp.core.ui.webremotepanel.is_thread_finished', return_value=False), \
         patch.object(web_remote_panel, '_generate_qr_async', side_effect=set_pending) as mock_gen, \
         patch.object(web_remote_panel, '_scale_qr'):
        web_remote_panel.update_display()
        web_remote_panel.update_display()

    assert mock_gen.call_count == 1


def test_update_display_server_running_regenerates_qr_when_url_changes(web_remote_panel: WebRemotePanel,
                                                                         settings: Settings):
    """QR generation is triggered again when the URL changes between calls."""
    def set_pending(url):
        web_remote_panel._pending_url = url

    with patch('openlp.core.ui.webremotepanel.is_thread_finished', return_value=False), \
         patch.object(web_remote_panel, '_generate_qr_async', side_effect=set_pending) as mock_gen, \
         patch.object(web_remote_panel, '_scale_qr'):
        web_remote_panel.update_display()
        settings.setValue('api/ip address', '10.0.0.99')
        web_remote_panel.update_display()

    assert mock_gen.call_count == 2
