import sys
from PySide6 import QtWidgets, QtCore, QtGui

app = QtWidgets.QApplication(sys.argv)
win = QtWidgets.QWidget()
layout = QtWidgets.QVBoxLayout(win)
lbl = QtWidgets.QLabel('Short text')
lbl.setWordWrap(True)
# lbl.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Ignored)
font = lbl.font()
font.setPixelSize(100)
lbl.setFont(font)
layout.addWidget(lbl, 1)

win.resize(400, 300)
win.show()

def expand():
    print('Window height before:', win.height())
    lbl.setText('This is a very long text that goes on for a long time ' * 20)
    app.processEvents()
    print('Window height after:', win.height())
    app.quit()

QtCore.QTimer.singleShot(500, expand)
sys.exit(app.exec())
