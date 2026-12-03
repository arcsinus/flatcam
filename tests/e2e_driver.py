"""
End-to-end test driver for FlatCAM.
Starts the full GUI app, then via the embedded Tcl interpreter:
  open Gerber -> isolate -> cncjob -> write_gcode,
waiting for each async worker result before the next step.
Saves a window screenshot to tests/e2e_screenshot.png at the end.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5 import QtWidgets, QtCore

from FlatCAMApp import App
import VisPyPatches

GCODE_OUT = os.path.join('tests', 'output_test.gcode')
SCREENSHOT_OUT = os.path.join('tests', 'e2e_screenshot.png')

# (expected object/file after the command, tcl command)
STEPS = [
    ('margin', 'open_gerber tests/gerber_files/simple1.gbr -outname margin'),
    ('margin_iso', 'isolate margin -dia 3 -outname margin_iso'),
    ('margin_cnc', 'cncjob margin_iso -tooldia 3 -outname margin_cnc'),
    (GCODE_OUT, 'write_gcode margin_cnc %s' % GCODE_OUT),
]


def main():
    VisPyPatches.apply_patches()
    app = QtWidgets.QApplication(sys.argv)
    fc = App()

    state = {'step': -1, 'ticks': 0}  # step -1: nothing launched yet

    def result_ready(name):
        if name == GCODE_OUT:
            return os.path.exists(GCODE_OUT)
        return fc.collection.get_by_name(name) is not None

    def tick():
        state['ticks'] += 1
        if state['ticks'] > 240:  # ~2 min timeout
            timer.stop()
            print('E2E FAIL: timeout at step %d' % state['step'], flush=True)
            return

        # if a command is in flight, wait for its result
        if state['step'] >= 0 and not result_ready(STEPS[state['step']][0]):
            return

        state['step'] += 1
        if state['step'] >= len(STEPS):
            timer.stop()
            pix = fc.ui.grab()
            pix.save(SCREENSHOT_OUT)
            print('E2E DONE: gcode=%s screenshot=%s' % (GCODE_OUT, SCREENSHOT_OUT), flush=True)
            return

        expected, cmd = STEPS[state['step']]
        print('E2E step %d: %s' % (state['step'], cmd), flush=True)
        try:
            fc.tcl.eval(cmd)
        except Exception as e:
            timer.stop()
            print('E2E FAIL at step %d: %s' % (state['step'], e), flush=True)

    timer = QtCore.QTimer()
    timer.timeout.connect(tick)
    timer.start(500)

    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
