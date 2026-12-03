"""Open the 'Open Gerber' file dialog in the GUI app, screenshot it, close.

Usage: python tests/dialog_driver.py [output.png]
Used to verify locale/encoding handling of file dialogs.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5 import QtWidgets, QtCore

from app_Main import App
from appGUI import VisPyPatches

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join('tests', 'dialog_screenshot.png')


def main():
    VisPyPatches.apply_patches()
    app = QtWidgets.QApplication(sys.argv)
    fc = App(qapp=app)
    fc.defaults.report_usage = lambda *a, **k: None  # no network calls from the test

    def open_dlg():
        fc.on_fileopengerber(False)  # modal, blocks until closed

    def grab_close():
        w = QtWidgets.QApplication.activeModalWidget()
        if w is None:
            print('DLG FAIL: no active modal widget', flush=True)
        else:
            w.grab().save(OUT)
            print('DLG DONE: %s' % OUT, flush=True)
            w.reject()
        QtCore.QTimer.singleShot(300, app.quit)

    QtCore.QTimer.singleShot(1500, open_dlg)
    QtCore.QTimer.singleShot(4000, grab_close)

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
