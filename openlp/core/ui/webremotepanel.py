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
The :mod:`~openlp.core.ui.webremotepanel` module contains the Web Remote dock panel widget.
"""
import queue
import threading

import qrcode
from qrcode.image.svg import SvgPathFillImage

from PySide6 import QtCore, QtGui, QtSvg, QtWidgets

from openlp.core.common import get_network_interfaces
from openlp.core.common.i18n import translate
from openlp.core.common.mixins import LogMixin, RegistryProperties
from openlp.core.common.registry import Registry, RegistryBase
from openlp.core.threading import is_thread_finished


ZERO_URL = '0.0.0.0'


class WebRemotePanel(QtWidgets.QWidget, RegistryBase, LogMixin, RegistryProperties):
    """
    Dock panel widget that shows the web remote URL and QR code for quick operator access.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._qr_svg_bytes = None
        self._last_url = None
        self._pending_url = None
        self._qr_queue = queue.Queue()
        self._setup_ui()
        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(3000)
        self._timer.timeout.connect(self.update_display)
        self._timer.start()
        self._resize_timer = QtCore.QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(150)
        self._resize_timer.timeout.connect(self._render_qr)
        # Started only while a background generation is in flight
        self._qr_poll_timer = QtCore.QTimer(self)
        self._qr_poll_timer.setInterval(200)
        self._qr_poll_timer.timeout.connect(self._poll_qr_queue)
        self.update_display()

    def _setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        self.qr_label = QtWidgets.QLabel(self)
        self.qr_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.qr_label.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding,
            QtWidgets.QSizePolicy.Policy.Expanding
        )
        self.qr_label.setMinimumSize(40, 40)
        layout.addWidget(self.qr_label)

        self.url_label = QtWidgets.QLabel(self)
        self.url_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.url_label.setWordWrap(True)
        self.url_label.setOpenExternalLinks(True)
        layout.addWidget(self.url_label)

        self.status_label = QtWidgets.QLabel(self)
        self.status_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet('color: grey;')
        layout.addWidget(self.status_label)
        self.status_label.hide()

        self.refresh_button = QtWidgets.QPushButton(
            translate('OpenLP.WebRemotePanel', 'Refresh'), self
        )
        self.refresh_button.clicked.connect(lambda: self._force_refresh())
        layout.addWidget(self.refresh_button, alignment=QtCore.Qt.AlignmentFlag.AlignCenter)

    def get_ip_address(self, ip_address):
        """Resolve 0.0.0.0 to the first real network interface IP."""
        if ip_address == ZERO_URL:
            for _, interface in get_network_interfaces().items():
                ip_address = interface['ip']
                break
        return ip_address

    @staticmethod
    def _generate_qr_data(url):
        """Return SVG bytes for url. Pure Python — safe to call from a background thread."""
        qr = qrcode.QRCode(box_size=4)
        qr.add_data(url)
        img = qr.make_image(image_factory=SvgPathFillImage)
        return img.to_string()

    def _generate_qr_async(self, url):
        """Start background QR generation and begin polling for the result."""
        self._pending_url = url
        self._qr_poll_timer.start()
        threading.Thread(target=self._qr_thread, args=(url,), daemon=True).start()

    def _qr_thread(self, url):
        """Background: generate QR SVG bytes and enqueue the result."""
        data = self._generate_qr_data(url)
        self._qr_queue.put((data, url))

    def _poll_qr_queue(self):
        """GUI thread: pick up a completed QR result and stop polling."""
        try:
            data, url = self._qr_queue.get_nowait()
        except queue.Empty:
            return
        self._qr_poll_timer.stop()
        self._on_qr_ready(data, url)

    def _on_qr_ready(self, data, url):
        """Store SVG bytes and render the QR code at the current display size."""
        if url != self._pending_url:
            return  # stale result from a superseded URL
        self._qr_svg_bytes = data
        self._last_url = url
        self._render_qr()

    def _render_qr(self):
        """Re-render stored QR SVG at the label's current size. Vector quality, no scaling artefacts."""
        if not self._qr_svg_bytes:
            return
        side = min(self.qr_label.width(), self.qr_label.height())
        if side < 1:
            return
        size = min(side, 400)
        renderer = QtSvg.QSvgRenderer(QtCore.QByteArray(self._qr_svg_bytes))
        if not renderer.isValid():
            return
        image = QtGui.QImage(size, size, QtGui.QImage.Format.Format_ARGB32)
        image.fill(QtGui.QColor('white'))
        painter = QtGui.QPainter(image)
        renderer.render(painter)
        painter.end()
        self.qr_label.setPixmap(QtGui.QPixmap.fromImage(image))

    def _force_refresh(self):
        """Clear cached URL state and regenerate the QR code."""
        self._last_url = None
        self._pending_url = None
        self._qr_svg_bytes = None
        while not self._qr_queue.empty():
            try:
                self._qr_queue.get_nowait()
            except queue.Empty:
                break
        self.update_display()

    def update_display(self):
        """Refresh URL label, QR code, and status based on current server state."""
        ip_address = self.settings.value('api/ip address')
        port = self.settings.value('api/port')
        ip_address = self.get_ip_address(ip_address)
        http_url = f'http://{ip_address}:{port}/'

        server_disabled = Registry().get_flag('no_web_server')
        server_running = not is_thread_finished('http_server')

        # Check disabled first — if the user passed --no-web-server, the thread may briefly still be alive
        if server_disabled:
            self._pending_url = None
            self._qr_svg_bytes = None
            self.qr_label.clear()
            self.url_label.setText(f'<span style="color: grey;">{http_url}</span>')
            self.status_label.setText(translate('OpenLP.WebRemotePanel', 'Web remote disabled'))
            self.status_label.show()
        elif server_running:
            if http_url != self._last_url and http_url != self._pending_url:
                self._qr_svg_bytes = None
                self.qr_label.clear()
                self._generate_qr_async(http_url)
            self._render_qr()
            self.url_label.setText(f'<a href="{http_url}">{http_url}</a>')
            self.status_label.hide()
        else:
            self._pending_url = None
            self._qr_svg_bytes = None
            self.qr_label.clear()
            self.url_label.setText(f'<span style="color: grey;">{http_url}</span>')
            self.status_label.setText(translate('OpenLP.WebRemotePanel', 'Server not running'))
            self.status_label.show()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._resize_timer.start()  # debounce: re-render only after resize settles
