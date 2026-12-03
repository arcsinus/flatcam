"""Open the Wemos Cu Gerber in the full GUI app, fit the view, screenshot."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5 import QtWidgets, QtCore

from FlatCAMApp import App
import VisPyPatches

GERBER = 'tests/Датчик влажности Wemos 12-2-B_Cu.gbr'
SCREENSHOT_OUT = os.path.join('tests', 'wemos_screenshot.png')


def main():
    VisPyPatches.apply_patches()
    app = QtWidgets.QApplication(sys.argv)
    fc = App()

    state = {'opened': False, 'ticks': 0}

    def tick():
        state['ticks'] += 1
        if state['ticks'] > 120:
            timer.stop()
            print('OPEN FAIL: timeout', flush=True)
            return

        if not state['opened']:
            state['opened'] = True
            print('OPEN step: open_gerber', flush=True)
            try:
                fc.tcl.eval('open_gerber "%s" -outname wemos_cu' % GERBER)
            except Exception as e:
                timer.stop()
                print('OPEN FAIL: %s' % e, flush=True)
            return

        if fc.collection.get_by_name('wemos_cu') is None:
            return

        timer.stop()
        fc.on_zoom_fit(None)
        QtCore.QTimer.singleShot(1500, lambda: (
            fc.ui.grab().save(SCREENSHOT_OUT),
            print('OPEN DONE: screenshot=%s' % SCREENSHOT_OUT, flush=True)
        ))

    timer = QtCore.QTimer()
    timer.timeout.connect(tick)
    timer.start(500)

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
