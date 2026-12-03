"""Open the Wemos Cu Gerber in the full GUI app, fit the view, screenshot."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5 import QtWidgets, QtCore

from app_Main import App
from appGUI import VisPyPatches

GERBER = 'tests/Датчик влажности Wemos 12-2-B_Cu.gbr'
SCREENSHOT_OUT = os.path.join('tests', 'wemos_screenshot.png')


def main():
    VisPyPatches.apply_patches()
    app = QtWidgets.QApplication(sys.argv)
    fc = App(qapp=app)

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
                fc.shell.tcl.eval('open_gerber "%s" -outname wemos_cu' % GERBER)
            except Exception as e:
                timer.stop()
                print('OPEN FAIL: %s' % e, flush=True)
            return

        if fc.collection.get_by_name('wemos_cu') is None:
            return

        timer.stop()
        # in 8.994 Tcl open_gerber loads objects with plot=False by design,
        # so request plotting explicitly before fitting the view
        fc.shell.tcl.eval('plot_all')
        QtCore.QTimer.singleShot(2000, fc.on_zoom_fit)
        QtCore.QTimer.singleShot(3500, lambda: (
            fc.ui.grab().save(SCREENSHOT_OUT),
            print('OPEN DONE: screenshot=%s' % SCREENSHOT_OUT, flush=True),
            os._exit(0)  # skip Qt/worker teardown: it segfaults at interpreter shutdown
        ))

    timer = QtCore.QTimer()
    timer.timeout.connect(tick)
    timer.start(500)

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
