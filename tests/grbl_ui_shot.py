"""
Screenshot driver: boots FlatCAM, builds a standalone CNCObjectUI
(the CNC Job properties panel), switches it to the GRBL Sender tab
and saves a screenshot to tests/grbl_sender_ui.png.

Run:  .venv/bin/python tests/grbl_ui_shot.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5 import QtWidgets, QtCore

from app_Main import App
from appGUI import VisPyPatches
from appGUI.ObjectUI import CNCObjectUI

OUT = os.path.join('tests', 'grbl_sender_ui.png')


def main():
    VisPyPatches.apply_patches()
    app = QtWidgets.QApplication(sys.argv)
    fc = App(qapp=app)

    def shoot():
        ui = CNCObjectUI(app=fc)
        ui.grbl_btn.setChecked(True)
        ui.grbl_frame.show()
        for idx in range(ui.al_toolbar.count()):
            ui.al_toolbar.tabBar.setTabEnabled(idx, True)
            if ui.al_toolbar.tabText(idx) == 'Sender':
                ui.al_toolbar.setCurrentIndex(idx)

        dlg = QtWidgets.QDialog()
        lay = QtWidgets.QVBoxLayout(dlg)
        lay.addWidget(ui)
        dlg.show()
        dlg.adjustSize()
        app.processEvents()

        pix = dlg.grab()
        pix.save(OUT)
        print('UI SHOT DONE: %s (%dx%d)' % (OUT, pix.width(), pix.height()), flush=True)
        os._exit(0)

    QtCore.QTimer.singleShot(2500, shoot)

    fc.ui.show()
    app.exec_()


if __name__ == '__main__':
    main()
