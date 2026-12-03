"""
Feature verification driver for FlatCAM (Beta 8.994).
Exercises subsystems affected by dependency bumps:
  SVG import (svg.path), DXF import/export roundtrip (ezdxf),
  project save/load (serialization), then fits the view and screenshots.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5 import QtWidgets, QtCore

from app_Main import App
from appGUI import VisPyPatches

TMP = os.path.join('tests', 'tmp')
DXF_IN = os.path.join(TMP, 'verify.dxf')
PROJECT = os.path.join(TMP, 'verify.FlatPrj')
SCREENSHOT_OUT = os.path.join('tests', 'verify_screenshot.png')


def make_dxf():
    import ezdxf
    doc = ezdxf.new('R2010')
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (20, 0), (20, 15), (0, 15)], close=True)
    msp.add_circle((10, 7.5), 4)
    doc.saveas(DXF_IN)


# (expected result, tcl command); expected '@file' checks file existence,
# '@empty' waits for an empty collection, otherwise a collection object name
STEPS = [
    ('margin', 'open_gerber tests/gerber_files/simple1.gbr -outname margin'),
    ('svg_obj', 'open_svg tests/svg/drawing.svg -outname svg_obj'),
    ('dxf_obj', 'open_dxf %s -outname dxf_obj' % DXF_IN),
    ('@file', 'save_project %s' % PROJECT),
    ('@empty', 'new'),
    ('margin', 'open_project %s' % PROJECT),
]


def main():
    os.makedirs(TMP, exist_ok=True)
    make_dxf()
    print('DXF fixture created: %s' % DXF_IN, flush=True)

    VisPyPatches.apply_patches()
    app = QtWidgets.QApplication(sys.argv)
    fc = App(qapp=app)
    fc.defaults.report_usage = lambda *a, **k: None

    state = {'step': -1, 'ticks': 0}

    def result_ready(expected):
        if expected == '@file':
            return os.path.exists(PROJECT) and os.path.getsize(PROJECT) > 1000
        if expected == '@empty':
            return len(fc.collection.get_names()) == 0
        return fc.collection.get_by_name(expected) is not None

    def tick():
        state['ticks'] += 1
        if state['ticks'] > 240:
            timer.stop()
            print('VERIFY FAIL: timeout at step %d' % state['step'], flush=True)
            return

        if state['step'] >= 0 and not result_ready(STEPS[state['step']][0]):
            return

        state['step'] += 1
        if state['step'] >= len(STEPS):
            timer.stop()
            names = fc.collection.get_names()
            print('VERIFY objects after reload: %s' % names, flush=True)
            if 'svg_obj' not in names or 'dxf_obj' not in names:
                print('VERIFY FAIL: objects missing after project reload', flush=True)
                return
            def finish():
                fc.ui.grab().save(SCREENSHOT_OUT)
                print('VERIFY DONE: screenshot=%s project=%s (%d bytes)'
                      % (SCREENSHOT_OUT, PROJECT, os.path.getsize(PROJECT)), flush=True)
                os._exit(0)  # skip Qt/worker teardown: it segfaults at interpreter shutdown

            # in 8.994 Tcl open_* commands load objects with plot=False by
            # design, so request plotting explicitly before fitting the view
            fc.shell.tcl.eval('plot_all')
            QtCore.QTimer.singleShot(2000, fc.on_zoom_fit)
            QtCore.QTimer.singleShot(3500, finish)
            return

        expected, cmd = STEPS[state['step']]
        print('VERIFY step %d: %s' % (state['step'], cmd), flush=True)
        try:
            fc.shell.tcl.eval(cmd)
        except Exception as e:
            timer.stop()
            print('VERIFY FAIL at step %d: %s' % (state['step'], e), flush=True)

    timer = QtCore.QTimer()
    timer.timeout.connect(tick)
    timer.start(500)

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
