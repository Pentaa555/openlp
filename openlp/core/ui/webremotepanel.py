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
import qrcode
from qrcode.image.svg import SvgPathFillImage

from PySide6 import QtCore, QtGui, QtWidgets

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
        self._qr_pixmap = None
        self._last_url = None
        self._setup_ui()
        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(3000)
        self._timer.timeout.connect(self.update_display)
        self._timer.start()
        self._resize_timer = QtCore.QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(150)
        self._resize_timer.timeout.connect(self._scale_qr)
        self.update_display()

    def _setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        self.qr_label = QtWidgets.QLabel(self)
        self.qr_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.qr_label.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Ignored,
            QtWidgets.QSizePolicy.Policy.Ignored
        )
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

    def get_ip_address(self, ip_address):
        """Resolve 0.0.0.0 to the first real network interface IP."""
        if ip_address == ZERO_URL:
            for _, interface in get_network_interfaces().items():
                ip_address = interface['ip']
                break
        return ip_address

    def _generate_qr_pixmap(self, url):
        """Generate a QR code pixmap for the given URL."""
        qr = qrcode.QRCode(box_size=4)
        qr.add_data(url)
        img = qr.make_image(image_factory=SvgPathFillImage)
        return QtGui.QPixmap.fromImage(QtGui.QImage.fromData(img.to_string()))

    def _scale_qr(self):
        """Scale the stored QR pixmap to fit the current panel width, capped at 400px."""
        if self._qr_pixmap:
            size = min(max(1, self.width() - 16), 400)
            scaled = self._qr_pixmap.scaled(
                size, size,
                QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                QtCore.Qt.TransformationMode.FastTransformation
            )
            self.qr_label.setPixmap(scaled)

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
            self._qr_pixmap = None
            self.qr_label.clear()
            self.url_label.setText(f'<span style="color: grey;">{http_url}</span>')
            self.status_label.setText(translate('OpenLP.WebRemotePanel', 'Web remote disabled'))
            self.status_label.show()
        elif server_running:
            if http_url != self._last_url:
                self._qr_pixmap = self._generate_qr_pixmap(http_url)
                self._last_url = http_url
            self._scale_qr()
            self.url_label.setText(f'<a href="{http_url}">{http_url}</a>')
            self.status_label.hide()
        else:
            self._qr_pixmap = None
            self.qr_label.clear()
            self.url_label.setText(f'<span style="color: grey;">{http_url}</span>')
            self.status_label.setText(translate('OpenLP.WebRemotePanel', 'Server not running'))
            self.status_label.show()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._resize_timer.start()  # debounce: scale only after resize settles
